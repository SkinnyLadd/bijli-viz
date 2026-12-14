"""Print the evidence behind the zero-run cutoff, weather, daily comparison, and outlier decisions.

Run after preprocessing: uv run --locked python -m scripts.check_measurement_definitions
"""

import argparse
from pathlib import Path

import pandas as pd

from scripts.analysis_common import MIN_DAY_HOURS, RELEASE_DIR, ZERO_RUN_CUTOFF_MINUTES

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
    full_days = usable[usable.eq(24)].index.get_level_values("household_id")
    excluded = sorted(set(hours["household_id"]) - set(full_days))
    print(f"Households with no day of 24 usable hours: {len(excluded)} {excluded}")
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


def metadata_evidence(release, kept_hours):
    """Consistency of the household metadata as published."""
    metadata = pd.read_parquet(release / "household_metadata.parquet")
    print("\nHousehold metadata:")
    print(f"  Households: {len(metadata)}; missing values: {int(metadata.isna().sum().sum())}")
    print(f"  Missing values by household (over 2): "
          f"{metadata.set_index('household_id').isna().sum(axis=1).loc[lambda s: s.gt(2)].to_dict()}")
    known = metadata.dropna(subset=["residents_total", "children"])
    ages = known["children"] + known["adults"] + known["seniors"]
    print(f"  Age groups sum to permanent residents: {int(ages.eq(known['residents_permanent']).sum())} "
          f"of {len(known)}; to all residents: {int(ages.eq(known['residents_total']).sum())}")
    print(f"  Total residents 0 while permanent residents > 0: "
          f"{known.loc[known['residents_total'].eq(0) & known['residents_permanent'].gt(0), 'household_id'].tolist()}")
    parts = known["residents_permanent"] + known["residents_temporary"]
    mismatch = known[parts.ne(known["residents_total"]).fillna(False)]
    print("  Permanent plus temporary residents differ from the total: "
          f"{mismatch[['household_id', 'residents_total', 'residents_permanent', 'residents_temporary']].to_dict('records')}")
    print(f"  Fewer than 2 residents in total: "
          f"{metadata.loc[metadata['residents_total'].lt(2).fillna(False), 'household_id'].tolist()}")
    ups = metadata["ups_units"].dropna()
    print(f"  Households reporting a UPS: {int(ups.gt(0).sum())} of {len(ups)}")
    area = metadata.dropna(subset=["covered_area", "plot_area_marla"])
    print(f"  Covered area equal to / below / above plot area: {int(area['covered_area'].eq(area['plot_area_marla']).sum())}"
          f" / {int(area['covered_area'].lt(area['plot_area_marla']).sum())} / "
          f"{area.loc[area['covered_area'].gt(area['plot_area_marla']), 'household_id'].tolist()}")
    solar = metadata["roof"].eq("solar_panels").fillna(False) | metadata["grid_connection"].eq("net_metered").fillna(False)
    print(f"  Solar panels or net meter: {metadata.loc[solar, 'household_id'].tolist()}")
    print(f"  Reflective roof paint: {metadata.loc[metadata['roof'].eq('concrete_reflective_paint').fillna(False), 'household_id'].tolist()}")
    mean_load = kept_hours.groupby("household_id")["mean_load_kw"].mean()
    numeric = metadata.set_index("household_id").select_dtypes("number")
    ranks = numeric.rank().corrwith(mean_load.reindex(numeric.index).rank()).dropna()
    print("  Rank correlation with household mean load over kept hours (strongest five):")
    print(ranks.reindex(ranks.abs().sort_values(ascending=False).index).head(5).round(2).to_string())
    for column in ["tenure", "grid_connection", "roof", "exterior_wall", "residence_floor"]:
        print(f"  {column}: {metadata[column].value_counts(dropna=False).to_dict()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    release = parser.parse_args().release

    hours = pd.read_parquet(release / "household_hour.parquet").merge(
        pd.read_parquet(release / "households.parquet"), on="household_id")
    weather = pd.read_parquet(release / "weather_hour.parquet")

    kept_hours = zero_run_evidence(hours)
    weather_evidence(weather)
    electricity_clock_evidence(kept_hours)
    daily_coverage_evidence(kept_hours, hours)
    outlier_evidence(release, sorted(hours["household_id"].unique()))
    metadata_evidence(release, kept_hours)


if __name__ == "__main__":
    main()
