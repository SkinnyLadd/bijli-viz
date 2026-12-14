"""Print the evidence for what a REWD-P minute reading measures and where whole hours of data are absent.

Reads the raw electricity archive (for sub-circuit channels the release drops) and the
household-hour table. Run after setup and preprocessing:
uv run --locked python -m scripts.check_minute_readings
"""

import argparse
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from scripts.analysis_common import RELEASE_DIR, load_hours
from scripts.setup_rewdp import DATA_DIR

ARCHIVE = DATA_DIR / "raw" / "rewdp" / "rewdp_dataset.zip"
SAMPLE_ROWS = 40_000  # readings per file for the whole-joule test
JOULE_TOLERANCE = 0.02  # joules; a reading counts as whole if kW x 60,000 lies this close to an integer
AC_ON_FLOOR_KW = 0.8  # AC channels whose typical running power is at least this are tested
SHUFFLES = 50  # random re-orderings for the coincidence baseline


def raw_files(archive):
    """Byte-distinct household CSVs as (name, header, bytes)."""
    seen = set()
    for info in sorted(archive.infolist(), key=lambda entry: entry.filename):
        if not info.filename.endswith(".csv"):
            continue
        raw = archive.read(info)
        digest = hashlib.sha256(raw).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        header = [c.strip().strip('"').strip() for c in raw[:2000].decode("utf-8", "replace").splitlines()[0].split(",")]
        yield info.filename.split("/")[-1], header, raw


def whole_joule_share(raw):
    """Share of positive whole-house readings that equal a whole number of joules per 60 seconds."""
    values = []
    for line in raw[:3_000_000].decode("utf-8", "replace").splitlines()[1:SAMPLE_ROWS + 1]:
        fields = line.split(",")
        text = fields[1].strip().strip('"') if len(fields) > 1 else ""
        try:
            value = float(text)
        except ValueError:
            continue
        if value > 0:
            values.append(value)
    joules = np.array(values) * 60_000
    return float(np.mean(np.abs(joules - np.round(joules)) < JOULE_TOLERANCE)) if len(joules) else float("nan")


def switch_off_fractions(values):
    """Partial-minute fractions at AC switch-offs, and the share of switch-offs that pass one partial minute."""
    x = values.astype("float64")
    running = x[x > 0.3]
    if len(running) < 500 or np.median(running) < AC_ON_FLOOR_KW:
        return None
    on = float(np.median(running))
    before, minute, after = x[:-2], x[1:-1], x[2:]
    steady = np.abs(before - on) < 0.15 * on
    partial = steady & (after < 0.05) & (minute > 0.05) & (minute < 0.9 * on)
    direct = steady & (minute < 0.05)
    count = int(partial.sum() + direct.sum())
    if count <= 100:
        return None
    return minute[partial] / on, partial.sum() / count


