import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import pandas as pd

from scripts.preprocess_rewdp import (
    circuit_states,
    clean_minutes,
    electricity_members,
    METADATA_NUMERIC_FIELDS,
    METADATA_TEXT_FIELDS,
    household_lookup,
    household_metadata,
    preprocess,
    recorded_timestamps,
    summarize_hours,
    zero_run_lengths,
)


class PreprocessingTests(unittest.TestCase):
    def test_timestamps_keep_the_recorded_clock(self):
        values = pd.Series([
            "2024-01-02", "2024-01-02 17:10:00", "2024-01-02T17:10:00",
            "2024-01-02 17:10:15", "2024-01-02T17:10:00+05:00", "2024-02-30",
        ], dtype="string")
        timestamps = recorded_timestamps(values)
        self.assertIsNone(timestamps.dt.tz)
        self.assertEqual(timestamps.iloc[0], pd.Timestamp("2024-01-02 00:00:00"))
        self.assertEqual(timestamps.iloc[1], pd.Timestamp("2024-01-02 17:10:00"))
        self.assertEqual(timestamps.iloc[1], timestamps.iloc[2])
        self.assertTrue(timestamps.iloc[3:].isna().all())

    def test_blank_circuit_zeros_are_no_reads_and_flat_zeros_stay_valid(self):
        circuits = pd.DataFrame({
            "AC (kW)": ["NA", "0", "", "0.5", "NA", "NA"],
            "Kitchen (kW)": ["NA", "0", "NA", "0", "NA", "0"],
        }, dtype="string")
        states = circuit_states(circuits)
        self.assertEqual(states.tolist(), ["blank", "all_zero", "blank", "some_load", "blank", "all_zero"])
        self.assertEqual(circuit_states(circuits.iloc[:, :0]).tolist(), ["none"] * 6)

        frame = pd.DataFrame({
            "datetime": ["2024-01-02 00:00:00", "2024-01-02 00:01:00", "2024-01-02 00:02:00",
                         "2024-01-02 00:03:00", "2024-01-02 00:04:00", "2024-01-02 00:04:00"],
            "load_kw": ["0", "0", "0.3", "0", "0", "0.2"],
            "circuit_state": states,
        })
        minutes, audit = clean_minutes(frame, "H001")
        self.assertEqual(minutes["quality"].tolist(), ["no_read", "valid", "valid", "valid", "valid"])
        self.assertTrue(pd.isna(minutes.loc[0, "load_kw"]))
        self.assertEqual(minutes["load_kw"].iloc[1:].tolist(), [0, 0.3, 0, 0.2])
        self.assertEqual(audit["no_read_minutes"], 1)
        self.assertEqual(audit["zero_minutes_all_circuits_zero"], 1)
        self.assertEqual(audit["zero_minutes_with_circuit_load"], 1)

    def test_missing_zeros_and_conflicts_keep_distinct_meanings(self):
        frame = pd.DataFrame({
            "datetime": [
                "2024-01-02", "2024-01-02 00:00:00", "2024-01-02 00:00:00",
                "2024-01-02 00:01:00", "2024-01-02 00:01:00",
                "2024-01-02 00:03:00", "2024-01-02 00:04:00", "invalid",
            ],
            "load_kw": ["0", "0.0", "", "1", "2", "bad", "-0.25", "4"],
        }, dtype="string")
        minutes, audit = clean_minutes(frame, "H001")

        self.assertEqual(minutes["quality"].tolist(), ["valid", "conflict", "missing", "valid"])
        self.assertEqual(minutes["source_rows"].tolist(), [3, 2, 1, 1])
        self.assertEqual(minutes.iloc[0]["load_kw"], 0)
        self.assertEqual(minutes.iloc[-1]["load_kw"], -0.25)
        self.assertTrue(minutes["load_kw"].iloc[1:3].isna().all())
        self.assertEqual(audit["source_rows"], 8)
        self.assertEqual(audit["invalid_timestamp_rows"], 1)
        self.assertEqual(audit["repeated_key_excess_rows"], 3)
        self.assertEqual(audit["missing_source_load_rows"], 1)
        self.assertEqual(audit["invalid_source_load_rows"], 1)
        self.assertEqual(audit["zero_load_minutes"], 1)
        self.assertEqual(audit["negative_load_minutes"], 1)
        hour = summarize_hours(minutes).iloc[0]
        self.assertEqual(hour["expected_minutes"], 5)
        self.assertEqual(hour["observed_minutes"], 4)
        self.assertEqual(hour["valid_minutes"], 2)
        self.assertEqual(hour["conflicting_minutes"], 1)
        self.assertFalse(hour["eligible"])

    def test_exact_repeated_days_are_marked_on_every_copy(self):
        day = [f"{value / 1000:.3f}" for value in range(1440)]
        frame = pd.DataFrame({
            "datetime": pd.date_range("2024-05-01", periods=5 * 1440, freq="min").strftime("%Y-%m-%d %H:%M:%S"),
            # 1 May and 3 May repeat; 2 May differs in one minute; 4 and 5 May are identical but flat.
            "load_kw": day + day[:-1] + ["9"] + day + ["0"] * 2880,
        }, dtype="string")
        minutes, audit = clean_minutes(frame, "H001")

        quality = minutes.groupby(minutes["timestamp"].dt.day)["quality"].unique().map(list)
        self.assertEqual(quality.tolist(), [["repeated"], ["valid"], ["repeated"], ["valid"], ["valid"]])
        self.assertTrue(minutes.loc[minutes["quality"].eq("repeated"), "load_kw"].isna().all())
        self.assertEqual(audit["repeated_day_minutes"], 2880)
        self.assertFalse(summarize_hours(minutes).loc[0, "eligible"])

    def test_only_complete_hours_have_load_statistics(self):
        starts = pd.date_range("2024-07-01 00:58", periods=62, freq="min").append(
            pd.date_range("2024-07-01 03:00", periods=2, freq="min")
        )
        frame = pd.DataFrame({
            "datetime": starts.strftime("%Y-%m-%d %H:%M:%S"),
            "load_kw": ["2"] * 61 + ["4", "2", ""],
        }, dtype="string")
        minutes, _ = clean_minutes(frame, "H001")
        hours = summarize_hours(minutes)

        self.assertEqual(hours["expected_minutes"].tolist(), [2, 60, 60, 2])
        self.assertEqual(hours["observed_minutes"].tolist(), [2, 60, 0, 2])
        self.assertEqual(hours["valid_minutes"].tolist(), [2, 60, 0, 1])
        self.assertEqual(hours["eligible"].tolist(), [False, True, False, False])
        self.assertAlmostEqual(hours.loc[1, "mean_load_kw"], 122 / 60)
        self.assertEqual(hours.loc[1, "peak_load_kw"], 4)
        self.assertTrue(hours.loc[~hours["eligible"], ["mean_load_kw", "peak_load_kw"]].isna().all().all())

    def test_zero_runs_span_hours_and_break_at_gaps_or_missing_readings(self):
        # 01:00-02:29 is one 90-minute zero run that continues across the hour boundary.
        # At 02:30 a missing reading ends it; 02:31-02:32 forms a new run that a gap
        # at 02:33 ends; 02:34 is a separate one-minute run.
        starts = pd.date_range("2024-07-01 01:00", periods=93, freq="min").append(
            pd.DatetimeIndex(["2024-07-01 02:34"])
        )
        frame = pd.DataFrame({
            "datetime": starts.strftime("%Y-%m-%d %H:%M:%S"),
            "load_kw": ["0"] * 90 + ["", "0", "0", "0"],
        }, dtype="string")
        minutes, _ = clean_minutes(frame, "H001")
        hours = summarize_hours(minutes)

        self.assertEqual(zero_run_lengths(minutes).iloc[-4:].tolist(), [0, 2, 2, 1])
        self.assertEqual(hours["zero_minutes"].tolist(), [60, 33])
        self.assertEqual(hours["zero_run_minutes"].tolist(), [90, 90])
        self.assertTrue(hours.loc[0, "eligible"])
        self.assertEqual(hours.loc[0, "peak_load_kw"], 0)

    def test_near_zero_readings_continue_a_zero_run(self):
        # 1 J per minute (0.0000167 kW) is the meter's smallest step and continues a run; 2 W ends it.
        starts = pd.date_range("2024-07-01 00:00", periods=6, freq="min")
        frame = pd.DataFrame({
            "datetime": starts.strftime("%Y-%m-%d %H:%M:%S"),
            "load_kw": ["0", "0.0000166667", "0.0005", "0.002", "0", "0"],
        }, dtype="string")
        minutes, _ = clean_minutes(frame, "H001")
        self.assertEqual(zero_run_lengths(minutes).tolist(), [3, 3, 3, 0, 2, 2])
        hour = summarize_hours(minutes).iloc[0]
        self.assertEqual(hour["zero_minutes"], 3)
        self.assertEqual(hour["near_zero_minutes"], 5)

    def test_metadata_text_is_standardized_and_unknown_values_stop_the_build(self):
        columns = {column: ["0", "0"] for column in METADATA_NUMERIC_FIELDS}
        columns.update({column: [next(iter(mapping)), None] for column, (_, mapping) in METADATA_TEXT_FIELDS.items()})
        columns.update({"House": ["House#1", "House#2"], "City": ["Lahore", "Lahore"], "Room Dimensions": ["", ""]})
        metadata = pd.DataFrame(columns, dtype="string")
        metadata["Roof Type"] = [" Cemeted ", "solar Panel"]
        metadata["Covered Area"] = ["17.5", None]
        lookup = {("Lahore", 1): "H001", ("Lahore", 2): "H002"}

        attributes = household_metadata(metadata, lookup)
        self.assertEqual(attributes["roof"].tolist(), ["cemented", "solar_panels"])
        self.assertTrue(pd.isna(attributes.loc[1, "tenure"]))
        self.assertTrue(pd.isna(attributes.loc[1, "covered_area"]))
        self.assertEqual(attributes.loc[0, "covered_area"], 17.5)

        metadata["Doors Type"] = ["Wooden", "Steel"]
        with self.assertRaisesRegex(ValueError, r"unmapped values: \['steel'\]"):
            household_metadata(metadata, lookup)
        metadata["Doors Type"] = ["Wooden", None]
        metadata["Kitchen"] = ["1.5", "1"]
        with self.assertRaisesRegex(ValueError, "fractional counts"):
            household_metadata(metadata, lookup)

    def test_household_lookup_requires_matching_city_and_number(self):
        metadata = pd.DataFrame({"House": ["House#2", "House#1"], "City": ["Multan", " Lahore "]})
        self.assertEqual(
            household_lookup(metadata, [("Multan", 2), ("Lahore", 1)]),
            {("Lahore", 1): "H001", ("Multan", 2): "H002"},
        )
        with self.assertRaisesRegex(ValueError, "Household keys do not match"):
            household_lookup(metadata, [("Lahore", 2), ("Multan", 1)])

    def test_file_identity_requires_equal_bytes_and_household_key(self):
        original = "datetime,Usage (kW)\n2024-01-02,1\n"
        buffer = io.BytesIO()
        with ZipFile(buffer, "w") as archive:
            archive.writestr("source/Lahore/lahore_House1.csv", original)
            archive.writestr("source/Lahore/lahore_House1_copy.csv", original)
        with ZipFile(buffer) as archive:
            self.assertEqual(len(electricity_members(archive)[("Lahore", 1)]), 2)
        with ZipFile(buffer, "a") as archive:
            archive.writestr("source/Lahore/lahore_House1_other.csv", original.replace(",1\n", ",2\n"))
        with ZipFile(buffer) as archive, self.assertRaisesRegex(ValueError, "CSVs differ"):
            electricity_members(archive)

    def test_existing_release_is_preserved(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            release = folder / "v1"
            release.mkdir()
            manifest = release / "manifest.json"
            manifest.write_text("original", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "already exists"):
                preprocess(folder, release, None)
            self.assertEqual(manifest.read_text(encoding="utf-8"), "original")
