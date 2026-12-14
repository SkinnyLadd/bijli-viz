"""Show how daily household load moves with daily temperature and dew point, city by city.

Joins usable household-days (from scripts.analyze_reduction) to daily mean weather on city and date.
Run after preprocessing and the reduction analysis:
    uv run --locked python -m scripts.plot_weather_association
"""

import argparse
import sys
import textwrap
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from scripts.analysis_common import (CITY_COLORS, CITY_ORDER, FIGURE_ROOT, GRID, MIN_DAY_HOURS, RELEASE_DIR,
                                     SECONDARY_INK, SLIDE_DIR, SLIDE_SIZE, SOURCE, WEATHER_EXCLUDED_CITIES, chart_style,
                                     slide_style)
from scripts.setup_rewdp import DATA_DIR

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)

FIGURE_DIR = FIGURE_ROOT / "weather_association"
DAYS_PATH = DATA_DIR / "processed" / "reduction" / "household_days.parquet"
CITIES = [city for city in CITY_ORDER if city not in WEATHER_EXCLUDED_CITIES]
BIN_WIDTH = 2  # °C
# A bin with fewer days is kept in the table but drawn as a gap, so thin data does not look solid.
MIN_BIN_DAYS = 30
VARIABLES = {"temperature": "Daily mean temperature (°C)", "dew": "Daily mean dew point (°C)"}
LOADS = {"relative_load": "Load relative to the home's median day (1 = typical)", "daily_mean_kw": "Daily mean load (kW)"}


def weather_days(days, weather):
    """Household-days joined to the city's daily mean weather; cities with unreliable weather are dropped."""
    daily = weather.assign(date=weather["hour_start"].dt.normalize()).groupby(["city", "date"])[
        list(VARIABLES)].mean().reset_index()
    joined = days.merge(daily, on=["city", "date"], how="inner")
    return joined[~joined["city"].isin(WEATHER_EXCLUDED_CITIES)].reset_index(drop=True)


def add_relative_load(days):
    """Each day's load divided by that home's median day, so homes of different size share one scale."""
    median = days.groupby("household_id")["daily_mean_kw"].transform("median")
    return days.assign(relative_load=days["daily_mean_kw"] / median)


def binned(days, variable, load_column):
    """Median and quartiles of load per city and BIN_WIDTH-wide bin of the weather variable."""
    frame = days.assign(bin=np.floor(days[variable] / BIN_WIDTH) * BIN_WIDTH)
    load = frame.groupby(["city", "bin"])[load_column]
    table = pd.DataFrame({"median": load.median(), "q1": load.quantile(0.25), "q3": load.quantile(0.75),
                          "days": load.size(), "homes": frame.groupby(["city", "bin"])["household_id"].nunique()})
    return table.reset_index().assign(thin=lambda table: table["days"].lt(MIN_BIN_DAYS))


def view_data(days, variable, load_column):
    """Data for the fixed traces of one view: per city a lower band edge, an upper band edge, and the median."""
    table = binned(days, variable, load_column)
    unit = "" if load_column == "relative_load" else " kW"
    traces = []
    for city in CITIES:
        rows = table[table["city"].eq(city)].sort_values("bin")
        x = (rows["bin"] + BIN_WIDTH / 2).tolist()
        shown = lambda column: [None if thin else round(value, 3) for value, thin in zip(rows[column], rows["thin"])]
        hover = [f"<b>{city}</b>, {low:g} to {low + BIN_WIDTH:g} °C<br>Median {median:.2f}{unit}<br>"
                 f"Middle 50% of days: {q1:.2f} to {q3:.2f}{unit}<br>{days_} days from {homes} homes"
                 + (f"<br>Under {MIN_BIN_DAYS} days: not drawn" if thin else "")
                 for low, median, q1, q3, days_, homes, thin in rows[
                     ["bin", "median", "q1", "q3", "days", "homes", "thin"]].itertuples(index=False)]
        traces += [{"x": x, "y": shown("q1"), "hovertext": []}, {"x": x, "y": shown("q3"), "hovertext": []},
                   {"x": x, "y": shown("median"), "hovertext": hover}]
    return traces


def rgba(color, alpha):
    return f"rgba({int(color[1:3], 16)},{int(color[3:5], 16)},{int(color[5:7], 16)},{alpha})"


