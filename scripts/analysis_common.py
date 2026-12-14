"""Shared analysis rules and chart style, so every view applies the same decisions.

The rules implement docs/PROJECT_CONTEXT.md#analysis-decisions; change them there first.
"""

from pathlib import Path

import pandas as pd

from scripts.setup_rewdp import DATA_DIR

RELEASE_DIR = DATA_DIR / "processed" / "v4"
ZERO_RUNS_DIR = DATA_DIR / "processed" / "zero_runs"
FIGURE_ROOT = Path(__file__).resolve().parents[1] / "figures"

# Hours overlapping a zero-load run at least this long are left out of comparisons.
ZERO_RUN_CUTOFF_MINUTES = 24 * 60
# A household-day enters daily comparisons with at least this many usable hours.
MIN_DAY_HOURS = 20
# Skardu's weather file does not represent Skardu, so weather views leave the city out.
WEATHER_EXCLUDED_CITIES = {"Skardu"}
# Households with under this share of monitored days usable are marked low-coverage, not dropped.
LOW_COVERAGE_SHARE = 0.5
CITY_ORDER = ["Islamabad", "Karachi", "Lahore", "Multan", "Peshawar", "Skardu"]

# Colours checked with a colour-vision-deficiency validator. Six city colours pass only
# for lines and adjacent bars; in scatter plots, compare cities by position instead.
INK, SECONDARY_INK, GRID = "#191919", "#666666", "#e6e6e6"
PRIMARY, SECONDARY = "#257de0", "#f47230"
CITY_COLORS = dict(zip(CITY_ORDER, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]))
SEQUENTIAL_BLUES = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]


def load_hours(release=RELEASE_DIR, columns=None):
    """The household-hour table with each household's city."""
    hours = pd.read_parquet(release / "household_hour.parquet", columns=columns)
    return hours.merge(pd.read_parquet(release / "households.parquet"), on="household_id")


def load_metadata(release=RELEASE_DIR):
    """Household attributes with each household's city and a `solar` flag.

    `solar` marks homes with rooftop solar panels or a net meter. Their `load_kw` is total
    consumption, but their grid demand differs, so views can show them separately.
    """
    metadata = pd.read_parquet(release / "household_metadata.parquet")
    metadata = metadata.merge(pd.read_parquet(release / "households.parquet"), on="household_id")
    metadata["solar"] = metadata["roof"].eq("solar_panels").fillna(False) | metadata["grid_connection"].eq(
        "net_metered").fillna(False)
    return metadata


def usable_hour_mask(hours):
    """Eligible hours (all 60 minutes valid) that do not overlap a long zero-load run."""
    return hours["eligible"] & hours["zero_run_minutes"].lt(ZERO_RUN_CUTOFF_MINUTES)


def usable_day_hours(hours):
    """Usable hours per household-day, for every household-day with an hour bin."""
    usable = usable_hour_mask(hours)
    return usable.groupby([hours["household_id"], hours["hour_start"].dt.normalize().rename("date")]).sum()


def supply_cut_share(hours, zero_runs_dir=ZERO_RUNS_DIR):
    """Share of each household's recorded minutes inside runs tagged as likely supply cuts.

    Comparisons keep those minutes as zero (electricity actually used); report this share beside
    them. For demand while power is on, drop hours with `likely_supply_cut_minutes` > 0 from
    `supply_cut_hours.parquet` before aggregating. Run scripts.classify_zero_runs first.
    """
    tagged = pd.read_parquet(zero_runs_dir / "supply_cut_hours.parquet")
    cut = tagged.groupby("household_id")["likely_supply_cut_minutes"].sum()
    recorded = hours.groupby("household_id")["observed_minutes"].sum()
    return cut.reindex(recorded.index, fill_value=0) / recorded


def low_coverage_households(hours):
    """Households whose share of monitored days with MIN_DAY_HOURS usable hours is below LOW_COVERAGE_SHARE."""
    share = usable_day_hours(hours).ge(MIN_DAY_HOURS).groupby(level="household_id").mean()
    return sorted(share.index[share.lt(LOW_COVERAGE_SHARE)])


def chart_style():
    """Seaborn and matplotlib defaults for the project's static figures."""
    import seaborn as sns

    sns.set_theme(style="whitegrid", rc={
        "axes.edgecolor": GRID, "grid.color": GRID, "axes.labelcolor": SECONDARY_INK,
        "xtick.color": SECONDARY_INK, "ytick.color": SECONDARY_INK, "text.color": INK,
        "axes.titlesize": 12, "axes.titleweight": "bold", "font.size": 10,
    })


SLIDE_DIR = FIGURE_ROOT / "slides"
SLIDE_SIZE = (12.3, 5.0)  # inches: a chart's area on a 16:9 slide, so text prints at the sizes set below
SOURCE = "Source: REWD-P (LUMS Energy Institute)."


def slide_style():
    """chart_style at presentation size, for figures placed on a slide at SLIDE_SIZE."""
    import matplotlib.pyplot as plt

    chart_style()
    plt.rcParams.update({"font.size": 15, "axes.titlesize": 17, "axes.labelsize": 15, "xtick.labelsize": 14,
                         "ytick.labelsize": 14, "legend.fontsize": 14})
