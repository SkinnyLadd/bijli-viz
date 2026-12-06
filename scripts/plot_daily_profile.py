"""Build the daily load profile view: typical days by household and month, with rule-picked real days.

Writes the JSON behind figures/daily_profile/index.html and a static figure for the report.
Run after preprocessing and scripts.classify_zero_runs:
    uv run --locked python -m scripts.plot_daily_profile
"""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from scripts.analysis_common import (FIGURE_ROOT, INK, MIN_DAY_HOURS, PRIMARY, RELEASE_DIR, SECONDARY, SECONDARY_INK,
                                     ZERO_RUNS_DIR, chart_style, load_hours, load_metadata,
                                     low_coverage_households, supply_cut_share, usable_day_hours, usable_hour_mask)

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

FIGURE_DIR = FIGURE_ROOT / "daily_profile"
DATA_OUT = FIGURE_DIR / "data"
# Zero runs with these tags are shaded in the drill-down so they read as supply cuts, not low demand.
CUT_TAGS = ("likely_supply_cut", "likely_outage")
# Months compared in the static report figure: mid-winter and early summer.
WINTER, SUMMER = 1, 6


def usable_hours_on_usable_days(hours):
    """Usable hours that fall on household-days with at least MIN_DAY_HOURS usable hours."""
    usable = hours[usable_hour_mask(hours)].assign(date=lambda frame: frame["hour_start"].dt.normalize())
    days = usable_day_hours(hours)
    good_days = days[days.ge(MIN_DAY_HOURS)].index
    return usable[pd.MultiIndex.from_frame(usable[["household_id", "date"]]).isin(good_days)].assign(
        month=lambda frame: frame["date"].dt.month, hour=lambda frame: frame["hour_start"].dt.hour)


def typical_profiles(kept):
    """Mean hourly load and mean hourly peak per household, calendar month, and hour of day."""
    return kept.groupby(["household_id", "month", "hour"]).agg(
        mean_kw=("mean_load_kw", "mean"), peak_kw=("peak_load_kw", "mean"), days=("date", "nunique")).reset_index()


def pick_days(kept):
    """Two real days per household-month, chosen by rule rather than by eye.

    typical: daily mean load closest to the household-month median (earliest date on ties).
    peak: the day holding the household-month's highest minute peak (earliest date on ties).
    """
    daily = kept.groupby(["household_id", "month", "date"]).agg(
        mean_kw=("mean_load_kw", "mean"), peak_kw=("peak_load_kw", "max")).reset_index()
    daily = daily.sort_values(["household_id", "month", "date"])
    group = daily.groupby(["household_id", "month"])
    daily["distance"] = (daily["mean_kw"] - group["mean_kw"].transform("median")).abs()
    typical = daily.loc[group["distance"].idxmin()].assign(kind="typical")
    peak = daily.loc[group["peak_kw"].idxmax()].assign(kind="peak")
    return pd.concat([typical, peak])[["household_id", "month", "kind", "date"]].reset_index(drop=True)


def rounded(values):
    """A JSON list in kW with three decimals; missing values become null, never zero."""
    return [None if pd.isna(value) else round(float(value), 3) for value in values]


