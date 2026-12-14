"""Compare daily electricity demand across the 59 households, matched by calendar month.

Reads the household-day table from scripts.analyze_reduction. Run after preprocessing, the reduction
analysis, and scripts.classify_zero_runs:
    uv run --locked python -m scripts.plot_household_comparison
"""

import argparse
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from scripts.analysis_common import (CITY_COLORS, CITY_ORDER, FIGURE_ROOT, GRID, INK, MIN_DAY_HOURS, PRIMARY,
                                     RELEASE_DIR, SECONDARY_INK, ZERO_RUNS_DIR, chart_style, load_hours,
                                     load_metadata, low_coverage_households, supply_cut_share, usable_day_hours)
from scripts.setup_rewdp import DATA_DIR

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)
from matplotlib.lines import Line2D  # noqa: E402

FIGURE_DIR = FIGURE_ROOT / "household_comparison"
DAYS_PATH = DATA_DIR / "processed" / "reduction" / "household_days.parquet"
# A household enters a single-month comparison with at least this many usable days in that month.
MIN_MONTH_DAYS = 7
# Homes at or above this share of minutes in likely supply cuts are marked in the view.
CUT_NOTE_SHARE = 0.01
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def monthly_summary(days):
    """Median and quartiles of daily mean load per household and calendar month, with the days behind them."""
    days = days.assign(month=days["date"].dt.month)
    load = days.groupby(["household_id", "month"])["daily_mean_kw"]
    return pd.DataFrame({"median_kw": load.median(), "q1_kw": load.quantile(0.25), "q3_kw": load.quantile(0.75),
                         "days": load.size()}).reset_index()


def month_rows(monthly, month):
    """One calendar month: households with at least MIN_MONTH_DAYS usable days; the bar is the day IQR."""
    rows = monthly[monthly["month"].eq(month) & monthly["days"].ge(MIN_MONTH_DAYS)]
    return rows.rename(columns={"q1_kw": "low_kw", "q3_kw": "high_kw"})[
        ["household_id", "median_kw", "low_kw", "high_kw", "days"]].assign(months=1)


def all_month_rows(monthly):
    """Every household: median of its monthly medians; the bar runs from its lowest to highest monthly median."""
    group = monthly.groupby("household_id")
    return pd.DataFrame({"median_kw": group["median_kw"].median(), "low_kw": group["median_kw"].min(),
                         "high_kw": group["median_kw"].max(), "days": group["days"].sum(),
                         "months": group.size()}).reset_index()


def household_table(hours, days, metadata, zero_runs_dir):
    """Per-household flags and support: coverage, supply-cut share, solar, low coverage, air conditioners."""
    per_day = usable_day_hours(hours).ge(MIN_DAY_HOURS)
    table = metadata[["household_id", "city", "solar", "air_conditioners"]].set_index("household_id")
    table["usable_days"] = days.groupby("household_id").size()
    table["coverage"] = per_day.groupby(level="household_id").mean()
    table["supply_cut_share"] = supply_cut_share(hours, zero_runs_dir)
    table["low_coverage"] = table.index.isin(low_coverage_households(hours))
    table["label"] = [household_id + (" (low coverage)" if low else "") + (" †" if cut >= CUT_NOTE_SHARE else "")
                      for household_id, low, cut in zip(table.index, table["low_coverage"], table["supply_cut_share"])]
    return table


def ordered(rows, table):
    """Rows joined to the household table, grouped by city and sorted by median within each city."""
    rows = rows.join(table, on="household_id")
    rows["city_order"] = rows["city"].map(CITY_ORDER.index)
    return rows.sort_values(["city_order", "median_kw"], ascending=[True, False]).reset_index(drop=True)


def attribute_correlations(summary, metadata):
    """Spearman rank correlation of each numeric household attribute with the household's summary load."""
    numeric = metadata.set_index("household_id").select_dtypes("number")
    load = summary.set_index("household_id")["median_kw"].reindex(numeric.index)
    ranks = numeric.rank().corrwith(load.rank()).dropna()
    return ranks.reindex(ranks.abs().sort_values(ascending=False).index)


