"""Draw the data-reduction figures from the tables written by scripts.analyze_reduction.

Run after the analysis: uv run --locked python -m scripts.plot_reduction
"""

import argparse
import json
import textwrap
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns

from scripts.analysis_common import (CITY_COLORS, FIGURE_ROOT, INK, PRIMARY, SECONDARY, SECONDARY_INK, SLIDE_DIR,
                                     SLIDE_SIZE, SOURCE, RELEASE_DIR, SEQUENTIAL_BLUES, chart_style, slide_style)
from scripts.analyze_reduction import WINDOWS
from scripts.setup_rewdp import DATA_DIR

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

FIGURE_DIR = FIGURE_ROOT / "reduction"
MINUTE_COLOR, HOURLY_COLOR = PRIMARY, SECONDARY
BLUES = LinearSegmentedColormap.from_list("blues", SEQUENTIAL_BLUES)


def retained_shares(peaks):
    usable = peaks[peaks["usable"] & peaks["peak_1"].gt(0)]
    return pd.DataFrame({w: usable[f"peak_{w}"] / usable["peak_1"] for w in WINDOWS}).assign(city=usable["city"])


def example_day(days, release):
    """The full household-day whose daily-maximum loss is closest to the median, so the example is typical."""
    full = days[days["usable_hours"].eq(24)].copy()
    full["loss"] = 1 - full["daily_max_hourly_mean_kw"] / full["daily_peak_kw"]
    full["distance"] = (full["loss"] - full["loss"].median()).abs()
    chosen = full.sort_values(["distance", "household_id", "date"]).iloc[0]
    start, end = chosen["date"], chosen["date"] + pd.Timedelta(days=1)
    minutes = pd.read_parquet(release / "household_minute.parquet", columns=["timestamp", "load_kw"], filters=[
        ("household_id", "==", chosen["household_id"]), ("timestamp", ">=", start), ("timestamp", "<", end)])
    hours = minutes.set_index("timestamp")["load_kw"].resample("h").mean()
    return chosen, minutes, hours


def comparison_figure(peaks, days, release, path, slide=False):
    """The report figure, or with slide=True a larger-text version (call last: it changes the style)."""
    chosen, minutes, hours = example_day(days, release)
    shares = retained_shares(peaks)
    if slide:
        slide_style()
    figure, (left, right) = plt.subplots(1, 2, figsize=SLIDE_SIZE if slide else (13, 4.6),
                                         gridspec_kw={"width_ratios": [1.6, 1]})

    left.plot(minutes["timestamp"], minutes["load_kw"], color=MINUTE_COLOR, linewidth=1.4 if slide else 1,
              label="Minute readings")
    step_x = list(hours.index) + [hours.index[-1] + pd.Timedelta(hours=1)]
    left.stairs(hours.values, step_x, baseline=None, color=HOURLY_COLOR, linewidth=2.6 if slide else 2,
                label="Hourly mean")
    left.set_title(f"A. One {'ordinary' if slide else 'typical'} day: {chosen['household_id']} ({chosen['city']}), "
                   f"{chosen['date']:%d %b %Y}", loc="left")
    left.set_ylabel("Whole-house load (kW)")
    left.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%H:%M"))
    left.set_ylim(bottom=0)
    left.legend(loc="upper left", frameon=False)

    median = shares[list(WINDOWS)].median() * 100
    q25, q75 = shares[list(WINDOWS)].quantile(0.25) * 100, shares[list(WINDOWS)].quantile(0.75) * 100
    right.fill_between(WINDOWS, q25, q75, color=MINUTE_COLOR, alpha=0.18, linewidth=0, label="Middle 50% of hours")
    right.plot(WINDOWS, median, color=MINUTE_COLOR, linewidth=2, marker="o", markersize=6, label="Median hour")
    # On a slide, label only the two windows the talk quotes, so the labels have room.
    for window, value in median.items() if not slide else median[[15, 60]].items():
        right.annotate(f"{value:.0f}%", (window, value), textcoords="offset points", xytext=(0, 10 if slide else 8),
                       ha="right" if slide and window == 60 else "center", color=INK,
                       fontsize=14 if slide else 9, fontweight="bold" if slide else "normal")
    right.set_title("B. Peak kept, all homes" if slide else "B. Peak kept as the averaging window grows", loc="left")
    right.set_xlabel("Averaging window (minutes)")
    right.set_ylabel("% of the minute peak" if slide else "Highest block mean as % of minute peak")
    right.set_xticks(WINDOWS)
    right.set_ylim(0, 110)
    right.legend(loc="lower left", frameon=False)
    figure.text(0.01, 0.01, f"Panel B: {len(shares):,} complete household-hours with a positive peak; "
                f"long zero-load runs excluded. {SOURCE}", color=SECONDARY_INK, fontsize=11 if slide else 8)
    figure.tight_layout(rect=(0, 0.05 if slide else 0.04, 1, 1))
    figure.savefig(path, dpi=200)
    plt.close(figure)
    return chosen