def day_detail(date, day_hours, day_minutes, runs):
    """Hourly mean and peak, 1,440 minute readings, and supply-cut spans for one household-day.

    Hours that are not usable and minutes whose quality is not `valid` are null, so they draw as gaps.
    """
    hour_index = pd.Index(range(24))
    usable = day_hours[usable_hour_mask(day_hours)]
    usable = usable.set_index(usable["hour_start"].dt.hour)
    minutes = day_minutes[day_minutes["quality"].eq("valid")]
    minute_of_day = (minutes["timestamp"] - date) // pd.Timedelta(minutes=1)
    load = pd.Series(minutes["load_kw"].to_numpy(), index=minute_of_day).reindex(range(1440))
    day_end = date + pd.Timedelta(days=1)
    cuts = runs[runs["start"].lt(day_end) & runs["end"].ge(date)]
    spans = [[int(max((run.start - date) // pd.Timedelta(minutes=1), 0)),
              int(min((run.end - date) // pd.Timedelta(minutes=1), 1439)), run.tag] for run in cuts.itertuples()]
    return {
        "date": f"{date:%Y-%m-%d}",
        "hour_mean": rounded(usable["mean_load_kw"].reindex(hour_index)),
        "hour_peak": rounded(usable["peak_load_kw"].reindex(hour_index)),
        "minutes": rounded(load),
        "cuts": spans,
    }


def profile_table(frame, value):
    """24 values per key, ordered by hour of day, with nulls where an hour has no data."""
    return rounded(frame.set_index("hour")[value].reindex(range(24)))


def household_files(release, hours, picks, runs):
    """One JSON object per household: month -> day kind -> day detail."""
    for household_id, chosen in picks.groupby("household_id"):
        minutes = pd.read_parquet(release / "household_minute.parquet", columns=["timestamp", "load_kw", "quality"],
                                  filters=[("household_id", "==", household_id)])
        own_hours = hours[hours["household_id"].eq(household_id)]
        own_runs = runs[runs["household_id"].eq(household_id)]
        days = {}
        for pick in chosen.itertuples():
            date, day_end = pick.date, pick.date + pd.Timedelta(days=1)
            days.setdefault(str(pick.month), {})[pick.kind] = day_detail(
                date, own_hours[own_hours["hour_start"].between(date, day_end, inclusive="left")],
                minutes[minutes["timestamp"].between(date, day_end, inclusive="left")], own_runs)
        yield household_id, days


def hidden_share(day):
    """Share of each usable hour's minute peak that its hourly mean hides, for hours with a positive peak."""
    mean, peak = np.array(day["hour_mean"], dtype=float), np.array(day["hour_peak"], dtype=float)
    keep = ~np.isnan(mean) & (peak > 0)
    return 1 - mean[keep] / peak[keep]


def static_figure(household_id, city, profiles, day, path):
    """Panel A: winter and summer typical profiles. Panel B: the summer typical day at minute resolution."""
    figure, (top, bottom) = plt.subplots(2, 1, figsize=(11, 8.5))
    hours = np.arange(24)
    for month, style, name in ((WINTER, "--", "January"), (SUMMER, "-", "June")):
        rows = profiles[profiles["month"].eq(month)].set_index("hour").reindex(hours)
        top.plot(hours, rows["mean_kw"], style, color=PRIMARY, marker="o", markersize=3,
                 label=f"{name}: hourly mean ({int(rows['days'].max())} days)")
        top.plot(hours, rows["peak_kw"], style, color=SECONDARY, marker="^", markersize=3,
                 label=f"{name}: mean of each hour's minute peak")
    top.set_xticks(range(0, 24, 3), [f"{hour:02d}:00" for hour in range(0, 24, 3)])
    top.set_ylabel("Load (kW)")
    top.set_title(f"A. Typical day in {household_id} ({city}): the hourly view sits well below each hour's peak",
                  loc="left")
    top.legend(frameon=False, fontsize=8, ncol=2)

    minute_x = np.arange(1440) / 60
    bottom.plot(minute_x, np.array(day["minutes"], dtype=float), color=SECONDARY, linewidth=0.6,
                label="Minute readings (average power over each minute)")
    bottom.step(np.arange(25), np.append(np.array(day["hour_mean"], dtype=float), np.nan), where="post",
                color=PRIMARY, linewidth=2, label="Hourly mean")
    bottom.plot(hours + 0.5, np.array(day["hour_peak"], dtype=float), "^", color=INK, markersize=4,
                label="Hourly peak (highest minute)")
    for start, end, _ in day["cuts"]:
        bottom.axvspan(start / 60, (end + 1) / 60, color="#bdbdbd", alpha=0.5, linewidth=0)
    share = np.median(hidden_share(day))
    bottom.set_xticks(range(0, 25, 3), [f"{hour:02d}:00" for hour in range(0, 25, 3)])
    bottom.set_xlim(0, 24)
    # Headroom so the legend row sits above the highest minute and peak marker.
    highest = np.nanmax(np.r_[np.array(day["minutes"], dtype=float), np.array(day["hour_peak"], dtype=float)])
    bottom.set_ylim(0, highest * 1.18)
    bottom.set_ylabel("Load (kW)")
    bottom.set_title(f"B. Its typical June day ({day['date']}): the hourly mean hides a median "
                     f"{share:.0%} of each hour's peak", loc="left")
    bottom.legend(handles=[
        Line2D([], [], color=SECONDARY, linewidth=0.8, label="Minute readings (average power over each minute)"),
        Line2D([], [], color=PRIMARY, linewidth=2, label="Hourly mean"),
        Line2D([], [], color=INK, marker="^", linestyle="none", label="Hourly peak (highest minute)"),
        Patch(color="#bdbdbd", alpha=0.5, label="Likely supply cut or outage"),
    ][:4 if day["cuts"] else 3], frameon=False, fontsize=8, ncol=4)
    figure.text(0.01, 0.01, f"Usable hours (all 60 minutes valid, no run of 24 h or more at or below 0.5 W) on days with "
                f"{MIN_DAY_HOURS}+ usable hours; calendar months pool July 2023 to November 2024. The day is the one whose "
                "daily mean is closest to the month's median.\nGaps are hours or minutes without valid readings. "
                "Source: REWD-P (LUMS Energy Institute).", color=SECONDARY_INK, fontsize=8)
    figure.tight_layout(rect=(0, 0.05, 1, 1))
    figure.savefig(path, dpi=200)
    plt.close(figure)



def report_household(profiles):
    """The household with the most usable days across January and June (lowest ID on ties)."""
    both = profiles[profiles["month"].isin([WINTER, SUMMER])].groupby(["household_id", "month"])["days"].max()
    both = both.unstack().dropna()
    totals = both.sum(axis=1).sort_index()
    return totals.idxmax()


def write_json(path, payload):
    path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    parser.add_argument("--zero-runs-dir", type=Path, default=ZERO_RUNS_DIR)
    args = parser.parse_args()

    hours = load_hours(args.release, columns=["household_id", "hour_start", "eligible", "observed_minutes",
                                              "zero_run_minutes", "mean_load_kw", "peak_load_kw"])
    kept = usable_hours_on_usable_days(hours)
    profiles = typical_profiles(kept)
    picks = pick_days(kept)
    runs = pd.read_parquet(args.zero_runs_dir / "zero_runs.parquet",
                           columns=["household_id", "start", "end", "tag"])
    runs = runs[runs["tag"].isin(CUT_TAGS)]

    metadata = load_metadata(args.release).set_index("household_id")
    low = set(low_coverage_households(hours))
    cut_share = supply_cut_share(hours, args.zero_runs_dir)
    city_profile = profiles.merge(metadata["city"], left_on="household_id", right_index=True).groupby(
        ["city", "month", "hour"]).agg(mean_kw=("mean_kw", "mean"), households=("household_id", "nunique")).reset_index()

    DATA_OUT.mkdir(parents=True, exist_ok=True)
    write_json(DATA_OUT / "profiles.json", {
        "households": [{
            "id": household_id, "city": metadata.at[household_id, "city"],
            "solar": bool(metadata.at[household_id, "solar"]), "low_coverage": household_id in low,
            "supply_cut_share": round(float(cut_share.get(household_id, 0)), 4),
            "months": sorted(int(month) for month in profiles.loc[profiles["household_id"].eq(household_id), "month"].unique()),
        } for household_id in sorted(profiles["household_id"].unique())],
        "profiles": {household_id: {str(month): {
            "mean": profile_table(rows, "mean_kw"), "peak": profile_table(rows, "peak_kw"),
            "days": [None if pd.isna(value) else int(value)
                     for value in rows.set_index("hour")["days"].reindex(range(24))],
        } for month, rows in group.groupby("month")} for household_id, group in profiles.groupby("household_id")},
        "cities": {city: {str(month): {"mean": profile_table(rows, "mean_kw"), "households": int(rows["households"].max())}
                          for month, rows in group.groupby("month")} for city, group in city_profile.groupby("city")},
        "period": [f"{kept['date'].min():%Y-%m-%d}", f"{kept['date'].max():%Y-%m-%d}"],
    })

    shares, details = [], {}
    for household_id, days in household_files(args.release, hours, picks, runs):
        write_json(DATA_OUT / f"{household_id}.json", days)
        details[household_id] = days
        shares += [hidden_share(day) for month in days.values() for day in month.values()]

    chart_style()
    chosen = report_household(profiles)
    static_figure(chosen, metadata.at[chosen, "city"], profiles[profiles["household_id"].eq(chosen)],
                  details[chosen][str(SUMMER)]["typical"], FIGURE_DIR / "daily_profile.png")

    shares = np.concatenate(shares)
    month_count = profiles.groupby("household_id")["month"].nunique()
    print(f"Households: {len(month_count)}; household-months: {int(month_count.sum())} "
          f"(per household: min {month_count.min()}, median {int(month_count.median())}, max {month_count.max()})")
    print(f"Usable hours behind the profiles: {len(kept):,} on {kept[['household_id', 'date']].drop_duplicates().shape[0]:,} "
          f"usable days ({kept['date'].min():%d %b %Y} to {kept['date'].max():%d %b %Y})")
    print(f"Picked days: {len(picks):,} ({picks['kind'].value_counts().to_dict()})")
    print(f"Median share of the minute peak hidden by the hourly mean, over {len(shares):,} usable hours with a "
          f"positive peak on picked days: {np.median(shares):.1%}")
    print(f"Report figure household: {chosen} ({metadata.at[chosen, 'city']})")
    size = sum(path.stat().st_size for path in DATA_OUT.iterdir())
    print(f"Wrote {len(list(DATA_OUT.iterdir()))} JSON files ({size / 1e6:.1f} MB) to {DATA_OUT}")
    print(f"Wrote {FIGURE_DIR / 'daily_profile.png'}")


if __name__ == "__main__":
    main()
