"""When in the day homes use electricity: Ramadan's pre-dawn rise and summer's late-night peak.

Each home's average load at each hour is divided by its average over the same days, so homes of
every size compare on one scale: 1.25 at 04:00 means that hour ran 25% above the home's average.
Run after preprocessing:
uv run --locked python -m scripts.analyze_daily_timing
"""

import argparse
from pathlib import Path

import pandas as pd

from scripts.analysis_common import CITY_ORDER, MIN_DAY_HOURS, RELEASE_DIR, load_hours, usable_hour_mask

# Pakistan's Ramadan 2024: the first fast was on 12 March and Eid al-Fitr on 10 April.
RAMADAN = (pd.Timestamp("2024-03-12"), pd.Timestamp("2024-04-09"))
WEEK_BEFORE = (pd.Timestamp("2024-03-05"), pd.Timestamp("2024-03-11"))
FIRST_WEEK = (pd.Timestamp("2024-03-12"), pd.Timestamp("2024-03-18"))
MONTH_BEFORE = (pd.Timestamp("2024-02-13"), pd.Timestamp("2024-03-11"))
MIN_WEEK_DAYS = 4  # usable days a home needs in each week of the Ramadan comparison
WINTER, SUMMER = {12, 1, 2}, {6, 7, 8}
MIN_SEASON_DAYS = 30  # usable days a home needs in each season
NIGHT = range(0, 5)  # 00:00 to 04:59


def usable_day_hours(hours):
    """Usable hours of usable household-days, with each day's mean load."""
    usable = hours[usable_hour_mask(hours)].assign(date=lambda frame: frame["hour_start"].dt.normalize(),
                                                   hour=lambda frame: frame["hour_start"].dt.hour)
    day = usable.groupby(["household_id", "date"])["mean_load_kw"]
    usable = usable.assign(day_hours=day.transform("size"), day_mean=day.transform("mean"))
    return usable[usable["day_hours"].ge(MIN_DAY_HOURS)]


def home_profiles(usable, days, min_days):
    """Each home's mean load by hour over the given dates, as a multiple of its mean daily load on those
    dates, for homes with at least min_days usable days among them."""
    chosen = usable[usable["date"].isin(days)]
    counts = chosen.groupby("household_id")["date"].nunique()
    chosen = chosen[chosen["household_id"].isin(counts.index[counts.ge(min_days)])]
    by_hour = chosen.pivot_table(index="household_id", columns="hour", values="mean_load_kw", aggfunc="mean")
    daily = chosen.drop_duplicates(["household_id", "date"]).groupby("household_id")["day_mean"].mean()
    return by_hour.div(daily, axis=0)


def paired_change(before, after):
    """Per hour: homes in both periods, homes higher after, and the median change in points of the daily mean."""
    homes = before.index.intersection(after.index)
    change = (after.loc[homes] - before.loc[homes]) * 100
    return pd.DataFrame({"homes": change.notna().sum(), "higher": change.gt(0).sum(),
                         "median_change_points": change.median().round(1)})


def dates(span):
    return pd.date_range(*span)


def ramadan(relative):
    week = paired_change(home_profiles(relative, dates(WEEK_BEFORE), MIN_WEEK_DAYS),
                         home_profiles(relative, dates(FIRST_WEEK), MIN_WEEK_DAYS))
    month = paired_change(home_profiles(relative, dates(MONTH_BEFORE), 2 * MIN_WEEK_DAYS),
                          home_profiles(relative, dates(RAMADAN), 2 * MIN_WEEK_DAYS))
    print(f"Ramadan: change in each hour's load (points of the daily mean), per home.\n"
          f"Week: {FIRST_WEEK[0]:%d %b}-{FIRST_WEEK[1]:%d %b} against {WEEK_BEFORE[0]:%d %b}-{WEEK_BEFORE[1]:%d %b}, "
          f"homes with {MIN_WEEK_DAYS}+ usable days in each. Month: all of Ramadan ({RAMADAN[0]:%d %b}-"
          f"{RAMADAN[1]:%d %b}) against the four weeks before, homes with {2 * MIN_WEEK_DAYS}+ usable days in each.")
    print(pd.concat({"week": week, "month": month}, axis=1).to_string())


def seasons(relative, households):
    month = relative["date"].dt.month
    winter = home_profiles(relative[month.isin(WINTER)], relative["date"].unique(), MIN_SEASON_DAYS)
    summer = home_profiles(relative[month.isin(SUMMER)], relative["date"].unique(), MIN_SEASON_DAYS)
    homes = winter.index.intersection(summer.index)
    winter, summer = winter.loc[homes], summer.loc[homes]
    night = (summer[list(NIGHT)].mean(axis=1) - winter[list(NIGHT)].mean(axis=1)) * 100
    print(f"\nSummer (Jun-Aug) against winter (Dec-Feb), {len(homes)} homes with {MIN_SEASON_DAYS}+ usable days "
          f"in each season.")
    print(f"00:00-04:59 load, median home: winter {winter[list(NIGHT)].mean(axis=1).median():.2f}, "
          f"summer {summer[list(NIGHT)].mean(axis=1).median():.2f} times the daily mean; "
          f"higher in summer in {int(night.gt(0).sum())} of {len(homes)} homes (median change {night.median():+.1f} points)")
    city = households.set_index("household_id")["city"].loc[homes]
    rows = []
    for name, members in [("All", homes)] + [(name, city.index[city.eq(name)]) for name in CITY_ORDER]:
        if len(members) == 0:
            continue
        typical_winter, typical_summer = winter.loc[members].median(), summer.loc[members].median()
        rows.append({"group": name, "homes": len(members),
                     "winter_peak_hour": int(typical_winter.idxmax()), "winter_peak": round(typical_winter.max(), 2),
                     "summer_peak_hour": int(typical_summer.idxmax()), "summer_peak": round(typical_summer.max(), 2)})
    print("Hour of the highest load in the typical home's day (median across homes at each hour), and its height:")
    print(pd.DataFrame(rows).to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    args = parser.parse_args()
    hours = load_hours(args.release, columns=["household_id", "hour_start", "eligible", "zero_run_minutes",
                                              "mean_load_kw"])
    relative = usable_day_hours(hours)
    print(f"{relative.groupby(['household_id', 'date']).ngroups:,} usable household-days "
          f"in {relative['household_id'].nunique()} homes.\n")
    ramadan(relative)
    seasons(relative, pd.read_parquet(args.release / "households.parquet"))


if __name__ == "__main__":
    main()