def interactive_retention(peaks, path):
    shares = retained_shares(peaks)
    figure = go.Figure()
    overall = shares[list(WINDOWS)]
    figure.add_trace(go.Scatter(x=list(WINDOWS) + list(WINDOWS)[::-1],
                                y=list(overall.quantile(0.75) * 100) + list(overall.quantile(0.25) * 100)[::-1],
                                fill="toself", fillcolor="rgba(37,125,224,0.15)", line={"width": 0},
                                name="All cities: middle 50%", hoverinfo="skip"))
    figure.add_trace(go.Scatter(x=list(WINDOWS), y=overall.median() * 100, mode="lines+markers",
                                name="All cities: median", line={"color": INK, "width": 3}, marker={"size": 9},
                                hovertemplate="%{x}-minute blocks: %{y:.1f}% of minute peak<extra>All cities</extra>"))
    for city, group in shares.groupby("city"):
        figure.add_trace(go.Scatter(
            x=list(WINDOWS), y=group[list(WINDOWS)].median() * 100, mode="lines+markers", name=city,
            line={"color": CITY_COLORS[city], "width": 2}, marker={"size": 8},
            customdata=[len(group)] * len(WINDOWS),
            hovertemplate="%{x}-minute blocks: %{y:.1f}% of minute peak<br>%{customdata:,} household-hours"
                          f"<extra>{city}</extra>"))
    figure.update_layout(
        title="Share of the minute peak kept at each averaging window (median household-hour)",
        xaxis={"title": "Averaging window (minutes)", "tickvals": list(WINDOWS)},
        yaxis={"title": "Highest block mean as % of minute peak", "range": [0, 105]},
        template="plotly_white", hovermode="closest",
        legend={"title": "Click to show or hide a city"},
        annotations=[{"text": "Complete household-hours with a positive peak; long zero-load runs excluded. "
                              "Source: REWD-P (LUMS Energy Institute).",
                      "showarrow": False, "xref": "paper", "yref": "paper", "x": 0, "y": -0.18,
                      "font": {"size": 11, "color": SECONDARY_INK}}],
    )
    figure.write_html(path, include_plotlyjs="cdn", div_id="peak-retention")


def city_boxplot(peaks, path):
    usable = peaks[peaks["usable"] & peaks["peak_1"].gt(0)]
    households = (1 - usable["peak_60"] / usable["peak_1"]).groupby(
        [usable["city"], usable["household_id"]]).median().mul(100).rename("loss").reset_index()
    order = sorted(households["city"].unique())
    figure, axis = plt.subplots(figsize=(8, 4.5))
    sns.boxplot(data=households, x="city", y="loss", order=order, color="#cce3fd", linecolor=SECONDARY_INK,
                showfliers=False, width=0.5, ax=axis)
    np.random.seed(366)  # seaborn jitters with numpy's global generator; fix it so reruns match
    sns.stripplot(data=households, x="city", y="loss", order=order, color=MINUTE_COLOR, size=6, jitter=0.12, ax=axis)
    counts = households.groupby("city").size()
    axis.set_xticks(range(len(order)), [f"{city}\n(n = {counts[city]})" for city in order])
    axis.set_title("Peak lost when a household's hour is averaged, by city", loc="left")
    axis.set_xlabel("")
    axis.set_ylabel("Median hourly peak loss per household (%)")
    axis.set_ylim(0, None)
    figure.text(0.01, 0.01, "Each dot is one household's median over its complete hours. "
                "Loss = 1 - hourly mean / minute peak. Source: REWD-P (LUMS Energy Institute).",
                color=SECONDARY_INK, fontsize=8)
    figure.tight_layout(rect=(0, 0.04, 1, 1))
    figure.savefig(path, dpi=200)
    plt.close(figure)
    print("Median hourly peak loss per household (%), range within each city:")
    print(households.groupby("city")["loss"].agg(["min", "median", "max"]).round(1).to_string())


def loss_heatmap(peaks, path):
    usable = peaks[peaks["usable"] & peaks["peak_1"].gt(0)]
    loss = (1 - usable["peak_60"] / usable["peak_1"]) * 100
    table = loss.groupby([usable["hour_start"].dt.hour, usable["hour_start"].dt.month]).median().unstack()
    table.columns = [pd.Timestamp(2024, month, 1).strftime("%b") for month in table.columns]
    figure, axis = plt.subplots(figsize=(9, 6.5))
    sns.heatmap(table, cmap=BLUES, vmin=0, ax=axis, linewidths=0.5, linecolor="white",
                cbar_kws={"label": "Median peak loss (%)"})
    axis.set_title("When does hourly averaging hide the most peak?", loc="left")
    axis.set_xlabel("Month (July 2023 to November 2024 pooled)")
    axis.set_ylabel("Hour of day (PKT, hour start)")
    axis.tick_params(axis="y", rotation=0)
    figure.text(0.01, 0.01, "Source: REWD-P (LUMS Energy Institute).", color=SECONDARY_INK, fontsize=8)
    figure.tight_layout(rect=(0, 0.03, 1, 1))
    figure.savefig(path, dpi=200)
    plt.close(figure)
    return table