def interactive_figure(days, path):
    figure = make_subplots(rows=1, cols=len(CITIES), shared_yaxes=True, shared_xaxes="all", subplot_titles=CITIES,
                           horizontal_spacing=0.02)
    views = [(variable, load) for load in LOADS for variable in VARIABLES]
    first = view_data(days, *views[0])
    for index, city in enumerate(CITIES):
        low, high, median = first[3 * index: 3 * index + 3]
        color = CITY_COLORS[city]
        figure.add_trace(go.Scatter(x=low["x"], y=low["y"], mode="lines", line={"width": 0}, hoverinfo="skip",
                                    showlegend=False), row=1, col=index + 1)
        figure.add_trace(go.Scatter(x=high["x"], y=high["y"], mode="lines", line={"width": 0}, fill="tonexty",
                                    fillcolor=rgba(color, 0.18), hoverinfo="skip", showlegend=False),
                         row=1, col=index + 1)
        figure.add_trace(go.Scatter(x=median["x"], y=median["y"], mode="lines+markers", name=city,
                                    line={"color": color, "width": 2.5}, marker={"size": 6},
                                    hovertext=median["hovertext"], hoverinfo="text", showlegend=False),
                         row=1, col=index + 1)

    def layout_for(variable, load):
        reference = [{"type": "line", "xref": f"x{index + 1 if index else ''} domain", "x0": 0, "x1": 1,
                      "yref": "y", "y0": 1, "y1": 1, "line": {"color": SECONDARY_INK, "dash": "dash", "width": 1}}
                     for index in range(len(CITIES))] if load == "relative_load" else []
        axes = {f"xaxis{index + 1 if index else ''}.title.text": VARIABLES[variable] if index == 2 else ""
                for index in range(len(CITIES))}
        return {"yaxis.title.text": LOADS[load], "shapes": reference, **axes}

    buttons = []
    for variable, load in views:
        data = view_data(days, variable, load)
        name = f"{'Temperature' if variable == 'temperature' else 'Dew point'}: " \
               f"{'relative load' if load == 'relative_load' else 'load in kW'}"
        buttons.append({"label": name, "method": "update", "args": [
            {key: [trace[key] for trace in data] for key in ("x", "y", "hovertext")}, layout_for(variable, load)]})
    figure.update_layout(
        template="plotly_white", height=600, hovermode="closest", margin={"l": 80, "r": 20, "t": 160, "b": 150},
        title={"text": "How does daily electricity use move with the weather?<br><sup>"
                       f"{len(days):,} household-days from {days['household_id'].nunique()} homes; Skardu excluded "
                       f"(its weather file does not match Skardu).<br>Line: median of days in each {BIN_WIDTH} °C bin; "
                       "band: middle 50% of days.</sup>", "x": 0.01, "y": 0.97, "yanchor": "top"},
        updatemenus=[{"buttons": buttons, "direction": "down", "x": 0.0, "xanchor": "left", "y": 1.0,
                      "yanchor": "bottom", "pad": {"b": 40}, "showactive": True}],
        annotations=list(figure.layout.annotations) + [{
            "text": f"Association, not cause: season, holidays and day length move with the weather.<br>Bins with under "
                    f"{MIN_BIN_DAYS} days are left as gaps. Dashed line: the home's median day.<br>"
                    "Source: REWD-P (LUMS Energy Institute).", "xref": "paper", "yref": "paper", "x": 0, "y": -0.2, "yanchor": "top", "align": "left",
            "xanchor": "left", "showarrow": False, "font": {"size": 11, "color": SECONDARY_INK}}],
    )
    figure.update_layout(layout_for(*views[0]))
    figure.update_xaxes(gridcolor=GRID)
    figure.update_yaxes(gridcolor=GRID, rangemode="tozero")
    figure.write_html(path, include_plotlyjs="cdn", div_id="weather-association")


def static_figure(days, path):
    """Temperature (top) and dew point (bottom) against relative load, one panel per city."""
    figure, axes = plt.subplots(2, len(CITIES), figsize=(15, 7.5), sharex="row", sharey=True)
    for row, variable in enumerate(VARIABLES):
        table = binned(days, variable, "relative_load")
        for column, city in enumerate(CITIES):
            axis = axes[row, column]
            rows = table[table["city"].eq(city) & ~table["thin"]].set_index("bin").reindex(
                table.loc[table["city"].eq(city), "bin"].sort_values())
            x = rows.index + BIN_WIDTH / 2
            axis.fill_between(x, rows["q1"], rows["q3"], color=CITY_COLORS[city], alpha=0.18, linewidth=0)
            axis.plot(x, rows["median"], color=CITY_COLORS[city], marker="o", markersize=3.5, linewidth=2)
            axis.axhline(1, color=SECONDARY_INK, linestyle="--", linewidth=0.8)
            axis.set_xlabel(VARIABLES[variable] if column == 2 else "")
            if row == 0:
                axis.set_title(city, loc="left")
        axes[row, 0].set_ylabel("Load relative to\nthe home's median day")
    axes[0, 0].set_ylim(bottom=0)  # shared across panels; zero-based like the interactive view
    figure.suptitle("How does each home's daily use, relative to its typical day, move with temperature and dew point?",
                    x=0.01, ha="left", fontweight="bold", fontsize=13)
    figure.text(0.01, 0.01, f"{len(days):,} household-days (at least {MIN_DAY_HOURS} usable hours) from "
                f"{days['household_id'].nunique()} homes, joined to the city's daily mean weather; Skardu excluded. "
                f"Line: median day in each {BIN_WIDTH} °C bin; band: middle 50% of days; bins with under {MIN_BIN_DAYS} "
                "days omitted.\nAssociation, not cause: season, holidays and day length move with the weather. "
                "Source: REWD-P (LUMS Energy Institute).", color=SECONDARY_INK, fontsize=8)
    figure.tight_layout(rect=(0, 0.05, 1, 0.95))
    figure.savefig(path, dpi=200)
    plt.close(figure)


