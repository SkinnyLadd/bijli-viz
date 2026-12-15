"""Export the website's story and quality data from REWD-P v4 and the pinned source archives.

Run after preprocessing, reduction and zero-run classification:
uv run --locked python -m scripts.export_site_data
"""

import argparse
import json
import math
from pathlib import Path

import pandas as pd

from scripts import plot_copied_days as copied, plot_coverage as coverage, plot_daily_timing as timing
from scripts import plot_household_comparison as comparison, plot_reduction as reduction
from scripts import plot_weather_association as weather
from scripts.analysis_common import RELEASE_DIR, ZERO_RUNS_DIR, load_hours, load_metadata
from scripts.setup_rewdp import DATA_DIR


def number(value, digits=3):
    if pd.isna(value):
        return None
    if not math.isfinite(value):
        raise ValueError(f"Non-finite number in site data: {value}")
    return round(float(value), digits)


def profile(series):
    return [number(value) for value in series.reindex(range(24))]


def timing_data(hours):
    usable = timing.usable_day_hours(hours)
    winter, summer, homes = timing.season_profiles(usable)
    before, first, paired, higher, change = timing.ramadan_profiles(usable)
    return {
        "season": {"homes": homes, "winter": profile(winter), "summer": profile(summer)},
        "ramadan": {"homes": paired, "higher": higher, "change_points": number(change, 1),
                    "before": profile(before), "first": profile(first)},
    }


def averaging_data(peaks, days, release):
    chosen, minutes, _ = reduction.example_day(days, release)
    clock = pd.date_range(chosen["date"], periods=1440, freq="min")
    load = minutes.set_index("timestamp")["load_kw"].reindex(clock)
    shares = reduction.retained_shares(peaks)
    return {
        "home": chosen["household_id"], "city": chosen["city"], "date": chosen["date"].date().isoformat(),
        "minutes": [number(value) for value in load], "hours": len(shares),
        "kept": {str(window): number(shares[window].median()) for window in reduction.WINDOWS},
    }


def heatmap_data(peaks):
    # Same grouping as plot_reduction.loss_heatmap, keeping loss as a share.
    usable = peaks[peaks["usable"] & peaks["peak_1"].gt(0)]
    loss = 1 - usable["peak_60"] / usable["peak_1"]
    table = loss.groupby([usable["hour_start"].dt.hour, usable["hour_start"].dt.month]).median().unstack()
    table = table.reindex(index=range(24), columns=range(1, 13))
    return {"loss": [[number(value) for value in row] for row in table.to_numpy()]}


def weather_data(days, observations):
    loads = days[["household_id", "city", "date", "daily_mean_kw"]]
    joined = weather.add_relative_load(weather.weather_days(loads, observations))
    cities = {city: {} for city in weather.CITIES}
    for variable in weather.VARIABLES:
        bins = weather.binned(joined, variable, "relative_load")
        for city in cities:
            rows = bins[bins["city"].eq(city) & ~bins["thin"]].sort_values("bin")
            cities[city][variable] = [
                [row.bin + weather.BIN_WIDTH / 2, number(row.median, 6), number(row.q1, 6), number(row.q3, 6),
                 row.days, row.homes] for row in rows.itertuples()
            ]
    return {"homes": joined["household_id"].nunique(), "days": len(joined), "cities": cities}


def home_data(hours, days, metadata, zero_runs_dir):
    table = comparison.household_table(hours, days, metadata, zero_runs_dir)
    rows = comparison.ordered(comparison.all_month_rows(comparison.monthly_summary(days)), table)
    return [{
        "id": row.household_id, "city": row.city, "kw": number(row.median_kw),
        "low": number(row.low_kw), "high": number(row.high_kw), "days": row.days, "coverage": number(row.coverage),
        "ac": None if pd.isna(row.air_conditioners) else int(row.air_conditioners), "solar": bool(row.solar),
        "low_coverage": bool(row.low_coverage), "supply_cut_share": number(row.supply_cut_share),
    } for row in rows.itertuples()]


def coverage_data(hours):
    grid, _, households = coverage.state_grid(coverage.day_states(hours))
    counts = {name: int((grid.to_numpy() == code).sum()) for name, code in coverage.CODES.items()}
    homes = [{"id": row.household_id, "city": row.city, "days": "".join(map(str, grid.loc[row.household_id]))}
             for row in households.itertuples()]
    return {"start": grid.columns[0].date().isoformat(), "states": list(coverage.CODES), "counts": counts,
            "homes": homes}


def copied_data(metadata):
    home = copied.HOUSEHOLD
    city = metadata.set_index("household_id").at[home, "city"]
    result = {"home": home, "city": city, "first_day": copied.COPIES["May"].day - copied.MARGIN_DAYS}
    for month, minutes in copied.windows(copied.source_minutes(home)).items():
        hourly = minutes.groupby(minutes.index // 60).mean()
        result[month.lower()] = [number(value) for value in hourly]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    parser.add_argument("--days", type=Path, default=comparison.DAYS_PATH,
                        help="Household days table alongside hour_peaks.parquet")
    parser.add_argument("--zero-runs-dir", type=Path, default=ZERO_RUNS_DIR)
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR.parent / "site" / "data")
    args = parser.parse_args()

    peaks_path = args.days.with_name("hour_peaks.parquet")
    tables = ["household_hour", "household_minute", "households", "household_metadata", "weather_hour"]
    inputs = [args.release / f"{name}.parquet" for name in tables]
    for path in [*inputs, args.days, peaks_path, args.zero_runs_dir / "supply_cut_hours.parquet"]:
        if not path.is_file():
            parser.error(f"Missing input table: {path}")

    hours = load_hours(args.release, columns=["household_id", "hour_start", "eligible", "valid_minutes",
                                              "observed_minutes", "zero_run_minutes", "mean_load_kw"])
    metadata = load_metadata(args.release)
    days = pd.read_parquet(args.days)
    peaks = pd.read_parquet(peaks_path)
    observations = pd.read_parquet(args.release / "weather_hour.parquet")
    story = {
        "timing": timing_data(hours), "averaging": averaging_data(peaks, days, args.release),
        "heatmap": heatmap_data(peaks), "weather": weather_data(days, observations),
        "homes": home_data(hours, days, metadata, args.zero_runs_dir),
    }
    quality = {"coverage": coverage_data(hours), "copied": copied_data(metadata)}
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, payload in [("story", story), ("quality", quality)]:
        content = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        (args.output_dir / f"{name}.json").write_text(content + "\n", encoding="utf-8", newline="\n")

    season, ramadan = story["timing"]["season"], story["timing"]["ramadan"]
    averaging = story["averaging"]
    print(f"Seasons: {season['homes']} homes. Ramadan: {ramadan['higher']} of {ramadan['homes']} higher at 04:00 "
          f"({ramadan['change_points']:+.1f} points).")
    print(f"Averaging: {averaging['hours']:,} hours, retained shares {averaging['kept']}. "
          f"Example: {averaging['home']} on {averaging['date']}.")
    print(f"Weather: {story['weather']['days']:,} days in {story['weather']['homes']} homes.")
    print(f"Coverage: {len(story['homes'])} homes, {quality['coverage']['counts']}.")


if __name__ == "__main__":
    main()