def raw_evidence(archive_path):
    joule_shares, partial_shares, fractions, generation = {}, [], [], []
    with ZipFile(archive_path) as archive:
        for name, header, raw in raw_files(archive):
            joule_shares[name] = whole_joule_share(raw)
            load_column = next(c for c in header if c.lower().startswith("usage"))
            generation_columns = [c for c in header if c.lower().startswith("generation")]
            ac_columns = [c for c in header if "AC" in c and "+" not in c][:2]
            if not generation_columns and not ac_columns:
                continue
            frame = pd.read_csv(io.BytesIO(raw), na_values=["NA", ""],
                                dtype={c: "float32" for c in header if c != "datetime"})
            frame.columns = [c.strip() for c in frame.columns]
            for column in ac_columns:
                result = switch_off_fractions(frame[column].to_numpy())
                if result is not None:
                    fractions.extend(result[0].tolist())
                    partial_shares.append(result[1])
            if generation_columns:
                produced = frame[generation_columns[0]]
                circuits = frame[[c for c in frame.columns if c not in ("datetime", load_column, *generation_columns)]]
                difference = frame[load_column] - circuits.sum(axis=1, min_count=1)
                sunny = produced < -0.5
                generation.append({
                    "file": name, "most_generation_kw": round(float(-produced.min()), 2),
                    "usage_minus_circuits_median_sunny_kw": round(float(difference[sunny].median()), 3),
                    "usage_minus_circuits_median_otherwise_kw": round(float(difference[~sunny].median()), 3),
                    "usage_zero_share_sunny": round(float(frame[load_column][sunny].eq(0).mean()), 3),
                })
            del frame

    shares = pd.Series(joule_shares)
    print("Whole-house readings equal to whole joules per 60 seconds:")
    print(f"  Files with over 95% of sampled readings: {int(shares.gt(0.95).sum())} of {len(shares)}")
    print(f"  The rest: {shares[shares.le(0.95)].round(2).to_dict()}")
    print("  Random values would pass about 4% of the time (a 0.04-joule window out of 1).")
    fractions = np.array(fractions)
    print(f"\nAC switch-offs across {len(partial_shares)} channels:")
    print(f"  Share passing one partial minute: median {np.median(partial_shares):.2f} "
          f"(range {min(partial_shares):.2f}-{max(partial_shares):.2f})")
    print(f"  Partial-minute value as a share of running power, quartiles: "
          f"{np.round(np.quantile(fractions, [0.25, 0.5, 0.75]), 2).tolist()} (an even spread would give 0.23, 0.45, 0.68)")
    print(f"  Counts in 0.1-wide bins from 0 to 0.9: {np.histogram(fractions, bins=np.linspace(0, 0.9, 10))[0].tolist()}")
    print("\nHomes with a generation channel (generation is recorded as negative kW):")
    print(pd.DataFrame(generation).to_string(index=False))


def coincidence(hours, state):
    """Per city: hours where at least two homes share a state, against shuffled independent homes."""
    rows = []
    rng = np.random.default_rng(366)
    for city, group in hours.groupby("city"):
        grid = group.pivot_table(index="hour_start", columns="household_id", values=state, aggfunc="first")
        grid = grid.dropna(thresh=5)
        observed = int(grid.sum(axis=1).ge(2).sum())
        baseline = []
        for _ in range(SHUFFLES):
            shuffled = grid.apply(lambda column: pd.Series(
                rng.permutation(column.dropna().to_numpy()), index=column.dropna().index).reindex(column.index))
            baseline.append(int(shuffled.sum(axis=1).ge(2).sum()))
        rows.append({"city": city, "home_hours": int(grid.sum().sum()), "hours_2plus_observed": observed,
                     "hours_2plus_if_independent": round(float(np.mean(baseline)), 1),
                     "hours_3plus_observed": int(grid.sum(axis=1).ge(3).sum())})
    return pd.DataFrame(rows).to_string(index=False)


