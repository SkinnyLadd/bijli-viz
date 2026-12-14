import unittest

import numpy as np
import pandas as pd

from scripts.analyze_daily_timing import home_profiles, paired_change, usable_day_hours


def hours_for(household_id, dates, load_at):
    """Complete, eligible days for one home; load_at(date, hour) gives each hour's mean load."""
    rows = [{"household_id": household_id, "hour_start": pd.Timestamp(date) + pd.Timedelta(hours=hour),
             "eligible": True, "zero_run_minutes": 0, "mean_load_kw": load_at(pd.Timestamp(date), hour)}
            for date in dates for hour in range(24)]
    return pd.DataFrame(rows)


class DailyTimingTests(unittest.TestCase):
    def test_profiles_are_relative_to_each_home_and_changes_are_paired(self):
        before, after = pd.date_range("2024-03-05", periods=4), pd.date_range("2024-03-12", periods=4)
        # A small home and a ten-times larger one both double their 04:00 load in the later week.
        small = hours_for("H001", before.append(after),
                          lambda date, hour: 0.2 if hour == 4 and date >= after[0] else 0.1)
        large = hours_for("H002", before.append(after),
                          lambda date, hour: 2.0 if hour == 4 and date >= after[0] else 1.0)
        usable = usable_day_hours(pd.concat([small, large], ignore_index=True))

        first, second = home_profiles(usable, before, 4), home_profiles(usable, after, 4)
        self.assertTrue(np.allclose(first, 1))
        self.assertAlmostEqual(second.loc["H001", 4], 0.2 / (2.5 / 24))
        self.assertAlmostEqual(second.loc["H001", 4], second.loc["H002", 4])

        change = paired_change(first, second)
        self.assertEqual(change.loc[4, "higher"], 2)
        self.assertEqual(change.loc[3, "higher"], 0)

    def test_homes_without_enough_days_are_left_out(self):
        dates = pd.date_range("2024-03-05", periods=3)
        usable = usable_day_hours(hours_for("H001", dates, lambda date, hour: 1.0))
        self.assertTrue(home_profiles(usable, dates, 4).empty)


if __name__ == "__main__":
    unittest.main()
