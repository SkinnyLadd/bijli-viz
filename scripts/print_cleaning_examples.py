"""Print before-and-after snapshots of three cleaning rules for the technical report.

Each example pairs rows from the original files with the same rows in the release:
a no-read zero (the first minutes of H050's longest no-read run), an hour whose readings were
all stamped at minute 00 (H018's first such hour after midnight, since the file writes midnight as a
bare date), and metadata spellings that map to one label.
Examples are chosen by rule, not by eye. Read-only: nothing is written.
"""

from zipfile import ZipFile

import pandas as pd

from scripts.analysis_common import RELEASE_DIR
from scripts.preprocess_rewdp import (DATA_DIR, HOUR_STAMPED_ROWS, LOAD_COLUMNS, METADATA_TEXT_FIELDS, electricity_members,
                                      household_lookup, pinned_inputs, recorded_timestamps)

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 20)


def raw_rows(archive, members, lookup, household_id, start, end):
    """The household's original CSV as text: timestamp, whole-house load, and the sub-circuit cells as written."""
    key = next(key for key, name in lookup.items() if name == household_id)
    with archive.open(members[key][0]) as stream:
        frame = pd.read_csv(stream, dtype="string", keep_default_na=False)
    frame.columns = [name.strip() for name in frame.columns]
    timestamps = recorded_timestamps(frame["datetime"])
    frame = frame[timestamps.between(start, end)]
    load = next(iter(LOAD_COLUMNS.intersection(frame.columns)))
    circuits = [name for name in frame.columns
                if name not in ("datetime", load) and not name.lower().startswith("generation")]
    return pd.DataFrame({"datetime": frame["datetime"].str.strip(), load: frame[load],
                         f"{len(circuits)} sub-circuits": frame[circuits].agg(" | ".join, axis=1),
                         "parsed": timestamps.loc[frame.index]})


def release_rows(household_id, start, end):
    minutes = pd.read_parquet(RELEASE_DIR / "household_minute.parquet",
                              columns=["timestamp", "load_kw", "quality", "source_rows", "circuit_state"],
                              filters=[("household_id", "==", household_id)])
    return minutes[minutes["timestamp"].between(start, end)].reset_index(drop=True)


def no_read_example(archive, members, lookup):
    minutes = release_rows("H050", pd.Timestamp.min, pd.Timestamp.max)
    no_read = minutes["quality"].eq("no_read")
    consecutive = minutes["timestamp"].diff().eq(pd.Timedelta(minutes=1))
    runs = (~consecutive | ~no_read).cumsum()[no_read]
    longest = runs.value_counts().idxmax()
    run = minutes.loc[runs.index[runs.eq(longest)], "timestamp"]
    print(f"H050's longest no-read run: {len(run):,} minutes, {run.iloc[0]} to {run.iloc[-1]} "
          f"({len(run) / 1440:.2f} days)")
    start = run.iloc[0] - pd.Timedelta(minutes=2)
    end = run.iloc[0] + pd.Timedelta(minutes=2)
    raw = raw_rows(archive, members, lookup, "H050", start, end)
    print("\nBefore (original file):")
    print(raw.drop(columns="parsed").to_string(index=False))
    print("\nAfter (release):")
    print(release_rows("H050", start, end).to_string(index=False))


def hour_stamped_example(archive, members, lookup):
    minutes = release_rows("H018", pd.Timestamp.min, pd.Timestamp.max)
    stamped = minutes[minutes["quality"].eq("conflict") & minutes["timestamp"].dt.minute.eq(0)
                      & minutes["source_rows"].ge(HOUR_STAMPED_ROWS)]
    print(f"\nH018's minute-00 conflicts: {len(stamped)} hours, {stamped['timestamp'].iloc[0]} to "
          f"{stamped['timestamp'].iloc[-1]}")
    hour = stamped.loc[stamped["timestamp"].dt.hour.gt(0), "timestamp"].iloc[0]
    within = raw_rows(archive, members, lookup, "H018", hour, hour + pd.Timedelta(minutes=59))
    load = within.columns[1]
    readings = pd.to_numeric(within[load], errors="coerce")
    at_00 = within.pop("parsed").eq(hour)
    print(f"\nBefore (original file), {hour:%d %b %Y %H}:00-{hour:%H}:59: {len(within)} rows.")
    print(f"  Stamped {hour:%H}:00: {at_00.sum()} rows, {readings[at_00].nunique()} distinct readings, "
          f"{readings[at_00].min()} to {readings[at_00].max()} kW")
    print(f"  Stamped {hour:%H}:01-{hour:%H}:59: {(~at_00).sum()} rows, readings {sorted(readings[~at_00].unique().tolist())}, "
          f"sub-circuits {sorted(within.loc[~at_00, within.columns[2]].unique())}")
    print("First rows of each kind:")
    print(pd.concat([within[at_00].head(3), within[~at_00].head(2)]).to_string(index=False))
    after = release_rows("H018", hour, hour + pd.Timedelta(minutes=59))
    print(f"\nAfter (release): {len(after)} minute row(s) in that hour; qualities "
          f"{after['quality'].value_counts().to_dict()}. First three:")
    print(after.head(3).to_string(index=False))


def metadata_example(metadata_path):
    workbook = pd.read_excel(metadata_path, dtype="string").rename(columns=str.strip)
    rows = []
    for source, (name, mapping) in METADATA_TEXT_FIELDS.items():
        values = workbook[source].dropna().str.strip()
        for raw, count in values.value_counts().items():
            rows.append({"field": name, "workbook_value": raw, "label": mapping[raw.lower()], "households": count})
    table = pd.DataFrame(rows)
    # Labels that more than one workbook spelling maps to: the inconsistent categories.
    variants = table[table.groupby(["field", "label"])["workbook_value"].transform("nunique").gt(1)]
    print(f"\nMetadata: {table['field'].nunique()} text fields, {len(table)} distinct workbook values, "
          f"{table.groupby(['field', 'label']).ngroups} labels. Labels with more than one spelling:")
    print(variants.sort_values(["field", "label", "households"], ascending=[True, True, False]).to_string(index=False))


def main():
    paths, _ = pinned_inputs(DATA_DIR)
    metadata = pd.read_excel(paths["metadata"], dtype="string")
    with ZipFile(paths["electricity"]) as archive:
        members = electricity_members(archive)
        lookup = household_lookup(metadata, members.keys())
        no_read_example(archive, members, lookup)
        hour_stamped_example(archive, members, lookup)
    metadata_example(paths["metadata"])


if __name__ == "__main__":
    main()