def hover_text(rows, bar_name):
    return [f"<b>{row.household_id}</b> ({row.city})<br>Median daily mean load: {row.median_kw:.2f} kW<br>"
            f"{bar_name}: {row.low_kw:.2f} to {row.high_kw:.2f} kW<br>{row.days} usable days"
            + (f" over {row.months} months" if row.months > 1 else "") +
            f"<br>Coverage: {row.coverage:.0%} of monitored days usable<br>"
            f"Likely supply cuts: {row.supply_cut_share:.1%} of recorded minutes<br>"
            f"Air conditioners: {'not recorded' if pd.isna(row.air_conditioners) else int(row.air_conditioners)}"
            f"{'<br>Solar panels or net meter: load is total consumption' if row.solar else ''}"
            for row in rows.itertuples()]


def view_data(rows, bar_name):
    """Data for the chart's fixed traces in one dropdown view: per city a range line and a median dot, then the
    coverage strip. Rows sit at numeric positions (first row on top) labelled by tick text, so each view
    shows exactly its own homes."""
    rows = rows.assign(position=np.arange(len(rows))[::-1])
    traces = []
    for city in CITY_ORDER:
        part = rows[rows["city"].eq(city)]
        bars_x, bars_y = [], []
        for row in part.itertuples():
            bars_x += [row.low_kw, row.high_kw, None]
            bars_y += [row.position, row.position, None]
        traces.append({"x": bars_x, "y": bars_y, "hovertext": [], "marker.symbol": [], "text": []})
        traces.append({"x": part["median_kw"].tolist(), "y": part["position"].tolist(),
                       "hovertext": hover_text(part, bar_name), "text": [],
                       "marker.symbol": [("diamond" if solar else "circle") + ("-open" if low else "")
                                         for solar, low in zip(part["solar"], part["low_coverage"])]})
    traces.append({"x": rows["usable_days"].tolist(), "y": rows["position"].tolist(),
                   "hovertext": [f"{row.household_id}: {row.usable_days} usable days ({row.coverage:.0%} of monitored days)"
                                 for row in rows.itertuples()],
                   "marker.symbol": [], "text": [f"{share:.0%}" for share in rows["coverage"]]})
    return traces


def interactive_figure(views, path):
    """Ranked dot-and-range chart with a coverage strip; a dropdown switches between matched months."""
    figure = make_subplots(rows=1, cols=2, shared_yaxes=True, column_widths=[0.76, 0.24], horizontal_spacing=0.02)
    first = view_data(views[0][1], views[0][2])
    for city, line, dots in zip(CITY_ORDER, first[0:-1:2], first[1:-1:2]):
        figure.add_trace(go.Scatter(x=line["x"], y=line["y"], mode="lines", opacity=0.45, hoverinfo="skip",
                                    line={"color": CITY_COLORS[city], "width": 4}, showlegend=False,
                                    legendgroup=city), row=1, col=1)
        figure.add_trace(go.Scatter(x=dots["x"], y=dots["y"], mode="markers", name=city, legendgroup=city,
                                    hovertext=dots["hovertext"], hoverinfo="text",
                                    marker={"color": CITY_COLORS[city], "size": 9, "symbol": dots["marker.symbol"],
                                            "line": {"color": CITY_COLORS[city], "width": 2}}), row=1, col=1)
    figure.add_trace(go.Bar(x=first[-1]["x"], y=first[-1]["y"], text=first[-1]["text"], orientation="h",
                            marker={"color": "#bdbdbd"}, textposition="outside", cliponaxis=False, showlegend=False,
                            hovertext=first[-1]["hovertext"], hoverinfo="text"),
                     row=1, col=2)

    def title(subtitle):
        return (f"How much does daily demand differ between homes?<br><sup>{subtitle}<br>"
                "Source: REWD-P (LUMS Energy Institute).</sup>")

    def height(rows):
        return max(450, 22 * len(rows) + 275)

    buttons = []
    for name, rows, bar_name, subtitle in views:
        data = view_data(rows, bar_name)
        buttons.append({"label": name, "method": "update", "args": [
            {key: [trace[key] for trace in data] for key in ("x", "y", "hovertext", "marker.symbol", "text")},
            {"title.text": title(subtitle), "yaxis.tickvals": list(range(len(rows)))[::-1],
             "yaxis.ticktext": rows["label"].tolist(), "yaxis.range": [-0.6, len(rows) - 0.4], "height": height(rows)}]})
    max_days = max(rows["usable_days"].max() for _, rows, _, _ in views)
    figure.update_layout(
        template="plotly_white", height=height(views[0][1]), hovermode="closest",
        title={"text": title(views[0][3]), "x": 0.01, "y": 1, "yanchor": "top", "pad": {"t": 22}},
        updatemenus=[{"buttons": buttons, "direction": "down", "x": 0.0, "xanchor": "left", "y": 1.0,
                      "yanchor": "bottom", "pad": {"b": 62}, "showactive": True}],
        annotations=[{"text": "Month:", "xref": "paper", "yref": "paper", "x": 0.0, "y": 1.0, "xanchor": "right",
                      "yanchor": "bottom", "yshift": 68, "xshift": -6, "showarrow": False}],
        legend={"title": "City (diamond: solar; hollow: low coverage; †: supply cuts ≥ 1%)",
                "orientation": "h", "y": -0.02, "yanchor": "top"},
        margin={"l": 150, "r": 30, "t": 185, "b": 90},
        yaxis={"tickvals": list(range(len(views[0][1])))[::-1], "ticktext": views[0][1]["label"].tolist(),
               "tickfont": {"size": 10}, "showgrid": False, "zeroline": False,
               "range": [-0.6, len(views[0][1]) - 0.4]},
        xaxis={"title": "Daily mean load (kW)", "side": "top", "rangemode": "tozero"},
        xaxis2={"title": "Usable days", "side": "top", "range": [0, max_days * 1.35]},
    )
    figure.update_xaxes(gridcolor=GRID)
    figure.write_html(path, include_plotlyjs="cdn", div_id="household-comparison")


