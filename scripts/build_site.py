# /// script
# requires-python = ">=3.12"
# dependencies = ["pymupdf==2.2"]
# ///
"""Build the static public site with a redacted copy of the report."""

import re
import shutil
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def public_report():
    output = DIST / "bijli-viz-report.pdf"
    with pymupdf.open(ROOT / "report" / output.name) as report:
        cover = report[0]
        numbers = set(re.findall(r"\b\d{6}\b", cover.get_text()))
        if not numbers:
            raise ValueError("No registration numbers detected on the cover")
        for number in numbers:
            for box in cover.search_for(number):
                cover.add_redact_annot(box, fill=False)
        cover.apply_redactions(
            images=pymupdf.PDF_REDACT_IMAGE_NONE,
            graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
        )
        report.save(output, garbage=4, deflate=True)
    with pymupdf.open(output) as public:
        text = "\n".join(page.get_text() for page in public)
    if any(number in text for number in numbers):
        output.unlink()
        raise ValueError("Report redaction failed")


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "site", DIST)
    homes = DIST / "data" / "homes"
    homes.mkdir()
    for source in (ROOT / "figures/daily_profile/data").glob("*.json"):
        shutil.copyfile(source, homes / source.name)
    shutil.copyfile(ROOT / "presentation/bijli-viz.pdf", DIST / "bijli-viz-slides.pdf")
    public_report()
    files = [path for path in DIST.rglob("*") if path.is_file()]
    print(f"{len(files)} files, {sum(path.stat().st_size for path in files):,} bytes")


if __name__ == "__main__":
    main()
