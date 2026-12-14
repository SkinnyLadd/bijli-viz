"""Draw the typical home's day: winter against summer, and the week before Ramadan against its first week.

Run after preprocessing: uv run --locked python -m scripts.plot_daily_timing
"""

import argparse
import textwrap
from pathlib import Path

import matplotlib

from scripts.analysis_common import (FIGURE_ROOT, INK, PRIMARY, RELEASE_DIR, SECONDARY, SECONDARY_INK, SLIDE_DIR,
                                     SLIDE_SIZE, SOURCE, chart_style, load_hours, slide_style)
from scripts.analyze_daily_timing import (FIRST_WEEK, MIN_SEASON_DAYS, MIN_WEEK_DAYS, SUMMER, WEEK_BEFORE, WINTER,
                                          dates, home_profiles, usable_day_hours)

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)

FIGURE_DIR = FIGURE_ROOT / "daily_timing"
# The x-axis runs from noon to noon, so the night sits in the middle instead of at both edges.
HOURS = list(range(12, 24)) + list(range(12))
BASE_COLOR, CHANGE_COLOR = PRIMARY, SECONDARY


def paired_typical(before, after):
    """The typical home's profile (median across homes at each hour) for homes present in both periods."""
    homes = before.index.intersection(after.index)
    return before.loc[homes].median(), after.loc[homes].median(), len(homes)


def season_profiles(usable):
    month = usable["date"].dt.month
    every_day = usable["date"].unique()
    winter = home_profiles(usable[month.isin(WINTER)], every_day, MIN_SEASON_DAYS)
    summer = home_profiles(usable[month.isin(SUMMER)], every_day, MIN_SEASON_DAYS)
    return paired_typical(winter, summer)


def ramadan_profiles(usable):
    before = home_profiles(usable, dates(WEEK_BEFORE), MIN_WEEK_DAYS)
    first = home_profiles(usable, dates(FIRST_WEEK), MIN_WEEK_DAYS)
    homes = before.index.intersection(first.index)
    higher = int((first.loc[homes, 4] > before.loc[homes, 4]).sum())
    change = float(((first.loc[homes, 4] - before.loc[homes, 4]) * 100).median())
    return (*paired_typical(before, first), higher, change)


def draw_pair(axis, base, changed, base_label, changed_label):
    x = range(len(HOURS))
    for profile, color, label in ((base, BASE_COLOR, base_label), (changed, CHANGE_COLOR, changed_label)):
        axis.plot(x, profile.reindex(HOURS).to_numpy(), color=color, linewidth=2.2, marker="o", markersize=3.5,
                  label=label)
    axis.axhline(1, color=SECONDARY_INK, linewidth=1, linestyle=(0, (4, 3)), label="The home's average hour")
    axis.set_xticks(range(0, len(HOURS), 3), [f"{HOURS[i]:02d}:00" for i in range(0, len(HOURS), 3)])
    axis.set_xlim(-0.5, len(HOURS) - 0.5)
    axis.set_ylim(0, 1.75)
    axis.legend(loc="lower left", frameon=False)


def mark_point(axis, hour, value, color):
    axis.plot([HOURS.index(hour)], [value], marker="o", markersize=10, color=color, markeredgecolor="white",
              markeredgewidth=2, zorder=5)


def mark_peak(axis, profile, color, text, offset, align, size=10):
    hour = int(profile.idxmax())
    mark_point(axis, hour, profile.max(), color)
    axis.annotate(f"{text} {hour:02d}:00", (HOURS.index(hour), profile.max()), textcoords="offset points",
                  xytext=offset, ha=align, color=INK, fontsize=size, fontweight="bold")
    return hour, float(profile.max())


def figure(usable, path, slide=False):
    """The report figure, or with slide=True a larger-text version without the method note."""
    winter, summer, season_homes = season_profiles(usable)
    before, first, ramadan_homes, higher, change = ramadan_profiles(usable)
    if slide:
        slide_style()
    else:
        chart_style()
        plt.rcParams.update({"font.size": 11, "axes.titlesize": 13})
    label_size = 14 if slide else 10
    figure, (left, right) = plt.subplots(1, 2, figsize=SLIDE_SIZE if slide else (13, 5), sharey=True)

    draw_pair(left, winter, summer, "Winter (Dec–Feb)", "Summer (Jun–Aug)")
    winter_peak = mark_peak(left, winter, BASE_COLOR, "Winter peak", (-6, 12), "right", label_size)
    summer_peak = mark_peak(left, summer, CHANGE_COLOR, "Summer peak", (6, 12), "left", label_size)
    left.set_title("A. Summer nights" if slide else "A. In summer, the peak moves past midnight", loc="left")
    left.set_ylabel("Load ÷ the home's average hour" if slide else "Load as a multiple of the home's average hour")

    draw_pair(right, before, first, "Week before Ramadan (5–11 Mar)", "First week of Ramadan (12–18 Mar)")
    band = (HOURS.index(3) - 0.5, HOURS.index(5) + 0.5)
    right.axvspan(*band, color=CHANGE_COLOR, alpha=0.08, linewidth=0)
    mark_point(right, 4, first[4], CHANGE_COLOR)
    right.annotate(f"04:00: +{change:.0f}% of the daily average,\n{higher} of {ramadan_homes} homes higher",
                   (HOURS.index(4), first[4]), xytext=(HOURS.index(4), 1.5), ha="right" if slide else "center",
                   color=INK, fontsize=label_size, fontweight="bold",
                   arrowprops={"arrowstyle": "-", "color": SECONDARY_INK, "linewidth": 1})
    right.set_title("B. Ramadan (sehri, before dawn)" if slide else "B. In Ramadan, a rise before dawn (sehri)", loc="left")

    note = (f"Typical home: the median across homes of each home's mean load at each hour divided by its average "
            f"hour. A: {season_homes} homes with {MIN_SEASON_DAYS}+ usable days in each season. B: {ramadan_homes} "
            f"homes with {MIN_WEEK_DAYS}+ usable days in each week, 2024. Source: REWD-P (LUMS Energy Institute).")
    if slide:
        note = f"Typical home across {season_homes} (A) and {ramadan_homes} (B) homes. {SOURCE}"
    figure.text(0.01, 0.01, textwrap.fill(note, 190), color=SECONDARY_INK, fontsize=11 if slide else 8.5)
    figure.tight_layout(rect=(0, 0.05 if slide else 0.06, 1, 1))
    figure.savefig(path, dpi=200)
    plt.close(figure)
    if slide:
        return
    print(f"Seasons: {season_homes} homes; typical peak winter {winter_peak[0]:02d}:00 ({winter_peak[1]:.2f}), "
          f"summer {summer_peak[0]:02d}:00 ({summer_peak[1]:.2f})")
    print(f"Ramadan: {ramadan_homes} homes; at 04:00 {higher} higher, median change {change:+.1f} points; typical home "
          f"{before[4]:.2f} before, {first[4]:.2f} in the first week")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    args = parser.parse_args()
    hours = load_hours(args.release, columns=["household_id", "hour_start", "eligible", "zero_run_minutes",
                                              "mean_load_kw"])
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    usable = usable_day_hours(hours)
    figure(usable, FIGURE_DIR / "daily_timing.png")
    SLIDE_DIR.mkdir(parents=True, exist_ok=True)
    figure(usable, SLIDE_DIR / "daily_timing.png", slide=True)
    print(f"Wrote {FIGURE_DIR / 'daily_timing.png'} and {SLIDE_DIR / 'daily_timing.png'}")


if __name__ == "__main__":
    main()
