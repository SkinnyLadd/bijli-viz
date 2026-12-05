"""Build the analysis-ready REWD-P v1 release from the pinned source files."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from scripts.setup_rewdp import DATA_DIR, sha256


LOAD_COLUMNS = {"Usage (kW)", "Usage..kW.", "Usage_kW"}
MISSING_VALUES = {"", "na", "n/a", "nan", "null"}
WEATHER_COLUMNS = {
    "Temperature": "temperature",
    "Humidity": "humidity",
    "Dew": "dew",
    "Precipitation": "precipitation",
    "Wind Speed": "wind_speed",
    "Wind Direction": "wind_direction",
    "Pressure": "pressure",
    "Solar Radiation": "solar_radiation",
    "Solar Energy": "solar_energy",
    "UV Index": "uv_index",
}
MINUTE_SCHEMA = pa.schema([
    ("household_id", pa.string()),
    ("timestamp", pa.timestamp("us")),
    ("load_kw", pa.float64()),
    ("quality", pa.string()),
    ("source_rows", pa.int64()),
])
HOUR_SCHEMA = pa.schema([
    ("household_id", pa.string()),
    ("hour_start", pa.timestamp("us")),
    ("expected_minutes", pa.int64()),
    ("observed_minutes", pa.int64()),
    ("valid_minutes", pa.int64()),
    ("conflicting_minutes", pa.int64()),
    ("eligible", pa.bool_()),
    ("mean_load_kw", pa.float64()),
    ("peak_load_kw", pa.float64()),
    ("zero_minutes", pa.int64()),
    ("zero_run_minutes", pa.int64()),
])


def pinned_inputs(data_dir):
    sources = json.loads((data_dir / "rewdp_sources.json").read_text(encoding="utf-8"))
    paths = {}
    for component in ("electricity", "metadata", "weather"):
        source = sources[component]
        path = data_dir / "raw" / "rewdp" / source["filename"]
        if not path.is_file():
            raise ValueError(f"Missing {path.name}. Run scripts/setup_rewdp.py first.")
        if path.stat().st_size != source["bytes"] or sha256(path) != source["sha256"]:
            raise ValueError(f"{path.name} differs from the pinned release. See data/DATA_ACCESS.md.")
        paths[component] = path
    return paths, sources


def electricity_members(archive):
    members = {}
    fingerprints = {}
    for member in sorted(archive.infolist(), key=lambda entry: entry.filename):
        path = PurePosixPath(member.filename)
        if member.is_dir() or path.suffix.lower() != ".csv":
            continue
        match = re.search(r"house\s*(\d+)", path.stem, flags=re.IGNORECASE)
        if not match or not path.parent.name:
            raise ValueError(f"Cannot identify the city and house in {member.filename}")
        key = (path.parent.name.strip().title(), int(match[1]))
        with archive.open(member) as stream:
            fingerprint = hashlib.file_digest(stream, "sha256").hexdigest()
        if fingerprint in fingerprints and fingerprints[fingerprint] != key:
            raise ValueError(f"An electricity CSV has identical content under different keys: {key}")
        if key in members and fingerprints.get(fingerprint) != key:
            raise ValueError(f"Multiple electricity CSVs differ for household key {key}")
        fingerprints[fingerprint] = key
        members.setdefault(key, []).append(member)
    if not members:
        raise ValueError("The electricity archive contains no household CSVs")
    return members


def household_lookup(metadata, electricity_keys):
    cities = metadata["City"].str.strip().str.title()
    numbers = metadata["House"].str.strip().str.extract(r"#\s*(\d+)$", expand=False)
    if numbers.isna().any() or cities.isna().any() or cities.eq("").any():
        raise ValueError("Metadata contains a missing or invalid household key")
    keys = list(zip(cities, numbers.astype(int), strict=True))
    if len(set(keys)) != len(keys):
        raise ValueError("Metadata contains duplicate household keys")
    missing = sorted(set(electricity_keys) - set(keys))
    extra = sorted(set(keys) - set(electricity_keys))
    if missing or extra:
        raise ValueError(f"Household keys do not match: electricity-only {missing}, metadata-only {extra}")
    return {key: f"H{index:03d}" for index, key in enumerate(sorted(keys), start=1)}


def recorded_timestamps(values):
    text = values.str.strip()
    supported = text.str.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}:00)?")
    return pd.to_datetime(text.where(supported), format="ISO8601", errors="coerce").astype(
        "datetime64[us]"
    )


def numeric_values(values):
    text = values.str.strip()
    missing = text.isna() | text.str.lower().isin(MISSING_VALUES)
    numeric = pd.to_numeric(text.mask(missing), errors="coerce").astype("float64")
    numeric = numeric.where(numeric.abs().lt(float("inf")))
    return numeric, missing, numeric.isna() & ~missing


def read_electricity(archive, member):
    with archive.open(member) as stream:
        frame = pd.read_csv(
            stream, usecols=lambda name: name == "datetime" or name in LOAD_COLUMNS,
            dtype="string", keep_default_na=False,
        )
    load = LOAD_COLUMNS.intersection(frame.columns)
    if "datetime" not in frame or len(load) != 1:
        raise ValueError(f"Expected a timestamp and one whole-house kW column in {member.filename}")
    return frame.rename(columns={next(iter(load)): "load_kw"})


def clean_minutes(frame, household_id):
    timestamps = recorded_timestamps(frame["datetime"])
    load, missing, invalid = numeric_values(frame["load_kw"])
    readings = pd.DataFrame({"timestamp": timestamps, "load_kw": load}).dropna(subset=["timestamp"])
    if readings.empty:
        raise ValueError(f"{household_id} has no usable minute keys")

    minutes = readings.groupby("timestamp")["load_kw"].agg(
        load_kw="min", maximum="max", source_rows="size",
    ).reset_index()
    conflict = minutes["load_kw"].notna() & minutes["load_kw"].ne(minutes["maximum"])
    minutes["quality"] = "valid"
    minutes.loc[minutes["load_kw"].isna(), "quality"] = "missing"
    minutes.loc[conflict, "quality"] = "conflict"
    minutes.loc[conflict, "load_kw"] = float("nan")
    minutes["household_id"] = household_id

    audit = {
        "source_rows": len(frame),
        "invalid_timestamp_rows": int(timestamps.isna().sum()),
        "missing_source_load_rows": int(missing.sum()),
        "invalid_source_load_rows": int(invalid.sum()),
        "repeated_key_excess_rows": len(readings) - len(minutes),
        "observed_minutes": len(minutes),
        "valid_minutes": int(minutes["load_kw"].notna().sum()),
        "missing_load_minutes": int(minutes["quality"].eq("missing").sum()),
        "conflicting_minutes": int(conflict.sum()),
        "zero_load_minutes": int(minutes["load_kw"].eq(0).sum()),
        "negative_load_minutes": int(minutes["load_kw"].lt(0).sum()),
    }
    return minutes[MINUTE_SCHEMA.names], audit


def zero_run_lengths(minutes):
    """Length of the run of consecutive zero-load minutes containing each minute, else 0.

    A non-zero, missing, or conflicting reading or an absent minute key ends a run.
    """
    zero = minutes["load_kw"].eq(0)
    new_run = zero.ne(zero.shift()) | minutes["timestamp"].diff().ne(pd.Timedelta(minutes=1))
    return zero.groupby(new_run.cumsum()).transform("size").where(zero, 0)


def summarize_hours(minutes):
    readings = minutes.assign(
        conflict=minutes["quality"].eq("conflict"),
        zero=minutes["load_kw"].eq(0),
        zero_run=zero_run_lengths(minutes),
    )
    hours = readings.resample("h", on="timestamp").agg(
        observed_minutes=("load_kw", "size"),
        valid_minutes=("load_kw", "count"),
        conflicting_minutes=("conflict", "sum"),
        mean_load_kw=("load_kw", "mean"),
        peak_load_kw=("load_kw", "max"),
        zero_minutes=("zero", "sum"),
        zero_run_minutes=("zero_run", "max"),
    )
    # Bins without any minute keys have no zero run.
    hours["zero_run_minutes"] = hours["zero_run_minutes"].fillna(0)
    hours["expected_minutes"] = 60
    # The first and last bins may only partly overlap the observed span.
    hours.loc[hours.index[0], "expected_minutes"] -= minutes["timestamp"].iloc[0].minute
    hours.loc[hours.index[-1], "expected_minutes"] -= 59 - minutes["timestamp"].iloc[-1].minute
    hours["eligible"] = hours["valid_minutes"].eq(60)
    hours.loc[~hours["eligible"], ["mean_load_kw", "peak_load_kw"]] = float("nan")
    hours["household_id"] = minutes["household_id"].iloc[0]
    return hours.rename_axis("hour_start").reset_index()[HOUR_SCHEMA.names]


def write_electricity(source, metadata_path, stage, pilot_id):
    metadata = pd.read_excel(metadata_path, usecols=["House", "City"], dtype="string")
    totals = Counter()
    records = []
    lookup_rows = []
    with ZipFile(source) as archive:
        members = electricity_members(archive)
        lookup = household_lookup(metadata, members.keys())
        selected = {key: name for key, name in lookup.items() if pilot_id in (None, name)}
        if not selected:
            raise ValueError(f"Unknown household ID: {pilot_id}")
        with (
            pq.ParquetWriter(stage / "household_minute.parquet", MINUTE_SCHEMA, compression="zstd") as minute_file,
            pq.ParquetWriter(stage / "household_hour.parquet", HOUR_SCHEMA, compression="zstd") as hour_file,
        ):
            for index, (key, household_id) in enumerate(selected.items(), start=1):
                member = members[key][0]
                minutes, counts = clean_minutes(read_electricity(archive, member), household_id)
                hours = summarize_hours(minutes)
                counts.update({
                    "source_files": len(members[key]),
                    "duplicate_files": len(members[key]) - 1,
                    "rows_in_duplicate_files": counts["source_rows"] * (len(members[key]) - 1),
                    "expected_minutes": int(hours["expected_minutes"].sum()),
                    "absent_minutes": int((hours["expected_minutes"] - hours["observed_minutes"]).sum()),
                    "household_hours": len(hours),
                    "eligible_household_hours": int(hours["eligible"].sum()),
                    "eligible_all_zero_hours": int((hours["eligible"] & hours["zero_minutes"].eq(60)).sum()),
                })
                totals.update(counts)
                records.append({"household_id": household_id, "source_member": member.filename, **counts})
                lookup_rows.append({"household_id": household_id, "city": key[0]})
                minute_file.write_table(pa.Table.from_pandas(minutes, schema=MINUTE_SCHEMA, preserve_index=False))
                hour_file.write_table(pa.Table.from_pandas(hours, schema=HOUR_SCHEMA, preserve_index=False))
                if index % 10 == 0 or index == len(selected):
                    print(f"Prepared {index}/{len(selected)} households.", flush=True)
    pd.DataFrame(lookup_rows).to_parquet(stage / "households.parquet", index=False, compression="zstd")
    return {"totals": dict(totals), "households": records}, {key[0] for key in lookup}


def write_weather(source, stage, expected_cities):
    city_frames = []
    audits = {}
    with ZipFile(source) as archive:
        for member in sorted(archive.infolist(), key=lambda entry: entry.filename):
            path = PurePosixPath(member.filename)
            if member.is_dir() or path.suffix.lower() != ".csv":
                continue
            city = path.stem.strip().title()
            if city in audits:
                raise ValueError(f"Multiple weather CSVs for {city}")
            with archive.open(member) as stream:
                raw = pd.read_csv(stream, dtype="string", keep_default_na=False)
            timestamps = recorded_timestamps(raw["datetime"])
            if timestamps.empty or timestamps.isna().any() or timestamps.dt.minute.ne(0).any():
                raise ValueError(f"Weather file {member.filename} has empty or invalid hour keys")
            if timestamps.duplicated().any():
                raise ValueError(f"Weather file {member.filename} has repeated hour keys")
            weather = pd.DataFrame({"city": city, "hour_start": timestamps})
            invalid_counts = {}
            for original, name in WEATHER_COLUMNS.items():
                weather[name], _, invalid = numeric_values(raw[original])
                invalid_counts[name] = int(invalid.sum())
            city_frames.append(weather.sort_values("hour_start"))
            expected = int((timestamps.max() - timestamps.min()) // pd.Timedelta(hours=1)) + 1
            audits[city] = {
                "hours": len(weather),
                "absent_hours": expected - len(weather),
                "missing_values": {name: int(weather[name].isna().sum()) for name in WEATHER_COLUMNS.values()},
                "invalid_values": invalid_counts,
            }
    if set(audits) != expected_cities:
        raise ValueError(f"Weather and household city keys differ: {sorted(set(audits) ^ expected_cities)}")
    pd.concat(city_frames, ignore_index=True).to_parquet(
        stage / "weather_hour.parquet", index=False, compression="zstd",
    )
    return audits


def preprocess(data_dir, output, pilot_id):
    if output.exists():
        raise ValueError(f"{output} already exists. Use --output-dir for a separate build.")
    paths, sources = pinned_inputs(data_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    parent = output.parent.resolve()
    stage = parent / f".rewdp-build-{uuid4().hex}"
    stage.mkdir()
    print("Verified all pinned inputs. Reconciling electricity archive members.", flush=True)
    try:
        electricity, cities = write_electricity(paths["electricity"], paths["metadata"], stage, pilot_id)
        weather = write_weather(paths["weather"], stage, cities)
        row_counts = {
            path.name: pq.ParquetFile(path).metadata.num_rows for path in sorted(stage.glob("*.parquet"))
        }
        manifest = {
            "release": "v1",
            "scope": "full" if pilot_id is None else "pilot",
            "pilot_household": pilot_id,
            "sources": sources,
            "preprocessing_sha256": sha256(Path(__file__)),
            "dependency_lock_sha256": sha256(data_dir.parent / "uv.lock"),
            "timestamp_convention": "Recorded clock, date-only values at midnight, timezone unspecified",
            "row_counts": row_counts,
        }
        audit = {"electricity": electricity, "weather": weather}
        for name, record in (("manifest.json", manifest), ("audit.json", audit)):
            (stage / name).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        stage.rename(parent / output.name)
    finally:
        if stage.exists() and stage.resolve() == stage:
            shutil.rmtree(stage)
    for name, count in row_counts.items():
        print(f"{name}: {count:,} rows")
    print(f"Wrote release: {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--household", help="build a one-household pilot, for example H001")
    parser.add_argument("--output-dir", type=Path, help="write to a new directory")
    args = parser.parse_args()
    release = "v1" if args.household is None else f"pilot-{args.household}"
    output = args.output_dir or DATA_DIR / "processed" / release
    lock_path = DATA_DIR.parent / "uv.lock"
    try:
        if args.household and not re.fullmatch(r"H\d{3}", args.household):
            raise ValueError("--household must use a release ID such as H001")
        if not lock_path.is_file():
            raise ValueError("Missing uv.lock. Set up the project environment with uv sync --locked.")
        preprocess(DATA_DIR, output, args.household)
    except (OSError, ValueError, KeyError, BadZipFile) as error:
        print(f"REWD-P preprocessing failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
