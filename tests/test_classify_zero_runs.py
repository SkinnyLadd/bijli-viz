import unittest

import pandas as pd

from scripts.classify_zero_runs import hour_stamped_starts, household_runs, shared_starts, tag


class ZeroRunTests(unittest.TestCase):
    def test_runs_split_by_kind_and_gaps(self):
        minutes = pd.DataFrame({
            "timestamp": pd.to_datetime(["2024-01-01 00:00", "2024-01-01 00:01", "2024-01-01 00:02",
                                         "2024-01-01 00:03", "2024-01-01 00:05", "2024-01-01 00:06"]),
            "load_kw": [0.0, 0.0, None, 0.4, 0.0, 0.0],
            "quality": ["valid", "valid", "no_read", "valid", "valid", "valid"],
            "circuit_state": ["all_zero", "all_zero", "blank", "some_load", "none", "none"],
        })
        runs = household_runs(minutes)
        self.assertEqual(runs["kind"].tolist(), ["flat", "blank", "unverifiable"])
        self.assertEqual(runs["minutes"].tolist(), [2, 1, 2])

    def test_tags_need_long_shared_starts_not_rain(self):
        runs = pd.DataFrame({
            "household_id": ["H051", "H052", "H053", "H054", "H011", "H012", "H001"],
            "city": ["Skardu", "Skardu", "Skardu", "Skardu", "Karachi", "Karachi", "Islamabad"],
            "start": pd.to_datetime(["2024-01-01 10:00", "2024-01-01 10:01", "2024-01-01 15:00", "2024-01-01 15:01",
                                     "2024-07-01 10:00", "2024-07-02 10:00", "2024-07-01 10:00"]),
            "minutes": [20, 30, 20, 3, 40, 40, 40],
            "kind": ["flat", "flat", "flat", "flat", "blank", "blank", "blank"],
            # H012's run starts in rain but is shared with no home, so rain alone gives it no cause.
            "rain_at_start": [False, False, False, False, True, True, True],
        })
        runs["shared_start"] = shared_starts(runs)
        runs["other_city_start"] = shared_starts(runs, same_city=False)
        self.assertEqual(tag(runs).tolist(),
                         ["likely_supply_cut", "likely_supply_cut", "zero_unknown", "zero_unknown",
                          "likely_collection_gap", "no_read", "likely_collection_gap"])

    def test_hour_stamped_starts_need_a_minute_00_conflict_holding_an_hour(self):
        minutes = pd.DataFrame({
            "timestamp": pd.to_datetime(["2024-08-01 10:00", "2024-08-01 11:00", "2024-08-01 12:05"]),
            "quality": ["conflict", "conflict", "conflict"],
            "source_rows": [60, 2, 60],
        })
        self.assertEqual(hour_stamped_starts(minutes), {pd.Timestamp("2024-08-01 10:01")})
