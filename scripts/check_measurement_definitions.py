"""Print the evidence behind the zero-run cutoff and the weather unit and clock decisions.

Run after preprocessing: uv run --locked python -m scripts.check_measurement_definitions
"""

import argparse
from pathlib import Path

import pandas as pd

from scripts.setup_rewdp import DATA_DIR

ZERO_RUN_CUTOFF_MINUTES = 24 * 60
pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 10)


def zero_run_evidence(hours):
    eligible = hours[hours["eligible"]].copy()
    print("Eligible household-hours overlapping a zero run of at least the cutoff:")
    for cutoff_hours in (1, 6, 12, 24):
        excluded = eligible["zero_run_minutes"].ge(cutoff_hours * 60)
        print(
            f"  {cutoff_hours:>2} h: {excluded.sum():,} of {len(eligible):,} ({excluded.mean():.2%}), "
            f"{eligible.loc[excluded, 'household_id'].nunique()} households"
        )

    eligible["excluded"] = eligible["zero_run_minutes"].ge(ZERO_RUN_CUTOFF_MINUTES)
    households = eligible.groupby(["household_id", "city"]).agg(
        eligible_hours=("excluded", "size"),
        excluded_hours=("excluded", "sum"),
        mean_all_kw=("mean_load_kw", "mean"),
    )
    households["mean_kept_kw"] = eligible[~eligible["excluded"]].groupby("household_id")["mean_load_kw"].mean()
    households["excluded_share"] = households["excluded_hours"] / households["eligible_hours"]
    print("\nHouseholds with any hour excluded at the 24 h cutoff:")
    print(households[households["excluded_hours"].gt(0)].sort_values("excluded_share", ascending=False).round(3))
    print("\nMean of household mean load (kW) by city, all eligible hours and after the 24 h cutoff:")
    print(households.groupby("city")[["mean_all_kw", "mean_kept_kw"]].mean().round(3))
    return eligible[~eligible["excluded"]]


def weather_evidence(weather):
    print("\nTemperature and dew point range by city:")
    print(weather.groupby("city")[["temperature", "dew"]].agg(["min", "median", "max"]).round(1))
    print("\nMonthly mean temperature by city:")
    print(weather.pivot_table(index=weather["hour_start"].dt.month, columns="city",
                              values="temperature", aggfunc="mean").round(1))
    print(f"\nRows with dew point above temperature: {(weather['dew'] > weather['temperature']).mean():.4%}")
    radiation = weather.pivot_table(index=weather["hour_start"].dt.hour, columns="city",
                                    values="solar_radiation", aggfunc="mean")
    # Solar noon in Pakistan falls near 12:00-12:40 PKT and near 07:00 UTC.
    print("\nRecorded hour of peak mean solar radiation by city:")
    print(radiation.idxmax().to_string())


def electricity_clock_evidence(kept_hours):
    profile = kept_hours.pivot_table(index=kept_hours["hour_start"].dt.hour,
                                     columns=kept_hours["hour_start"].dt.month,
                                     values="mean_load_kw", aggfunc="mean")
    # Lighting demand should start near sunset, which moves from about 17:00 PKT in
    # December to about 19:00 PKT in June; a UTC clock would place it near 12:00-14:00.
    print("\nRecorded hour with the steepest load increase between 15:00 and 22:00, by month:")
    print(profile.loc[15:22].diff().idxmax().to_string())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=DATA_DIR / "processed" / "v1")
    release = parser.parse_args().release

    hours = pd.read_parquet(release / "household_hour.parquet").merge(
        pd.read_parquet(release / "households.parquet"), on="household_id")
    weather = pd.read_parquet(release / "weather_hour.parquet")

    kept_hours = zero_run_evidence(hours)
    weather_evidence(weather)
    electricity_clock_evidence(kept_hours)


if __name__ == "__main__":
    main()
