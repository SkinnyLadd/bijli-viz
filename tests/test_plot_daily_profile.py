import unittest

import pandas as pd

from scripts.plot_daily_profile import day_detail, pick_days, typical_profiles, usable_hours_on_usable_days


def day_hours(day, mean, peak=None, eligible=True, household="H001"):
    """24 hours of one household-day with a constant mean (and peak) load."""
    return pd.DataFrame({
        "household_id": household, "city": "Lahore", "hour_start": pd.date_range(day, periods=24, freq="h"),
        "eligible": eligible, "zero_run_minutes": 0, "mean_load_kw": mean, "peak_load_kw": peak or mean * 2,
    })


class DailyProfileTests(unittest.TestCase):
    def test_profiles_use_only_usable_days(self):
        partial = day_hours("2024-06-03", 9.0)
        partial.loc[5:, "eligible"] = False  # 5 usable hours: below the 20-hour day rule
        hours = pd.concat([day_hours("2024-06-01", 1.0), day_hours("2024-06-02", 3.0), partial], ignore_index=True)
        profile = typical_profiles(usable_hours_on_usable_days(hours))
        self.assertEqual(profile["mean_kw"].unique().tolist(), [2.0])
        self.assertEqual(profile["days"].unique().tolist(), [2])

    def test_days_are_picked_by_rule_with_earliest_tie(self):
        hours = pd.concat([
            day_hours("2024-06-01", 2.5),            # 0.5 from the median (2.0), tied with 06-04; earliest wins
            day_hours("2024-06-02", 1.0),
            day_hours("2024-06-03", 3.0, peak=9.0),  # holds the month's highest peak
            day_hours("2024-06-04", 1.5),
        ], ignore_index=True)
        picks = pick_days(usable_hours_on_usable_days(hours)).set_index("kind")["date"]
        self.assertEqual(picks["typical"], pd.Timestamp("2024-06-01"))
        self.assertEqual(picks["peak"], pd.Timestamp("2024-06-03"))

    def test_unusable_hours_and_invalid_minutes_are_null_not_zero(self):
        date = pd.Timestamp("2024-06-01")
        hours = day_hours(date, 1.0)
        hours.loc[3, "eligible"] = False
        minutes = pd.DataFrame({"timestamp": [date, date + pd.Timedelta(minutes=1), date + pd.Timedelta(minutes=2)],
                                "load_kw": [0.0, 0.0, 0.5], "quality": ["valid", "no_read", "valid"]})
        runs = pd.DataFrame({"start": [date - pd.Timedelta(hours=1)], "end": [date + pd.Timedelta(minutes=9)],
                             "tag": ["likely_supply_cut"]})
        detail = day_detail(date, hours, minutes, runs)
        self.assertIsNone(detail["hour_mean"][3])
        self.assertEqual(detail["hour_mean"][2], 1.0)
        self.assertEqual(detail["minutes"][:4], [0.0, None, 0.5, None])
        self.assertEqual(detail["cuts"], [[0, 9, "likely_supply_cut"]])


if __name__ == "__main__":
    unittest.main()
