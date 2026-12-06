import unittest

import pandas as pd

from scripts.plot_household_comparison import MIN_MONTH_DAYS, all_month_rows, month_rows, monthly_summary, ordered


def daily(household, start, loads):
    return pd.DataFrame({"household_id": household, "date": pd.date_range(start, periods=len(loads), freq="D"),
                         "daily_mean_kw": loads})


class HouseholdComparisonTests(unittest.TestCase):
    def setUp(self):
        self.days = pd.concat([
            daily("H001", "2024-01-01", [1.0] * 10),                 # January only
            daily("H001", "2024-06-01", [3.0] * 10),                 # June only
            daily("H002", "2024-06-01", [2.0] * (MIN_MONTH_DAYS - 1)),  # too few June days
        ], ignore_index=True)
        self.monthly = monthly_summary(self.days)

    def test_monthly_medians_use_only_that_months_days(self):
        january = self.monthly.query("household_id == 'H001' and month == 1")
        self.assertEqual(january[["median_kw", "days"]].values.tolist(), [[1.0, 10]])

    def test_short_months_drop_from_that_month_but_stay_in_all_months(self):
        self.assertEqual(month_rows(self.monthly, 6)["household_id"].tolist(), ["H001"])
        overall = all_month_rows(self.monthly).set_index("household_id")
        self.assertEqual(overall.index.tolist(), ["H001", "H002"])
        self.assertEqual(overall.loc["H001", ["median_kw", "low_kw", "high_kw", "months"]].tolist(), [2.0, 1.0, 3.0, 2])

    def test_flagged_homes_are_kept_and_grouped_by_city(self):
        table = pd.DataFrame({"city": ["Skardu", "Lahore"], "solar": [True, False], "low_coverage": [False, True]},
                             index=pd.Index(["H001", "H002"], name="household_id"))
        rows = ordered(all_month_rows(self.monthly), table)
        self.assertEqual(rows["household_id"].tolist(), ["H002", "H001"])  # Lahore precedes Skardu
        self.assertEqual(rows[["solar", "low_coverage"]].values.tolist(), [[False, True], [True, False]])


if __name__ == "__main__":
    unittest.main()
