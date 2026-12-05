"""Measure what aggregating minute load to coarser intervals keeps and loses.

Run after preprocessing: uv run --locked python -m scripts.analyze_reduction
"""

import argparse
import json
import platform
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from scripts.analysis_common import MIN_DAY_HOURS, ZERO_RUN_CUTOFF_MINUTES
from scripts.setup_rewdp import DATA_DIR

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)

WINDOWS = (1, 5, 15, 30, 60)
NIGHT_HOURS = {22, 23, 0, 1, 2, 3, 4, 5}
SAMPLE_DAYS_PER_CITY = 300
SAMPLE_SEED = 366
BENCHMARK_HOUSEHOLD = "H001"
BENCHMARK_REPEATS = 5


def block_peaks(values):
    """Highest clock-aligned block mean per hour for each window.

    `values` has one row per hour and 60 minute readings per row. A w-minute window
    is what the hour would look like if the data were stored at w-minute resolution.
    """
    return {f"peak_{w}": values.reshape(len(values), 60 // w, w).mean(axis=2).max(axis=1) for w in WINDOWS}


def hour_peaks(minutes, hours):
    """Block peaks for every eligible hour of one household."""
    eligible = hours[hours["eligible"]].sort_values("hour_start").reset_index(drop=True)
    keys = minutes["timestamp"].dt.floor("h")
    selected = minutes[keys.isin(eligible["hour_start"])].sort_values("timestamp")
    if len(selected) != 60 * len(eligible) or selected["load_kw"].isna().any():
        raise ValueError(f"{hours['household_id'].iloc[0]}: eligible hours do not hold 60 valid minutes")
    values = selected["load_kw"].to_numpy().reshape(len(eligible), 60)
    if not (selected["timestamp"].to_numpy()[::60] == eligible["hour_start"].to_numpy()).all():
        raise ValueError(f"{hours['household_id'].iloc[0]}: minute blocks do not align with hours")
    return eligible[["household_id", "hour_start", "zero_run_minutes"]].assign(**block_peaks(values))


def usable_days(usable_hours):
    """Household-days with at least MIN_DAY_HOURS usable hours, summarized from those hours."""
    days = usable_hours.assign(date=usable_hours["hour_start"].dt.normalize()).groupby(
        ["household_id", "city", "date"]).agg(
        usable_hours=("peak_60", "size"),
        daily_mean_kw=("peak_60", "mean"),
        daily_peak_kw=("peak_1", "max"),
        daily_max_hourly_mean_kw=("peak_60", "max"),
    ).reset_index()
    return days[days["usable_hours"].ge(MIN_DAY_HOURS)].reset_index(drop=True)


def household_profiles(usable_hours, hours):
    """One row per household for the household-level comparison."""
    hourly = usable_hours.assign(night=usable_hours["hour_start"].dt.hour.isin(NIGHT_HOURS))
    profile = hourly.groupby(["household_id", "city"]).agg(
        mean_load_kw=("peak_60", "mean"),
        peak_minute_kw=("peak_1", "max"),
        peak_hourly_mean_kw=("peak_60", "max"),
    )
    night = hourly[hourly["night"]].groupby("household_id")["peak_60"].sum()
    profile["night_share"] = night / hourly.groupby("household_id")["peak_60"].sum()
    profile["load_factor"] = profile["mean_load_kw"] / profile["peak_minute_kw"]
    totals = hours.groupby("household_id").agg(
        zero=("zero_minutes", "sum"), valid=("valid_minutes", "sum"),
        eligible=("eligible", "sum"), bins=("eligible", "size"))
    profile["zero_share"] = (totals["zero"] / totals["valid"]).reindex(profile.index, level="household_id").values
    profile["coverage"] = (totals["eligible"] / totals["bins"]).reindex(profile.index, level="household_id").values
    return profile.reset_index()


def retention(peaks):
    """Share of the minute peak retained at each window, over hours with a positive minute peak."""
    positive = peaks[peaks["peak_1"].gt(0)]
    shares = {w: positive[f"peak_{w}"] / positive["peak_1"] for w in WINDOWS}
    return {
        "hours": len(positive),
        "median": {w: round(float(s.median()), 4) for w, s in shares.items()},
        "q25": {w: round(float(s.quantile(0.25)), 4) for w, s in shares.items()},
        "q75": {w: round(float(s.quantile(0.75)), 4) for w, s in shares.items()},
    }


def benchmark(release):
    """Time and memory to load and draw one household-year at minute and hourly resolution."""
    results = {}
    for name, table, column, value in (
        ("minute", "household_minute.parquet", "timestamp", "load_kw"),
        ("hour", "household_hour.parquet", "hour_start", "mean_load_kw"),
    ):
        loads, draws = [], []
        for _ in range(BENCHMARK_REPEATS):
            start = time.perf_counter()
            frame = pd.read_parquet(release / table, columns=[column, value],
                                    filters=[("household_id", "==", BENCHMARK_HOUSEHOLD)])
            loads.append(time.perf_counter() - start)
            figure, axis = plt.subplots(figsize=(12, 3))
            start = time.perf_counter()
            axis.plot(frame[column], frame[value], linewidth=0.5)
            figure.canvas.draw()
            draws.append(time.perf_counter() - start)
            plt.close(figure)
        results[name] = {
            "rows": len(frame),
            "load_seconds_median": round(float(np.median(loads)), 4),
            "draw_seconds_median": round(float(np.median(draws)), 4),
            "frame_memory_mb": round(frame.memory_usage(deep=True).sum() / 2**20, 2),
        }
    results["household"] = BENCHMARK_HOUSEHOLD
    results["repeats"] = BENCHMARK_REPEATS
    results["environment"] = f"{platform.system()} {platform.release()}, Python {platform.python_version()}"
    return results


def summarize(peaks, days, households, release):
    usable = peaks[peaks["usable"]]
    positive = usable[usable["peak_1"].gt(0)]
    loss = 1 - positive["peak_60"] / positive["peak_1"]
    city_loss = (positive.assign(loss=loss).groupby(["city", "household_id"])["loss"].median()
                 .groupby("city").median())
    day_loss = 1 - days["daily_max_hourly_mean_kw"] / days["daily_peak_kw"]
    house_loss = 1 - households["peak_hourly_mean_kw"] / households["peak_minute_kw"]
    manifest = json.loads((release / "manifest.json").read_text(encoding="utf-8"))
    sizes = {name: round((release / name).stat().st_size / 2**20, 1)
             for name in ("household_minute.parquet", "household_hour.parquet")}
    return {
        "release_preprocessing_sha256": manifest["preprocessing_sha256"],
        "rows": {name: manifest["row_counts"][name] for name in sizes},
        "file_mb": sizes,
        "eligible_hours": len(peaks),
        "usable_hours": len(usable),
        "hours_with_zero_minute_peak": int(usable["peak_1"].eq(0).sum()),
        "retained_share_usable": retention(usable),
        "retained_share_all_eligible": retention(peaks),
        "hourly_peak_loss": {
            "median_kw": round(float((positive["peak_1"] - positive["peak_60"]).median()), 3),
            "median_share": round(float(loss.median()), 4),
            "q25_share": round(float(loss.quantile(0.25)), 4),
            "q75_share": round(float(loss.quantile(0.75)), 4),
            "city_median_of_household_medians": city_loss.round(4).to_dict(),
        },
        "daily_max_loss": {
            "days": len(days),
            "median_share": round(float(day_loss.median()), 4),
            "median_kw": round(float((days["daily_peak_kw"] - days["daily_max_hourly_mean_kw"]).median()), 3),
        },
        "household_max_loss": {
            "median_share": round(float(house_loss.median()), 4),
            "min_share": round(float(house_loss.min()), 4),
            "max_share": round(float(house_loss.max()), 4),
        },
        "benchmark": benchmark(release),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=DATA_DIR / "processed" / "v1")
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR / "processed" / "reduction")
    parser.add_argument("--household", help="analyze one household, for example H001")
    args = parser.parse_args()

    households = pd.read_parquet(args.release / "households.parquet")
    if args.household:
        households = households[households["household_id"].eq(args.household)]
        if households.empty:
            parser.error(f"unknown household {args.household}")
    hours = pd.read_parquet(args.release / "household_hour.parquet").merge(households, on="household_id")

    frames = []
    for index, household_id in enumerate(households["household_id"], start=1):
        minutes = pd.read_parquet(args.release / "household_minute.parquet", columns=["timestamp", "load_kw"],
                                  filters=[("household_id", "==", household_id)])
        frames.append(hour_peaks(minutes, hours[hours["household_id"].eq(household_id)]))
        if index % 10 == 0 or index == len(households):
            print(f"Processed {index}/{len(households)} households.", flush=True)
    peaks = pd.concat(frames, ignore_index=True).merge(households, on="household_id")
    peaks["usable"] = peaks["zero_run_minutes"].lt(ZERO_RUN_CUTOFF_MINUTES)

    # The block peaks must reproduce the release's own hourly peak and mean.
    check = peaks.merge(hours[["household_id", "hour_start", "peak_load_kw", "mean_load_kw"]],
                        on=["household_id", "hour_start"])
    if not (np.allclose(check["peak_1"], check["peak_load_kw"]) and np.allclose(check["peak_60"], check["mean_load_kw"])):
        raise ValueError("Block peaks disagree with the hourly table")

    usable = peaks[peaks["usable"]]
    days = usable_days(usable)
    weather = pd.read_parquet(args.release / "weather_hour.parquet")
    daily_weather = weather.assign(date=weather["hour_start"].dt.normalize()).groupby(["city", "date"])[
        ["temperature", "humidity"]].mean().reset_index()
    days = days.merge(daily_weather, on=["city", "date"], how="left")
    days["peak_to_mean"] = days["daily_peak_kw"] / days["daily_mean_kw"]
    profiles = household_profiles(usable, hours)

    # Skardu weather is excluded from weather comparisons (docs/PROJECT_CONTEXT.md#skardu-weather).
    weather_days = days[days["city"].ne("Skardu") & days["daily_mean_kw"].gt(0)]
    per_city = weather_days.groupby("city").size()
    sample = weather_days.groupby("city").sample(n=min(SAMPLE_DAYS_PER_CITY, per_city.min()),
                                                 random_state=SAMPLE_SEED)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    peaks.to_parquet(args.output_dir / "hour_peaks.parquet", index=False)
    days.to_parquet(args.output_dir / "household_days.parquet", index=False)
    sample.to_parquet(args.output_dir / "household_day_sample.parquet", index=False)
    profiles.to_parquet(args.output_dir / "household_profiles.parquet", index=False)
    summary = summarize(peaks, days, profiles, args.release)
    summary["household_day_sample"] = {"per_city": int(len(sample) // sample["city"].nunique()),
                                       "eligible_days_by_city": per_city.to_dict(), "seed": SAMPLE_SEED}
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
