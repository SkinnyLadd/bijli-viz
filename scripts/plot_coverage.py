"""Draw which household-days the analyses can use, from the household-hour table.

Run after preprocessing: uv run --locked python -m scripts.plot_coverage
"""

import argparse
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from scripts.analysis_common import (CITY_ORDER, FIGURE_ROOT, MIN_DAY_HOURS, PRIMARY, RELEASE_DIR, SECONDARY_INK,
                                     ZERO_RUN_CUTOFF_MINUTES, chart_style, load_hours, low_coverage_households,
                                     usable_hour_mask)

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

FIGURE_DIR = FIGURE_ROOT / "coverage"
# Day states in order of precedence; colours pass the colour-vision checks for all pairs.
STATES = [
    ("usable", f"Usable ({MIN_DAY_HOURS}+ usable hours)", PRIMARY),
    ("partial", f"Partial (under {MIN_DAY_HOURS} usable hours)", "#f2a600"),
    ("long_zero", "Long zero-load run (24 h+)", "#ec4647"),
    ("gap", "No readings (gap)", "#bdbdbd"),
    ("not_monitored", "Outside monitoring period", "#f5f5f5"),
]
CODES = {name: code for code, (name, _, _) in enumerate(STATES)}


def day_states(hours):
    """One state per household-day that has an hour bin in the release.

    A day is usable with at least MIN_DAY_HOURS usable hours. Otherwise it is a long
    zero-load day if any hour overlaps a long zero run, partial if any minute has a
    valid reading, and a gap if none has (including days of no-reads).
    """
    days = hours.assign(
        date=hours["hour_start"].dt.normalize(),
        usable=usable_hour_mask(hours),
        long_zero=hours["zero_run_minutes"].ge(ZERO_RUN_CUTOFF_MINUTES),
        observed=hours["valid_minutes"].gt(0),
    ).groupby(["household_id", "city", "date"]).agg(
        usable_hours=("usable", "sum"), long_zero_hours=("long_zero", "sum"), observed_hours=("observed", "sum"),
    ).reset_index()
    days["state"] = np.select(
        [days["usable_hours"].ge(MIN_DAY_HOURS), days["long_zero_hours"].gt(0), days["observed_hours"].gt(0)],
        ["usable", "long_zero", "partial"], default="gap")
    return days


def state_grid(days):
    """Household-by-date grid of state codes; dates outside a household's span are not monitored."""
    households = (days[["household_id", "city"]].drop_duplicates()
                  .assign(order=lambda frame: frame["city"].map(CITY_ORDER.index))
                  .sort_values(["order", "household_id"]))
    dates = pd.date_range(days["date"].min(), days["date"].max(), freq="D")
    codes = days.assign(code=days["state"].map(CODES)).pivot(index="household_id", columns="date", values="code")
    grid = codes.reindex(index=households["household_id"], columns=dates).fillna(CODES["not_monitored"]).astype(int)
    hours = days.pivot(index="household_id", columns="date", values="usable_hours").reindex_like(grid)
    return grid, hours, households


def static_figure(grid, households, path):
    figure, axis = plt.subplots(figsize=(13, 10))
    axis.imshow(grid.to_numpy(), aspect="auto", interpolation="none",
                cmap=ListedColormap([color for _, _, color in STATES]), vmin=0, vmax=len(STATES) - 1)
    axis.grid(False)
    axis.set_yticks(range(len(grid)), grid.index, fontsize=6)
    months = [index for index, date in enumerate(grid.columns) if date.day == 1]
    axis.set_xticks(months, [grid.columns[index].strftime("%b\n%Y")
                             if grid.columns[index].month == 1 or index == months[0]
                             else grid.columns[index].strftime("%b") for index in months], fontsize=8)
    cities = households["city"].tolist()
    for row in range(1, len(cities)):
        if cities[row] != cities[row - 1]:
            axis.axhline(row - 0.5, color="white", linewidth=3)
    for city in CITY_ORDER:
        rows = [index for index, name in enumerate(cities) if name == city]
        axis.text(len(grid.columns) + 4, np.mean(rows), city, va="center", ha="left", fontsize=10, color=SECONDARY_INK)
    counts = pd.Series(grid.to_numpy().ravel()).value_counts()
    axis.legend(handles=[Patch(facecolor=color, edgecolor="#bdbdbd", label=f"{label}: {counts.get(code, 0):,} days")
                         for code, (_, label, color) in enumerate(STATES)],
                loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=3, frameon=False, fontsize=9)
    axis.set_title("Which household-days can the analyses use?", loc="left")
    axis.set_ylabel("Household (grouped by city)")
    figure.text(0.01, 0.01, f"One row per household, one column per day. A usable hour has all 60 minutes valid and does not "
                f"overlap a run of 24 h or more at or below 0.5 W (zero load). Source: REWD-P (LUMS Energy Institute).",
                color=SECONDARY_INK, fontsize=8)
    figure.tight_layout(rect=(0, 0.03, 0.95, 1))
    figure.savefig(path, dpi=200)
    plt.close(figure)