def slide_figure(days, path):
    """Temperature only, at slide size, with each city's hottest drawn bin labelled."""
    slide_style()
    figure, axes = plt.subplots(1, len(CITIES), figsize=SLIDE_SIZE, sharex=True, sharey=True)
    table = binned(days, "temperature", "relative_load")
    for axis, city in zip(axes, CITIES):
        rows = table[table["city"].eq(city) & ~table["thin"]].set_index("bin").reindex(
            table.loc[table["city"].eq(city), "bin"].sort_values())
        x = rows.index + BIN_WIDTH / 2
        axis.fill_between(x, rows["q1"], rows["q3"], color=CITY_COLORS[city], alpha=0.18, linewidth=0)
        axis.plot(x, rows["median"], color=CITY_COLORS[city], marker="o", markersize=5, linewidth=2.4)
        axis.axhline(1, color=SECONDARY_INK, linestyle="--", linewidth=1)
        hottest = rows["median"].dropna()
        # Label above the hottest point, or below it where the line comes down into it from above.
        below = hottest.iloc[-2] > hottest.iloc[-1]
        axis.annotate(f"{hottest.iloc[-1]:.2f}×", (hottest.index[-1] + BIN_WIDTH / 2, hottest.iloc[-1]),
                      textcoords="offset points", xytext=(0, -14 if below else 10), va="top" if below else "bottom",
                      ha="center" if below else "right", fontsize=15, fontweight="bold")
        axis.set_title(city, loc="left")
        axis.set_xlabel("")
    axes[0].set_ylim(bottom=0)
    axes[0].set_xticks([10, 20, 30, 40])
    axes[0].set_ylabel("Load ÷ the home's normal day")
    figure.supxlabel("Daily mean temperature (°C)", fontsize=15, color=SECONDARY_INK, y=0.1)
    figure.text(0.01, 0.01, textwrap.fill(
        f"Line: median day in each {BIN_WIDTH} °C bin; band: middle 50% of days. "
        f"{len(days):,} days, {days['household_id'].nunique()} homes; Skardu excluded. {SOURCE}", 150),
        color=SECONDARY_INK, fontsize=11)
    figure.tight_layout(rect=(0, 0.07, 1, 1))
    figure.savefig(path, dpi=200)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    parser.add_argument("--days", type=Path, default=DAYS_PATH)
    args = parser.parse_args()
    if not args.days.exists():
        sys.exit(f"{args.days} is missing: run `uv run --locked python -m scripts.analyze_reduction` first.")

    days = pd.read_parquet(args.days, columns=["household_id", "city", "date", "daily_mean_kw"])
    weather = pd.read_parquet(args.release / "weather_hour.parquet", columns=["city", "hour_start", *VARIABLES])
    days = add_relative_load(weather_days(days, weather))

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    interactive_figure(days, FIGURE_DIR / "weather_association_interactive.html")
    chart_style()
    static_figure(days, FIGURE_DIR / "weather_association.png")
    SLIDE_DIR.mkdir(parents=True, exist_ok=True)
    slide_figure(days, SLIDE_DIR / "weather_association.png")

    print(f"Household-days: {len(days):,} from {days['household_id'].nunique()} homes in {days['city'].nunique()} cities")
    for variable in VARIABLES:
        table = binned(days, variable, "relative_load")
        print(f"\n{variable}: {len(table)} city-bins, {int(table['thin'].sum())} under {MIN_BIN_DAYS} days")
        rho = days.groupby("city")[[variable, "relative_load"]].corr(method="spearman").xs(
            "relative_load", level=1)[variable]
        print("Spearman rank correlation with relative load, by city:")
        print(rho.reindex(CITIES).round(2).to_string())
        if variable == "temperature":
            kept = table[~table["thin"]]
            lowest = kept.loc[kept.groupby("city")["median"].idxmin(), ["city", "bin", "median"]]
            print("Bin with the lowest median relative load, by city (descriptive):")
            print(lowest.assign(bin=lowest["bin"].map(lambda low: f"{low:g} to {low + BIN_WIDTH:g} °C"))
                  .set_index("city").round(2).to_string())
            top = kept.loc[kept.groupby("city")["bin"].idxmax(), ["city", "bin", "median"]]
            print("Hottest drawn bin and its median relative load, by city:")
            print(top.set_index("city").round(2).to_string())
    print(f"\nWrote figures to {FIGURE_DIR}")


if __name__ == "__main__":
    main()
