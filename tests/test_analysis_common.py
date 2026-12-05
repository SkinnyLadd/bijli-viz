import unittest

import pandas as pd

from scripts.analysis_common import low_coverage_households, usable_day_hours, usable_hour_mask
from scripts.plot_coverage import day_states


def hours_frame(day, eligible, zero_run, observed):
    return pd.DataFrame({
        "household_id": "H001", "city": "Lahore",
        "hour_start": pd.date_range(day, periods=len(eligible), freq="h"),
        "eligible": eligible, "zero_run_minutes": zero_run, "observed_minutes": observed,
    })


class SharedRuleTests(unittest.TestCase):
    def test_usable_hours_exclude_long_zero_runs(self):
        hours = hours_frame("2024-07-01", [True, True, False], [1439, 1440, 0], [60, 60, 30])
        self.assertEqual(usable_hour_mask(hours).tolist(), [True, False, False])
        self.assertEqual(usable_day_hours(hours).tolist(), [1])

    def test_day_states_follow_precedence(self):
        hours = pd.concat([
            hours_frame("2024-07-01", [True] * 20 + [False] * 4, [0] * 24, [60] * 24),           # usable
            hours_frame("2024-07-02", [True] * 19 + [False] * 5, [0] * 24, [60] * 24),           # partial
            hours_frame("2024-07-03", [True] * 24, [2000] * 24, [60] * 24),                      # long zero run
            hours_frame("2024-07-04", [False] * 24, [0] * 24, [0] * 24),                         # gap
        ], ignore_index=True)
        self.assertEqual(day_states(hours)["state"].tolist(), ["usable", "partial", "long_zero", "gap"])

    def test_low_coverage_uses_share_of_monitored_days(self):
        good = hours_frame("2024-07-01", [True] * 48, [0] * 48, [60] * 48)
        weak = hours_frame("2024-07-01", [True] * 24 + [False] * 48, [0] * 72, [60] * 72).assign(household_id="H002")
        self.assertEqual(low_coverage_households(pd.concat([good, weak], ignore_index=True)), ["H002"])
