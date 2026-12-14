"""Draw the dataset at a glance: each home's monitoring period, grouped by city.

Run after preprocessing: uv run --locked python -m scripts.plot_dataset_overview
"""

import argparse
import textwrap
from pathlib import Path

import matplotlib
import pandas as pd
import pyarrow.parquet as pq

from scripts.analysis_common import (CITY_COLORS, CITY_ORDER, FIGURE_ROOT, INK, RELEASE_DIR, SECONDARY_INK, SLIDE_DIR,
                                     SLIDE_SIZE, SOURCE, chart_style, load_hours, slide_style)

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)

FIGURE_DIR = FIGURE_ROOT / "dataset"
CITY_GAP = 1.5  # blank rows between cities


def spans(hours):
    """Each household's first and last observed hour, in city order, with its row position."""
    observed = hours[hours["observed_minutes"].gt(0)]
    table = observed.groupby(["city", "household_id"])["hour_start"].agg(["min", "max"]).reset_index()
    table["city"] = pd.Categorical(table["city"], CITY_ORDER, ordered=True)
    table = table.sort_values(["city", "min", "household_id"]).reset_index(drop=True)
    table["row"] = table.index + table["city"].cat.codes * CITY_GAP
    return table


def figure(table, readings, path, slide=False):
    """The report figure, or with slide=True a larger-text version without the title."""
    if slide:
        slide_style()
    else:
        chart_style()
        plt.rcParams.update({"font.size": 11, "axes.titlesize": 13})
    figure, axis = plt.subplots(figsize=SLIDE_SIZE if slide else (13, 5.6))
    for city, group in table.groupby("city", observed=True):
        color = CITY_COLORS[city]
        axis.hlines(group["row"], group["min"], group["max"], color=color, linewidth=3)
        axis.text(table["min"].min() - pd.Timedelta(days=12), group["row"].mean(),
                  f"{city}\n{len(group)} homes", ha="right", va="center", color=INK, fontsize=15 if slide else 11)
    axis.set_yticks([])
    axis.set_ylim(table["row"].max() + 1, -1)
    axis.set_xlim(table["min"].min().to_period("M").to_timestamp(), table["max"].max() + pd.Timedelta(days=5))
    axis.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    axis.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    axis.grid(axis="y", visible=False)
    if not slide:
        axis.set_title(f"{table['household_id'].nunique()} homes in {table['city'].nunique()} cities, "
                       f"one reading a minute: {readings / 1e6:.1f} million valid readings", loc="left")
    note = ("Each line is one home, from its first to its last recorded minute; gaps inside a line are not shown "
            "(see the coverage view). Source: REWD-P (LUMS Energy Institute).")
    if slide:
        note = f"Each line is one home, from its first to its last recorded minute: {readings / 1e6:.1f} million valid readings. {SOURCE}"
    figure.text(0.01, 0.01, textwrap.fill(note, 190), color=SECONDARY_INK, fontsize=11 if slide else 8.5)
    figure.tight_layout(rect=(0.12 if slide else 0.08, 0.05 if slide else 0.04, 1, 1))
    figure.savefig(path, dpi=200)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    args = parser.parse_args()
    hours = load_hours(args.release, columns=["household_id", "hour_start", "observed_minutes", "valid_minutes"])
    table = spans(hours)
    readings = int(hours["valid_minutes"].sum())
    minutes = pq.ParquetFile(args.release / "household_minute.parquet").metadata.num_rows
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    figure(table, readings, FIGURE_DIR / "overview.png")
    SLIDE_DIR.mkdir(parents=True, exist_ok=True)
    figure(table, readings, SLIDE_DIR / "overview.png", slide=True)
    print(f"Households: {table['household_id'].nunique()}; minute rows: {minutes:,}; valid readings: {readings:,}")
    print(table.groupby("city", observed=True).agg(homes=("household_id", "size"), first=("min", "min"),
                                                   last=("max", "max")).to_string())
    print(f"Wrote {FIGURE_DIR / 'overview.png'}")


if __name__ == "__main__":
    main()
