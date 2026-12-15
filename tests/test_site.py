"""Check the public source files without a build or a local data release."""

import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
ORIGIN = "https://bijli-viz.pages.dev"
PDFS = {
    "/bijli-viz-report.pdf": ROOT / "report/bijli-viz-report.pdf",
    "/bijli-viz-slides.pdf": ROOT / "presentation/bijli-viz.pdf",
}


class Page(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.url = ORIGIN + "/" + file.relative_to(SITE).as_posix()
        self.tags = []
        self.words = []
        self.title = ""
        self.feed(file.read_text(encoding="utf8"))

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, text):
        if self.lasttag == "title":
            self.title += text.strip()
        self.words.append(text.strip())

    def elements(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


class PublicSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = [Page(file) for file in SITE.rglob("*.html")]

    def test_pages(self):
        for page in self.pages:
            with self.subTest(url=page.url):
                self.assertTrue(page.elements("html")[0].get("lang"))
                self.assertEqual(len(page.elements("h1")), 1)
                self.assertEqual(len(page.elements("title")), 1)
                self.assertTrue(page.title)
                self.assertTrue(any(m.get("content") for m in page.elements("meta")
                                    if m.get("name") == "description"))
                for image in page.elements("img"):
                    self.assertIn("alt", image)
                for chart in page.elements("svg"):
                    if chart.get("aria-hidden") != "true":
                        self.assertEqual(chart.get("role"), "img")
                        self.assertTrue(chart.get("aria-label"))
                text = " ".join(page.words)
                names = r"(?:Ahsan Adil|Maryam Riaz|Jawad Alam)"
                number = r"\b\d{6}\b"
                if re.search(fr"{names}.{{0,40}}{number}|{number}.{{0,40}}{names}", text):
                    self.fail("Registration-style number near an author")

    def test_chart_pages_link_to_publisher(self):
        publisher = "https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html"
        for page in self.pages:
            if page.elements("canvas") or any(svg.get("role") == "img" for svg in page.elements("svg")):
                with self.subTest(url=page.url):
                    self.assertIn(publisher, [link.get("href") for link in page.elements("a")])

    def test_links_and_resources(self):
        unresolved = set()

        def check(base, target, external_link=False):
            url = urlsplit(urljoin(base, target))
            if (url.scheme, url.netloc) != ("https", "bijli-viz.pages.dev"):
                self.assertTrue(external_link, "Off-site resource")
                return
            path = url.path
            file = PDFS.get(path, SITE / path.lstrip("/"))
            if path.startswith("/data/homes/"):
                file = ROOT / "figures/daily_profile/data" / path.removeprefix("/data/homes/")
            if path.endswith("/"):
                file /= "index.html"
            if not file.is_file():
                unresolved.add(path)

        for page in self.pages:
            for tag, attrs in page.tags:
                for key in ("href", "src"):
                    if key in attrs:
                        check(page.url, attrs[key], tag == "a")
                if attrs.get("property") == "og:image":
                    check(page.url, attrs["content"])
        for module in SITE.rglob("*.js"):
            source = module.read_text(encoding="utf8")
            for target in re.findall(r"""(?:from\s+|fetch\(|import\(?)["']([^"']+)""", source):
                check(ORIGIN + "/" + module.relative_to(SITE).as_posix(), target)
        for css in SITE.rglob("*.css"):
            for target in re.findall(r"""url\(['"]?([^)'"]+)""", css.read_text(encoding="utf8")):
                check(ORIGIN + "/" + css.relative_to(SITE).as_posix(), target)
        profiles = ROOT / "figures/daily_profile/data/profiles.json"
        for home in json.loads(profiles.read_text(encoding="utf8"))["households"]:
            check(ORIGIN, f"/data/homes/{home['id']}.json")
        self.assertEqual(unresolved, set())

    def test_data_copy(self):
        quality = json.loads((SITE / "data/quality.json").read_text(encoding="utf8"))
        coverage = quality["coverage"]
        page = Page(SITE / "data/index.html")
        copy = " ".join(page.words)
        label = page.elements("canvas")[0]["aria-label"]
        days = "".join(home["days"] for home in coverage["homes"])
        counts = coverage["counts"]
        labels = {"usable": "Usable", "partial": "Partial",
                  "long_zero": "Near zero for a day", "gap": "No readings"}
        for state, name in labels.items():
            self.assertEqual(days.count(str(coverage["states"].index(state))), counts[state])
            fact = f"{name} {counts[state]:,}"
            self.assertIn(fact, copy)
            self.assertIn(fact, label)
        monitored = sum(counts[state] for state in labels)
        self.assertIn(f"Out of {monitored:,} days of readings, {counts['usable']:,} have", copy)
        self.assertIn(f"{len(coverage['homes'])} homes", copy)

        copied = quality["copied"]
        may, august = copied["may"], copied["august"]
        self.assertEqual(len(may), len(august))
        matching = []
        for i in range(0, len(may), 24):
            hours = may[i:i+24]
            if len(hours) == 24 and None not in hours and hours == august[i:i+24]:
                matching.append(copied["first_day"] + i // 24)
        self.assertEqual(matching, list(range(15, 27)))
        self.assertIn("Twelve days that appear twice", copy)
        span = f"{matching[0]} to {matching[-1]}"
        self.assertIn(f"In one {copied['city']} home, {span} May and {span} August 2024 "
                      f"match on all {len(matching)*1440:,} minutes", copy)
        self.assertIn(f"Home {copied['home']}, hourly averages", copy)

    def test_home_copy(self):
        story = json.loads((SITE / "data/story.json").read_text(encoding="utf8"))
        page = Page(SITE / "index.html")
        copy = " ".join(page.words + [s["aria-label"] for s in page.elements("svg")
                                     if s.get("role") == "img"])
        timing = story["timing"]
        ramadan = timing["ramadan"]
        averages = story["averaging"]
        loads = [home["kw"] for home in story["homes"]]
        self.assertIn(f"{ramadan['higher']} of {ramadan['homes']} homes", copy)
        self.assertIn(f"Median of {timing['season']['homes']} homes", copy)
        self.assertIn(f"{averages['hours']:,} hours", copy)
        self.assertIn(f"15 minutes, which keep {averages['kept']['15']:.0%}", copy)
        self.assertIn(f"Hourly averages keep {averages['kept']['60']:.0%}", copy)
        self.assertIn(f"{max(loads)/min(loads):.0f} times", copy)
        self.assertIn(f"{min(loads):.3f} kW", copy)
        self.assertIn(f"{max(loads):.2f} kW", copy)

        cities = story["weather"]["cities"]
        self.assertIn(f"reaches {cities['Peshawar']['temperature'][-1][1]:.1f} times normal", copy)
        self.assertIn(f"Islamabad's is {cities['Islamabad']['temperature'][-1][1]:.2f}.", copy)
