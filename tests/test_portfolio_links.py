import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

FIGURES = Path(__file__).resolve().parents[1] / "figures"


class PageReferences(HTMLParser):
    """Collect every href and src, and any image without a text description."""

    def __init__(self):
        super().__init__()
        self.targets, self.images_without_alt = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.targets += [attrs[name] for name in ("href", "src") if attrs.get(name)]
        if tag == "img" and not (attrs.get("alt") or "").strip():
            self.images_without_alt.append(attrs.get("src"))


class PortfolioPageTests(unittest.TestCase):
    def setUp(self):
        self.page = PageReferences()
        self.page.feed((FIGURES / "index.html").read_text(encoding="utf-8"))

    def test_every_local_link_and_image_exists(self):
        local = [target for target in self.page.targets if not urlsplit(target).scheme and not target.startswith("#")]
        self.assertTrue(local)
        missing = [target for target in local if not (FIGURES / urlsplit(target).path).is_file()]
        self.assertEqual(missing, [])

    def test_every_image_has_a_text_description(self):
        self.assertEqual(self.page.images_without_alt, [])


if __name__ == "__main__":
    unittest.main()
