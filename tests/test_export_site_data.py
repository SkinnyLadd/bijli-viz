"""Check published findings against the website files without reading the local release."""

import json
import unittest
from collections import Counter
from pathlib import Path
from statistics import mean

from scripts.export_site_data import number

SITE_DATA = Path(__file__).resolve().parents[1] / "site" / "data"


class SiteDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story = json.loads((SITE_DATA / "story.json").read_text(encoding="utf-8"))
        cls.quality = json.loads((SITE_DATA / "quality.json").read_text(encoding="utf-8"))

    def test_timing(self):
        season = self.story["timing"]["season"]
        self.assertEqual(season["homes"], 52)
        for name, peak in [("winter", 21), ("summer", 1)]:
            values = season[name]
            self.assertEqual(len(values), 24)
            self.assertEqual(values.index(max(values)), peak)
        ramadan = self.story["timing"]["ramadan"]
        self.assertEqual((ramadan["homes"], ramadan["higher"], ramadan["change_points"]), (51, 47, 34.8))
        self.assertEqual(len(ramadan["before"]), 24)
        self.assertEqual(len(ramadan["first"]), 24)

    def test_averaging(self):
        data = self.story["averaging"]
        self.assertEqual((data["home"], data["city"], data["date"]), ("H006", "Islamabad", "2024-06-23"))
        self.assertEqual(len(data["minutes"]), 1440)
        self.assertEqual(data["hours"], 453946)
        self.assertEqual(data["kept"], {"1": 1.0, "5": 0.955, "15": 0.856, "30": 0.759, "60": 0.666})

    def test_heatmap(self):
        loss = self.story["heatmap"]["loss"]
        self.assertEqual(len(loss), 24)
        self.assertTrue(all(len(row) == 12 for row in loss))
        winter = mean(loss[h][m - 1] for h in range(9, 17) for m in (12, 1, 2))
        summer = mean(loss[h][m - 1] for h in range(5) for m in range(5, 10))
        self.assertEqual(round(winter, 2), 0.50)
        self.assertEqual(round(summer, 2), 0.19)

    def test_weather(self):
        weather = self.story["weather"]
        self.assertEqual((weather["homes"], weather["days"]), (50, 16357))
        hottest = {"Islamabad": 1.55, "Karachi": 2.05, "Lahore": 1.74, "Multan": 2.20, "Peshawar": 2.37}
        self.assertEqual(list(weather["cities"]), list(hottest))
        for city, bins in weather["cities"].items():
            for variable in ("temperature", "dew"):
                centres = [row[0] for row in bins[variable]]
                self.assertEqual(centres, sorted(set(centres)))
                self.assertTrue(all(len(row) == 6 and row[4] >= 30 for row in bins[variable]))
            self.assertEqual(round(bins["temperature"][-1][1], 2), hottest[city])

    def test_homes(self):
        loads = [home["kw"] for home in self.story["homes"]]
        self.assertEqual(len(loads), 59)
        self.assertEqual(round(max(loads) / min(loads)), 45)

    def test_coverage(self):
        data = self.quality["coverage"]
        expected = {"usable": 18781, "partial": 1036, "long_zero": 766, "gap": 917, "not_monitored": 8118}
        self.assertEqual(data["states"], list(expected))
        self.assertEqual(data["counts"], expected)
        rows = [home["days"] for home in data["homes"]]
        self.assertEqual(len(rows), 59)
        self.assertEqual(len({len(row) for row in rows}), 1)
        self.assertEqual(Counter("".join(rows)), {str(i): count for i, count in enumerate(expected.values())})

    def test_copied_days(self):
        data = self.quality["copied"]
        self.assertEqual((data["home"], data["city"], data["first_day"]), ("H039", "Multan", 12))
        may, august = data["may"], data["august"]
        self.assertEqual((len(may), len(august)), (432, 432))
        start, end = (15 - data["first_day"]) * 24, (27 - data["first_day"]) * 24
        self.assertEqual(may[start:end], august[start:end])
        self.assertNotEqual(may[:start], august[:start])
        self.assertNotEqual(may[end:], august[end:])

    def test_number(self):
        self.assertIsNone(number(float("nan")))
        self.assertEqual(number(0), 0)
        self.assertEqual(number(1.2346), 1.235)
        for value in (float("inf"), float("-inf")):
            with self.assertRaises(ValueError):
                number(value)


if __name__ == "__main__":
    unittest.main()