def splom(frame, columns, title, note, path, log_columns=()):
    """Corner scatterplot matrix; right-skewed variables get log axes so a few days don't flatten the rest."""
    data = frame[list(columns)].rename(columns=columns)
    grid = sns.PairGrid(data, corner=True, height=1.9)
    for index, name in enumerate(columns):
        if name in log_columns:
            for row in grid.axes:
                if row[index] is not None:
                    row[index].set_xscale("log")
            for axis in grid.axes[index]:
                if axis is not None and axis is not grid.axes[index][index]:
                    axis.set_yscale("log")
    grid.map_lower(sns.scatterplot, s=12, alpha=0.45, color=MINUTE_COLOR, edgecolor="none")
    grid.map_diag(sns.histplot, color=MINUTE_COLOR, edgecolor="white")
    grid.figure.suptitle(title, x=0.02, ha="left", fontweight="bold")
    note = f"{note} Source: REWD-P (LUMS Energy Institute)."
    grid.figure.text(0.02, 0.005, "\n".join(textwrap.wrap(note, 140)), color=SECONDARY_INK, fontsize=8)
    grid.figure.tight_layout(rect=(0, 0.035, 1, 0.98))
    grid.figure.savefig(path, dpi=200)
    plt.close(grid.figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    parser.add_argument("--analysis-dir", type=Path, default=DATA_DIR / "processed" / "reduction")
    args = parser.parse_args()

    peaks = pd.read_parquet(args.analysis_dir / "hour_peaks.parquet")
    days = pd.read_parquet(args.analysis_dir / "household_days.parquet")
    sample = pd.read_parquet(args.analysis_dir / "household_day_sample.parquet")
    profiles = pd.read_parquet(args.analysis_dir / "household_profiles.parquet")
    summary = json.loads((args.analysis_dir / "summary.json").read_text(encoding="utf-8"))

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    chart_style()
    chosen = comparison_figure(peaks, days, args.release, FIGURE_DIR / "reduction_comparison.png")
    interactive_retention(peaks, FIGURE_DIR / "peak_retention_interactive.html")
    city_boxplot(peaks, FIGURE_DIR / "peak_loss_by_city.png")
    table = loss_heatmap(peaks, FIGURE_DIR / "peak_loss_heatmap.png")
    per_city = summary["household_day_sample"]["per_city"]
    # Near-zero days would stretch the log axes over several decades; the note states how many are left out.
    shown = sample[sample["daily_mean_kw"].ge(0.01)]
    splom(shown, {"daily_mean_kw": "Daily mean (kW)", "daily_peak_kw": "Daily minute peak (kW)",
                   "peak_to_mean": "Peak / mean", "temperature": "Temperature (°C)", "humidity": "Humidity (%)"},
          "Household-days: load, peak, and weather",
          f"Stratified random sample of {per_city} usable household-days per city (5 cities; Skardu weather excluded), "
          f"seed {summary['household_day_sample']['seed']}. {len(sample) - len(shown)} near-zero days "
          "(daily mean below 0.01 kW) not shown. Load and peak/mean axes are logarithmic.",
          FIGURE_DIR / "splom_household_days.png",
          log_columns={"daily_mean_kw", "daily_peak_kw", "peak_to_mean"})
    splom(profiles, {"mean_load_kw": "Mean load (kW)", "peak_minute_kw": "Minute peak (kW)",
                     "load_factor": "Load factor", "night_share": "Night share", "zero_share": "Zero share",
                     "coverage": "Coverage"},
          "Households: how the 59 monitored homes differ",
          "One point per household. Load factor = mean / minute peak; night share = share of load 22:00-05:59; "
          "zero share = share of valid minutes at 0 kW; coverage = share of hours eligible.",
          FIGURE_DIR / "splom_households.png")

    SLIDE_DIR.mkdir(parents=True, exist_ok=True)
    comparison_figure(peaks, days, args.release, SLIDE_DIR / "reduction_comparison.png", slide=True)

    print(f"Example day: {chosen['household_id']} {chosen['city']} {chosen['date']:%Y-%m-%d}, "
          f"daily max loss {1 - chosen['daily_max_hourly_mean_kw'] / chosen['daily_peak_kw']:.1%}")
    print("Heatmap median loss range (%):", round(table.min().min(), 1), "to", round(table.max().max(), 1))
    print("Hour of day with the highest median loss in each month:", table.idxmax().to_dict())
    print("Mean of cell medians, Dec-Feb 09:00-16:00 (%):", round(table.loc[9:16, ["Dec", "Jan", "Feb"]].values.mean(), 1))
    print("Mean of cell medians, May-Sep 00:00-04:00 (%):",
          round(table.loc[0:4, ["May", "Jun", "Jul", "Aug", "Sep"]].values.mean(), 1))
    print(f"Household-day SPLOM: {len(shown)} days shown; Spearman correlations:")
    print(shown[["daily_mean_kw", "daily_peak_kw", "peak_to_mean", "temperature", "humidity"]]
          .corr(method="spearman").round(2).to_string())
    print("Household profile ranges:")
    print(profiles[["load_factor", "night_share", "zero_share", "coverage"]].agg(["min", "max"]).round(3).to_string())
    print(f"Wrote figures to {FIGURE_DIR}")


if __name__ == "__main__":
    main()
