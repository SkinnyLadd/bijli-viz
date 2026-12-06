import unittest

import pandas as pd

from scripts.plot_weather_association import MIN_BIN_DAYS, add_relative_load, binned, weather_days


class WeatherAssociationTests(unittest.TestCase):
    def test_weather_is_joined_by_daily_mean_and_skardu_dropped(self):
        weather = pd.DataFrame({
            "city": ["Lahore", "Lahore", "Skardu"],
            "hour_start": pd.to_datetime(["2024-06-01 01:00", "2024-06-01 13:00", "2024-06-01 13:00"]),
            "temperature": [20.0, 30.0, 5.0], "dew": [10.0, 14.0, 0.0],
        })
        days = pd.DataFrame({"household_id": ["H021", "H051"], "city": ["Lahore", "Skardu"],
                             "date": pd.to_datetime(["2024-06-01", "2024-06-01"]), "daily_mean_kw": [1.0, 0.2]})
        joined = weather_days(days, weather)
        self.assertEqual(joined["household_id"].tolist(), ["H021"])
        self.assertEqual(joined[["temperature", "dew"]].values.tolist(), [[25.0, 12.0]])

    def test_relative_load_uses_each_homes_own_median(self):
        days = pd.DataFrame({"household_id": ["H001"] * 3 + ["H002"] * 3, "daily_mean_kw": [1, 2, 4, 10, 20, 40]})
        self.assertEqual(add_relative_load(days)["relative_load"].tolist(), [0.5, 1.0, 2.0, 0.5, 1.0, 2.0])

    def test_two_degree_bins_and_thin_flag(self):
        days = pd.DataFrame({
            "household_id": "H001", "city": "Lahore",
            "temperature": [20.0] * MIN_BIN_DAYS + [21.9] + [22.0] * (MIN_BIN_DAYS - 1),
            "relative_load": [1.0] * (2 * MIN_BIN_DAYS),
        })
        table = binned(days, "temperature", "relative_load").set_index("bin")
        self.assertEqual(table["days"].to_dict(), {20.0: MIN_BIN_DAYS + 1, 22.0: MIN_BIN_DAYS - 1})
        self.assertEqual(table["thin"].to_dict(), {20.0: False, 22.0: True})


if __name__ == "__main__":
    unittest.main()