def static_figure(rows, correlations, path):
    """Panel A: all-months ranking with coverage. Panel B: mean load against air conditioners."""
    figure = plt.figure(figsize=(12, 12.5))
    grid = figure.add_gridspec(2, 2, height_ratios=[3.4, 1], width_ratios=[4, 1], hspace=0.18, wspace=0.03)
    ranking, coverage, scatter = figure.add_subplot(grid[0, 0]), figure.add_subplot(grid[0, 1]), figure.add_subplot(grid[1, :])
    positions = np.arange(len(rows))[::-1]
    for position, row in zip(positions, rows.itertuples()):
        color = CITY_COLORS[row.city]
        ranking.plot([row.low_kw, row.high_kw], [position, position], color=color, linewidth=3, alpha=0.45,
                     solid_capstyle="butt")
        ranking.plot(row.median_kw, position, "D" if row.solar else "o", markersize=6, color=color,
                     markerfacecolor="white" if row.low_coverage else color, markeredgewidth=1.5)
    ranking.set_yticks(positions, rows["label"], fontsize=7)
    ranking.set_ylim(-1, len(rows))
    ranking.set_xlabel("Daily mean load (kW): dot = median of monthly medians; bar = lowest to highest monthly median")
    ranking.set_title("A. Households grouped by city, ranked by median daily mean load", loc="left")
    ranking.legend(handles=[Line2D([], [], color=CITY_COLORS[city], marker="o", linewidth=3, label=city)
                            for city in CITY_ORDER] + [
        Line2D([], [], color=SECONDARY_INK, marker="D", linestyle="none", label="Solar panels or net meter"),
        Line2D([], [], color=SECONDARY_INK, marker="o", markerfacecolor="white", linestyle="none", label="Low coverage")],
        loc="lower right", frameon=True, fontsize=8)
    coverage.barh(positions, rows["usable_days"], color="#bdbdbd")
    for position, row in zip(positions, rows.itertuples()):
        coverage.text(row.usable_days + 5, position, f"{row.coverage:.0%}", va="center", fontsize=6, color=SECONDARY_INK)
    coverage.set_ylim(-1, len(rows))
    coverage.set_yticks([])
    coverage.set_xlim(0, rows["usable_days"].max() * 1.3)
    coverage.set_xlabel("Usable days\n(% of monitored days)")

    known = rows.dropna(subset=["air_conditioners"])
    jitter = np.random.default_rng(366).uniform(-0.15, 0.15, len(known))
    scatter.scatter(known["air_conditioners"] + jitter, known["median_kw"], s=30, color=PRIMARY,
                    edgecolor=[INK if solar else PRIMARY for solar in known["solar"]], linewidth=1.2)
    scatter.set_xlabel("Air conditioners in the home (points jittered sideways; black outline: solar)")
    scatter.set_ylabel("Median daily mean load (kW)")
    scatter.set_title(f"B. Homes with more air conditioners tend to use more electricity "
                      f"(Spearman rank correlation {correlations['air_conditioners']:.2f}, {len(known)} homes)", loc="left")
    figure.text(0.01, 0.01, f"Household-days with at least {MIN_DAY_HOURS} usable hours. Each home's monthly median is taken "
                f"first so homes monitored in different seasons are compared month by month; † marks homes with 1% or more "
                f"of recorded minutes in likely supply cuts.\nAssociation only: other attributes rise with load "
                f"too (covered area {correlations['covered_area']:.2f}, ceiling fans {correlations['ceiling_fans']:.2f}), "
                f"so no single cause is shown. Source: REWD-P (LUMS Energy Institute).", color=SECONDARY_INK, fontsize=8)
    figure.subplots_adjust(left=0.13, right=0.98, top=0.96, bottom=0.08)
    figure.savefig(path, dpi=200)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    parser.add_argument("--days", type=Path, default=DAYS_PATH)
    parser.add_argument("--zero-runs-dir", type=Path, default=ZERO_RUNS_DIR)
    args = parser.parse_args()
    if not args.days.exists():
        sys.exit(f"{args.days} is missing: run `uv run --locked python -m scripts.analyze_reduction` first.")

    days = pd.read_parquet(args.days, columns=["household_id", "date", "daily_mean_kw"])
    hours = load_hours(args.release, columns=["household_id", "hour_start", "eligible", "observed_minutes",
                                              "zero_run_minutes"])
    metadata = load_metadata(args.release)
    table = household_table(hours, days, metadata, args.zero_runs_dir)
    monthly = monthly_summary(days)
    overall = ordered(all_month_rows(monthly), table)

    views = [("All months", overall, "Lowest to highest monthly median",
              f"All {len(overall)} homes: median of each home's monthly medians; bar from its lowest to highest month")]
    for month in range(1, 13):
        rows = ordered(month_rows(monthly, month), table)
        views.append((MONTHS[month - 1], rows, "Middle 50% of days",
                      f"{MONTHS[month - 1]}: {len(rows)} homes with at least {MIN_MONTH_DAYS} usable days; "
                      f"bar is the middle 50% of days"))

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    interactive_figure(views, FIGURE_DIR / "household_comparison_interactive.html")
    chart_style()
    correlations = attribute_correlations(overall, metadata)
    static_figure(overall, correlations, FIGURE_DIR / "household_comparison.png")

    print(f"Household-days: {len(days):,} across {days['household_id'].nunique()} households")
    print(f"Low coverage: {table.index[table['low_coverage']].tolist()}; solar: {table.index[table['solar']].tolist()}")
    print(f"Supply-cut share of 1% or more: {table['supply_cut_share'][table['supply_cut_share'].ge(CUT_NOTE_SHARE)].round(3).to_dict()}")
    print("Households per single-month comparison:",
          {MONTHS[month - 1][:3]: len(rows) for month, (_, rows, _, _) in enumerate(views[1:], start=1)})
    spread = overall["median_kw"]
    lowest, highest = overall.loc[spread.idxmin(), "household_id"], overall.loc[spread.idxmax(), "household_id"]
    print(f"Median of monthly medians across homes: min {spread.min():.2f} kW ({lowest}), median {spread.median():.2f} kW, "
          f"max {spread.max():.2f} kW ({highest}) ({spread.max() / spread.min():.0f}x)")
    print("City median of household values (kW):")
    print(overall.groupby("city")["median_kw"].median().reindex(CITY_ORDER).round(2).to_string())
    print("Rank correlation with household median of monthly median daily mean load (strongest five):")
    print(correlations.head(5).round(2).to_string())
    print(f"Wrote figures to {FIGURE_DIR}")


if __name__ == "__main__":
    main()