def interactive_figure(grid, hours, households, path):
    labels = np.array([label for _, label, _ in STATES], dtype=object)
    colorscale = []
    for code, (_, _, color) in enumerate(STATES):
        colorscale += [[code / len(STATES), color], [(code + 1) / len(STATES), color]]
    usable = hours.fillna(0).astype(int).to_numpy()
    city = np.repeat(households["city"].to_numpy()[:, None], grid.shape[1], axis=1)
    figure = go.Figure(go.Heatmap(
        z=grid.to_numpy(), x=grid.columns, y=grid.index, zmin=-0.5, zmax=len(STATES) - 0.5,
        colorscale=colorscale, customdata=np.dstack([labels[grid.to_numpy()], usable, city]),
        hovertemplate="%{y} (%{customdata[2]}), %{x|%d %b %Y}<br>%{customdata[0]}<br>"
                      "%{customdata[1]} usable hours<extra></extra>",
        colorbar={"tickvals": list(range(len(STATES))), "ticktext": list(labels), "title": "Day state"},
    ))
    figure.update_layout(
        title="Which household-days can the analyses use? (hover for details; drag to zoom)"
              "<br><sup>Source: REWD-P (LUMS Energy Institute).</sup>",
        yaxis={"autorange": "reversed", "title": "Household (grouped by city)", "tickfont": {"size": 8}},
        xaxis={"title": "Date"}, template="plotly_white", height=900,
    )
    figure.write_html(path, include_plotlyjs="cdn", div_id="coverage")


def coverage_options(hours, days, window=("2023-11-01", "2024-06-30")):
    """City mean of household mean daily load under the three coverage options in issue #4."""
    kept = hours[usable_hour_mask(hours)]
    daily = kept.groupby(["city", "household_id", kept["hour_start"].dt.normalize().rename("date")])["mean_load_kw"].mean()
    usable = days.loc[days["state"].eq("usable"), ["household_id", "date"]]
    daily = daily.reset_index().merge(usable, on=["household_id", "date"])
    in_window = daily[daily["date"].between(*window)]
    by_home = lambda frame: frame.groupby(["city", "household_id"])["mean_load_kw"].mean().groupby("city").mean()
    table = pd.DataFrame({
        "all_homes": by_home(daily),
        "without_low_coverage": by_home(daily[~daily["household_id"].isin(low_coverage_households(hours))]),
        f"{window[0]}_to_{window[1]}": by_home(in_window),
    })
    print(f"\nCity mean of household mean daily load (kW) under each coverage option; the window keeps "
          f"{len(in_window):,} of {len(daily):,} usable days:")
    print(table.round(3).to_string())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    release = parser.parse_args().release

    hours = load_hours(release, columns=["household_id", "hour_start", "eligible", "valid_minutes",
                                         "zero_run_minutes", "mean_load_kw"])
    days = day_states(hours)
    grid, usable_hours, households = state_grid(days)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    chart_style()
    static_figure(grid, households, FIGURE_DIR / "coverage.png")
    interactive_figure(grid, usable_hours, households, FIGURE_DIR / "coverage_interactive.html")

    print(f"Grid: {grid.shape[0]} households x {grid.shape[1]} days "
          f"({grid.columns[0]:%d %b %Y} to {grid.columns[-1]:%d %b %Y})")
    print("Household-days by state:")
    print(days["state"].value_counts().reindex([name for name, _, _ in STATES[:-1]]).to_string())
    print(f"Days outside a household's monitoring period: {int((grid == CODES['not_monitored']).sum().sum()):,}")
    share = days.assign(usable=days["state"].eq("usable")).groupby(["city", "household_id"])["usable"].mean()
    print("Share of monitored days that are usable, by city (min / median / max across households):")
    print(share.groupby("city").agg(["min", "median", "max"]).round(3).to_string())
    print("Households with under half their monitored days usable:")
    print(share[share.lt(0.5)].round(3).to_string())
    coverage_options(hours, days)
    print(f"Wrote figures to {FIGURE_DIR}")


if __name__ == "__main__":
    main()
