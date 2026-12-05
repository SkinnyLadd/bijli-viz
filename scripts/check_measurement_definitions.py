"""Print the evidence behind the zero-run cutoff, weather, daily comparison, and outlier decisions.

Run after preprocessing: uv run --locked python -m scripts.check_measurement_definitions
"""

import argparse
from pathlib import Path

import pandas as pd

from scripts.analysis_common import MIN_DAY_HOURS, ZERO_RUN_CUTOFF_MINUTES
from scripts.setup_rewdp import DATA_DIR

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

    # An hourly energy total in MJ/m2 equals the mean power in W/m2 x 3600 s / 1e6.
    sunny = weather["solar_radiation"].gt(100)
    ratio = weather.loc[sunny, "solar_energy"] / (weather.loc[sunny, "solar_radiation"] * 3600 / 1e6)
    print(f"\nsolar_energy / (solar_radiation x 3600 / 1e6): median {ratio.median():.3f}, "
          f"IQR {ratio.quantile(0.25):.3f}-{ratio.quantile(0.75):.3f}")
    print("\nMedian pressure and maximum wind speed by city:")
    print(weather.groupby("city").agg(pressure=("pressure", "median"), wind_speed=("wind_speed", "max")))

    # PMD reported a January 2024 mean monthly minimum of -7.8 C for Skardu:
    # https://cdpc.pmd.gov.pk/Pakistan_Monthly_Climate_Summary_Jan_2024.pdf
    january = weather[weather["hour_start"].dt.to_period("M") == "2024-01"]
    daily = january.groupby(["city", january["hour_start"].dt.date])["temperature"].agg(["min", "max"])
    print("\nJanuary 2024 mean daily minimum and maximum temperature by city:")
    print(daily.groupby("city").mean().round(1))
    year = weather[weather["hour_start"].between("2023-12-01", "2024-11-30 23:00")]
    print("\nPrecipitation from December 2023 to November 2024 by city (mm):")
    print(year.groupby("city")["precipitation"].sum().round(0).to_string())


def electricity_clock_evidence(kept_hours):
    profile = kept_hours.pivot_table(index=kept_hours["hour_start"].dt.hour,
                                     columns=kept_hours["hour_start"].dt.month,
                                     values="mean_load_kw", aggfunc="mean")
    # In winter the evening rise should follow sunset (about 17:00-18:00 PKT); in summer
    # night-time cooling moves it later. A UTC clock would place the winter rise near midday.
    print("\nRecorded hour with the steepest load increase between 15:00 and 22:00, by month:")
    print(profile.loc[15:22].diff().idxmax().to_string())


def daily_coverage_evidence(kept_hours, hours):
    usable = kept_hours.groupby(["household_id", "city", kept_hours["hour_start"].dt.date]).size()
    usable = usable[usable.ge(MIN_DAY_HOURS)]
    all_days = hours.groupby(["household_id", hours["hour_start"].dt.date]).ngroups
    print(f"\nHousehold-days with at least {MIN_DAY_HOURS} eligible, kept hours: "
          f"{len(usable):,} of {all_days:,} ({len(usable) / all_days:.1%}), "
          f"{usable.index.get_level_values('household_id').nunique()} households")
    print(usable.groupby("city").size().to_string())
    without_skardu = usable.drop("Skardu", level="city")
    print(f"Without Skardu: {len(without_skardu):,} household-days, "
          f"{without_skardu.index.get_level_values('household_id').nunique()} households")


def outlier_evidence(release, household_ids):
    """Extreme whole-house readings relative to each household's own distribution."""
    rows = []
    for household_id in household_ids:
        load = pd.read_parquet(release / "household_minute.parquet", columns=["load_kw"],
                               filters=[("household_id", "==", household_id)])["load_kw"].dropna()
        rows.append({"household_id": household_id, "max_kw": load.max(), "p99_9_kw": load.quantile(0.999),
                     "minutes_above_15_kw": int(load.gt(15).sum()), "negative_minutes": int(load.lt(0).sum())})
    table = pd.DataFrame(rows).set_index("household_id")
    table["max_over_p99_9"] = table["max_kw"] / table["p99_9_kw"]
    print("\nOutlier check on valid minute readings:")
    print(f"  Highest reading: {table['max_kw'].max():.2f} kW ({table['max_kw'].idxmax()})")
    print(f"  Largest ratio of a household's maximum to its own 99.9th percentile: "
          f"{table['max_over_p99_9'].max():.2f} ({table['max_over_p99_9'].idxmax()})")
    print(f"  Minutes above 15 kW: {table['minutes_above_15_kw'].sum():,}; negative minutes: "
          f"{table['negative_minutes'].sum():,}")
    print("  Households with the highest max / 99.9th percentile ratio:")
    print(table.sort_values("max_over_p99_9", ascending=False).head(5).round(2).to_string())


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
    daily_coverage_evidence(kept_hours, hours)
    outlier_evidence(release, sorted(hours["household_id"].unique()))


if __name__ == "__main__":
    main()