def outage_evidence(release):
    hours = load_hours(release, columns=["household_id", "hour_start", "expected_minutes", "observed_minutes"])
    hours = hours[hours["expected_minutes"].eq(60)].assign(absent=lambda frame: frame["observed_minutes"].eq(0))
    print("\nHours with no minute rows at all, coinciding across homes in a city "
          "(zero readings are analysed by scripts.classify_zero_runs):")
    print(coincidence(hours, "absent"))
    absent = hours[hours["absent"]]
    shared = absent.groupby("hour_start")["household_id"].nunique().loc[lambda counts: counts.ge(3)]
    print("\nSpells of at least 6 consecutive hours with no readings from at least 3 homes at once:")
    starts = pd.Series(shared.index).diff().ne(pd.Timedelta(hours=1)).cumsum()
    for _, spell in pd.Series(shared.index).groupby(starts.to_numpy()):
        if len(spell) < 6:
            continue
        inside = absent[absent["hour_start"].isin(spell)]
        homes = inside.groupby("household_id")["hour_start"].size().loc[lambda counts: counts.ge(len(spell) // 2)]
        cities = inside[inside["household_id"].isin(homes.index)].groupby("city")["household_id"].unique()
        print(f"  {spell.iloc[0]} to {spell.iloc[-1] + pd.Timedelta(hours=1)} ({len(spell)} h): "
              f"{ {city: sorted(ids) for city, ids in cities.items()} }")


def near_zero_evidence(release):
    """Small positive readings in joules per minute, and how a near-zero cutoff changes long zero runs."""
    cutoffs = {"exact 0": 0.0, "1 J/min": 1.5 / 60_000, "0.25 W": 0.00025, "0.5 W": 0.0005, "1 W": 0.001,
               "2 W": 0.002, "5 W": 0.005}
    edges = [1, 2, 3, 5, 10, 30, 60, 120, 300, 600]
    counts = np.zeros(len(edges) - 1, dtype=int)
    households = pd.read_parquet(release / "households.parquet")
    days = {}
    for household_id in households["household_id"]:
        minutes = pd.read_parquet(release / "household_minute.parquet", columns=["timestamp", "load_kw", "quality"],
                                  filters=[("household_id", "==", household_id)]).sort_values("timestamp")
        times, load = minutes["timestamp"].to_numpy(), minutes["load_kw"].to_numpy()
        valid = minutes["quality"].eq("valid").to_numpy()
        joules = load[valid & (load > 0)] * 60_000
        counts += np.histogram(joules, bins=edges)[0]
        gap = np.r_[True, np.diff(times) != np.timedelta64(1, "m")]
        for name, cutoff in cutoffs.items():
            near = valid & (load <= cutoff)
            run = np.cumsum(gap | np.r_[True, near[1:] != near[:-1]])
            long = near & (np.bincount(run)[run] >= 1440)
            days[(household_id, name)] = len(np.unique(times[long].astype("datetime64[D]")))
    print("\nPositive valid readings below 10 W, in joules per minute (1 J/min = 0.0167 W):")
    for low, high, count in zip(edges[:-1], edges[1:], counts):
        print(f"  {low}-{high} J/min ({low / 60:.2f}-{high / 60:.2f} W): {count:,}")
    table = pd.Series(days).unstack()[list(cutoffs)].join(households.set_index("household_id"))
    print("\nCalendar days touched by a run of 24 h or more at or below each cutoff, by city:")
    print(table.groupby("city").sum().T.assign(total=lambda frame: frame.sum(axis=1)).to_string())


def copy_evidence(release):
    """Copied days and hours stamped at minute 00, by household, from the release's quality flags."""
    from scripts.preprocess_rewdp import HOUR_STAMPED_ROWS

    flagged = pd.read_parquet(release / "household_minute.parquet",
                              columns=["household_id", "timestamp", "quality", "source_rows"],
                              filters=[("quality", "in", ["repeated", "conflict"])])
    repeated = flagged[flagged["quality"].eq("repeated")]
    print("\nDays stored as repeated (exact copies of another day of the same home):")
    for household_id, group in repeated.groupby("household_id"):
        days = sorted(group["timestamp"].dt.date.unique())
        print(f"  {household_id}: {len(days)} days, {len(group):,} minutes: {[str(day) for day in days]}")
    stamped = flagged[flagged["quality"].eq("conflict") & flagged["timestamp"].dt.minute.eq(0)
                      & flagged["source_rows"].ge(HOUR_STAMPED_ROWS)]
    print(f"\nHours whose readings are all stamped at minute 00 ({HOUR_STAMPED_ROWS}+ rows in one minute-00 conflict):")
    print(stamped.groupby("household_id").agg(hours=("timestamp", "size"), first=("timestamp", "min"),
                                              last=("timestamp", "max"), rows_min=("source_rows", "min"),
                                              rows_max=("source_rows", "max")).to_string())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    args = parser.parse_args()
    raw_evidence(args.archive)
    outage_evidence(args.release)
    near_zero_evidence(args.release)
    copy_evidence(args.release)


if __name__ == "__main__":
    main()
