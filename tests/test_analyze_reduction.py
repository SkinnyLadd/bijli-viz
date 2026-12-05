import unittest

import numpy as np
import pandas as pd

from scripts.analyze_reduction import block_peaks, hour_peaks, usable_days


class ReductionTests(unittest.TestCase):
    def test_block_peaks_shrink_a_one_minute_spike(self):
        hour = np.ones((1, 60))
        hour[0, 7] = 6
        peaks = {name: value[0] for name, value in block_peaks(hour).items()}

        self.assertEqual(peaks["peak_1"], 6)
        self.assertAlmostEqual(peaks["peak_5"], 10 / 5)
        self.assertAlmostEqual(peaks["peak_15"], 20 / 15)
        self.assertAlmostEqual(peaks["peak_30"], 35 / 30)
        self.assertAlmostEqual(peaks["peak_60"], 65 / 60)

    def test_hour_peaks_use_only_eligible_hours(self):
        timestamps = pd.date_range("2024-07-01 00:00", periods=180, freq="min")
        minutes = pd.DataFrame({"timestamp": timestamps, "load_kw": np.arange(180, dtype=float)})
        minutes.loc[90, "load_kw"] = np.nan  # makes the second hour ineligible
        hours = pd.DataFrame({
            "household_id": "H001",
            "hour_start": pd.date_range("2024-07-01 00:00", periods=3, freq="h"),
            "eligible": [True, False, True],
            "zero_run_minutes": 0,
        })
        peaks = hour_peaks(minutes, hours)

        self.assertEqual(peaks["hour_start"].dt.hour.tolist(), [0, 2])
        self.assertEqual(peaks["peak_1"].tolist(), [59, 179])
        self.assertEqual(peaks["peak_60"].tolist(), [29.5, 149.5])

    def test_usable_days_need_twenty_hours(self):
        hour_starts = pd.date_range("2024-07-01", periods=20, freq="h").append(
            pd.date_range("2024-07-02", periods=19, freq="h"))
        hours = pd.DataFrame({
            "household_id": "H001", "city": "Lahore", "hour_start": hour_starts,
            "peak_1": 2.0, "peak_60": 1.0,
        })
        days = usable_days(hours)

        self.assertEqual(days["date"].tolist(), [pd.Timestamp("2024-07-01")])
        self.assertEqual(days.loc[0, "usable_hours"], 20)
