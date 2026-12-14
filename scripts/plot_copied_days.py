"""Draw H039's copied days: 15-26 May and 15-26 August 2024 match minute for minute.

The release stores both copies as missing, so this reads the original readings from the pinned
source archive. Run after setup: uv run --locked python -m scripts.plot_copied_days
"""

import argparse
import textwrap
from zipfile import ZipFile

import matplotlib
import pandas as pd

from scripts.analysis_common import (FIGURE_ROOT, PRIMARY, SECONDARY, SECONDARY_INK, SLIDE_DIR, SLIDE_SIZE, SOURCE,
                                     chart_style, slide_style)
from scripts.preprocess_rewdp import (electricity_members, household_lookup, numeric_values, pinned_inputs,
                                      read_electricity, recorded_timestamps)
from scripts.setup_rewdp import DATA_DIR

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)

FIGURE_DIR = FIGURE_ROOT / "data_issues"
HOUSEHOLD = "H039"
COPIES = {"May": pd.Timestamp("2024-05-15"), "August": pd.Timestamp("2024-08-15")}
COPY_DAYS = 12
MARGIN_DAYS = 3  # days shown on each side, where the two months differ


def source_minutes(household_id):
    """One household's whole-house readings from the original file, one value per minute key. A 0 whose
    sub-circuits are all blank is a no-read, as in the release, so it is missing rather than zero load."""
    paths, _ = pinned_inputs(DATA_DIR)
    metadata = pd.read_excel(paths["metadata"], dtype="string")
    with ZipFile(paths["electricity"]) as archive:
        members = electricity_members(archive)
        key = {name: key for key, name in household_lookup(metadata, members.keys()).items()}[household_id]
        frame = read_electricity(archive, members[key][0])
    load = numeric_values(frame["load_kw"])[0]
    load = load.mask(load.eq(0) & frame["circuit_state"].eq("blank"))
    readings = pd.Series(load.to_numpy(), index=recorded_timestamps(frame["datetime"]).to_numpy())
    readings = readings[readings.index.notna()]
    return readings.groupby(level=0).min()


def windows(readings):
    """Each copy and its margin as a minute series, indexed by minutes from the window's start."""
    span = pd.Timedelta(days=COPY_DAYS + 2 * MARGIN_DAYS)
    result = {}
    for month, start in COPIES.items():
        first = start - pd.Timedelta(days=MARGIN_DAYS)
        minutes = pd.date_range(first, first + span, freq="min", inclusive="left")
        result[month] = pd.Series(readings.reindex(minutes).to_numpy(), index=range(len(minutes)))
    return result


def evidence(series):
    may, august = series["May"], series["August"]
    inside = slice(MARGIN_DAYS * 1440, (MARGIN_DAYS + COPY_DAYS) * 1440)
    same = may.eq(august)
    both = may.notna() & august.notna()
    outside = both.copy()
    outside.iloc[inside] = False
    print(f"{HOUSEHOLD}: inside the copied days, {int(same.iloc[inside].sum()):,} of {COPY_DAYS * 1440:,} minutes are "
          f"equal ({may.iloc[inside].nunique():,} distinct values)")
    print(f"In the {MARGIN_DAYS} days on each side: {int(same[outside].sum()):,} of {int(outside.sum()):,} minutes with "
          f"readings in both months are equal; minutes with readings before the copy: "
          f"{ {month: int(values.iloc[:MARGIN_DAYS * 1440].notna().sum()) for month, values in series.items()} }")


def figure(series, path, slide=False):
    """The report figure, or with slide=True a larger-text version without the title and method note."""
    if slide:
        slide_style()
    else:
        chart_style()
        plt.rcParams.update({"font.size": 11, "axes.titlesize": 13})
    figure, axis = plt.subplots(figsize=(SLIDE_SIZE[0], 4.1) if slide else (13, 4.8))
    hours = {month: values.groupby(values.index // 60).mean() for month, values in series.items()}
    axis.axvspan(MARGIN_DAYS * 24, (MARGIN_DAYS + COPY_DAYS) * 24, color=SECONDARY_INK, alpha=0.08, linewidth=0)
    axis.plot(hours["May"].index, hours["May"], color=PRIMARY, linewidth=2.4, label="May 2024")
    axis.plot(hours["August"].index, hours["August"], color=SECONDARY, linewidth=1.6, linestyle=(0, (3, 2)),
              label="August 2024")
    top = max(hours["May"].max(), hours["August"].max())
    axis.text((MARGIN_DAYS + COPY_DAYS / 2) * 24, top * 1.12, "15–26 May and 15–26 August: identical, minute for minute",
              ha="center", va="bottom", color="#191919", fontsize=15 if slide else 11, fontweight="bold")
    first_day = COPIES["May"].day - MARGIN_DAYS
    ticks = range(0, (COPY_DAYS + 2 * MARGIN_DAYS) * 24 + 1, 72)
    axis.set_xticks(list(ticks), [str(first_day + tick // 24) for tick in ticks])
    axis.set_xlim(0, (COPY_DAYS + 2 * MARGIN_DAYS) * 24)
    axis.set_ylim(0, top * 1.3)
    axis.set_xlabel("Day of the month")
    axis.set_ylabel("Hourly mean load (kW)")
    if not slide:
        axis.set_title(f"The same 12 days, twice: {HOUSEHOLD} (Multan)", loc="left")
    axis.legend(loc="upper left", frameon=False)
    note = ("Hourly means of the minute readings in the original file; gaps have no reading. August has no readings "
            "from 12 to 14, and from the 27th the two months differ. "
            "The cleaned release stores both copies as missing, because nothing shows which dates are genuine. "
            "Source: REWD-P (LUMS Energy Institute).")
    if slide:
        note = f"{HOUSEHOLD} (Multan), hourly means of the original minute readings. {SOURCE}"
    figure.text(0.01, 0.01, textwrap.fill(note, 190), color=SECONDARY_INK, fontsize=11 if slide else 8.5)
    figure.tight_layout(rect=(0, 0.06, 1, 1))
    figure.savefig(path, dpi=200)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args()
    series = windows(source_minutes(HOUSEHOLD))
    evidence(series)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    figure(series, FIGURE_DIR / "copied_days.png")
    SLIDE_DIR.mkdir(parents=True, exist_ok=True)
    figure(series, SLIDE_DIR / "copied_days.png", slide=True)
    print(f"Wrote {FIGURE_DIR / 'copied_days.png'} and {SLIDE_DIR / 'copied_days.png'}")


if __name__ == "__main__":
    main()
