"""Classify zero-load and no-read runs as likely supply cuts, likely outages, no-reads, or unknown.

Reads the release's minute, household, and weather tables; writes run and household-hour
tables and prints the evidence behind each tag, including why rain is not used as evidence.
Run after preprocessing:
uv run --locked python -m scripts.classify_zero_runs
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.analysis_common import RELEASE_DIR, ZERO_RUNS_DIR, load_hours, supply_cut_share
from scripts.preprocess_rewdp import HOUR_STAMPED_ROWS

SYNC_MINUTES = 2  # starts this close in two homes count as the same event
SHIFT = pd.Timedelta(hours=3)  # baseline: the same comparison with one side moved by this much
MIN_EVENT_MINUTES = 15  # shorter runs coincide by chance too often to count as shared events
KINDS = {"all_zero": "flat", "none": "unverifiable", "some_load": "mixed"}


def household_runs(minutes):
    """Runs of consecutive minutes with the same zero kind: blank (no-read), flat, unverifiable, or mixed."""
    kind = minutes["circuit_state"].map(KINDS).where(minutes["load_kw"].eq(0))
    kind = kind.mask(minutes["quality"].eq("no_read"), "blank")
    frame = pd.DataFrame({"timestamp": minutes["timestamp"], "kind": kind})
    new_run = frame["kind"].ne(frame["kind"].shift()) | frame["timestamp"].diff().ne(pd.Timedelta(minutes=1))
    frame["run"] = new_run.cumsum()
    runs = frame.dropna(subset=["kind"]).groupby("run").agg(
        start=("timestamp", "first"), end=("timestamp", "last"), minutes=("timestamp", "size"), kind=("kind", "first"))
    return runs.reset_index(drop=True)


def nearest_gap(starts, pool):
    """Distance from each start to the nearest time in a sorted pool."""
    if len(pool) == 0:
        return np.full(len(starts), np.timedelta64(10**9, "m"))
    index = np.searchsorted(pool, starts)
    before = pool[np.clip(index - 1, 0, len(pool) - 1)]
    after = pool[np.clip(index, 0, len(pool) - 1)]
    return np.minimum(np.abs(starts - before), np.abs(after - starts))


def synced(runs, others, same_city, shift=pd.Timedelta(0)):
    """Whether each run starts within SYNC_MINUTES of a run in another home (same city or other cities)."""
    result = pd.Series(False, index=runs.index)
    shifted = others.assign(start=others["start"] + shift)
    for (city, household), group in runs.groupby(["city", "household_id"]):
        in_scope = shifted["city"].eq(city) if same_city else shifted["city"].ne(city)
        pool = np.sort(shifted.loc[in_scope & shifted["household_id"].ne(household), "start"].to_numpy())
        result[group.index] = nearest_gap(group["start"].to_numpy(), pool) <= np.timedelta64(SYNC_MINUTES, "m")
    return result


def rain_at_start(runs, weather):
    """Whether the weather hour covering each run's start had precipitation (labels mark interval ends)."""
    rain = weather.assign(rain=weather["precipitation"].gt(0)).set_index(["city", "hour_start"])["rain"]
    keys = pd.MultiIndex.from_arrays([runs["city"], runs["start"].dt.floor("h") + pd.Timedelta(hours=1)])
    return pd.Series(rain.reindex(keys).to_numpy(), index=runs.index).fillna(False).astype(bool)


def shared_starts(runs, same_city=True):
    """Runs of MIN_EVENT_MINUTES or more that start with another home's such run (same city or other cities)."""
    long_runs = runs[runs["minutes"].ge(MIN_EVENT_MINUTES)]
    return synced(long_runs, long_runs, same_city=same_city).reindex(runs.index, fill_value=False)


def hour_stamped_starts(minutes):
    """Minute-01 keys of hours whose readings were all stamped at minute 00 (a conflict holding an hour of
    rows). A run starting there fills the rest of an hour the export broke, so it is not an event."""
    stamped = minutes["quality"].eq("conflict") & minutes["timestamp"].dt.minute.eq(0) & minutes[
        "source_rows"].ge(HOUR_STAMPED_ROWS)
    return set(minutes.loc[stamped, "timestamp"] + pd.Timedelta(minutes=1))


def tag(runs):
    """Likely supply cut: a flat run shared with a neighbour. Likely outage: a no-read run shared with a
    neighbour. Likely collection gap: a no-read run shared with a home in another city, which a local
    power cut cannot explain. Other no-reads and zeros keep no cause."""
    blank, flat = runs["kind"].eq("blank"), runs["kind"].eq("flat")
    tags = pd.Series("zero_unknown", index=runs.index)
    tags[blank] = "no_read"
    tags[blank & runs["shared_start"]] = "likely_outage"
    tags[blank & runs["other_city_start"]] = "likely_collection_gap"
    tags[flat & runs["shared_start"]] = "likely_supply_cut"
    return tags


def tagged_hours(runs):
    """Minutes of each household-hour inside likely supply cuts and likely outages."""
    rows = []
    for name in ("likely_supply_cut", "likely_outage"):
        chosen = runs[runs["tag"].eq(name)]
        minutes = pd.DataFrame({
            "household_id": np.repeat(chosen["household_id"].to_numpy(), chosen["minutes"].to_numpy()),
            "timestamp": np.concatenate([pd.date_range(start, end, freq="min").to_numpy()
                                         for start, end in zip(chosen["start"], chosen["end"])] or [[]]),
        })
        counts = minutes.groupby(["household_id", minutes["timestamp"].dt.floor("h").rename("hour_start")]).size()
        rows.append(counts.rename(f"{name}_minutes"))
    return pd.concat(rows, axis=1).fillna(0).astype("int64").reset_index()


def rain_evidence(runs, weather):
    """No-read runs starting in rain against the city's rainy hours, with and without broken export hours."""
    base = weather.assign(rain=weather["precipitation"].gt(0)).groupby("city")["rain"].mean()
    blank = runs[runs["kind"].eq("blank") & runs["minutes"].between(MIN_EVENT_MINUTES, 1440)]
    rows = []
    for city, group in blank.groupby("city"):
        rest = group[~group["after_stamped_hour"]]
        top = group["household_id"].value_counts()
        rows.append({"city": city, "runs": len(group), "rainy_start_ratio": group["rain_at_start"].mean() / base[city],
                     "top_home": f"{top.index[0]} ({top.iloc[0]})", "in_stamped_hours": len(group) - len(rest),
                     "other_runs": len(rest),
                     "other_rainy_start_ratio": rest["rain_at_start"].mean() / base[city] if len(rest) else None})
    print(f"\nNo-read runs ({MIN_EVENT_MINUTES} min to 1 day) starting in a rainy hour, as a multiple of the city's "
          f"share of rainy hours; runs filling an hour stamped at minute 00 (the export lost its minutes) apart:")
    print(pd.DataFrame(rows).round(2).to_string(index=False))


def evidence(runs, weather):
    print("Runs and minutes by kind and tag:")
    print(runs.groupby(["kind", "tag"]).agg(runs=("minutes", "size"), minutes=("minutes", "sum")).to_string())
    print("\nZero and no-read minutes by city and kind:")
    print(runs.pivot_table(index="city", columns="kind", values="minutes", aggfunc="sum", fill_value=0).to_string())

    print(f"\nRuns starting within {SYNC_MINUTES} min of another home's run of at least the same length "
          f"(chance: the other runs moved by -6, -3, +3, and +6 hours):")
    rows = []
    for kind in ("flat", "blank", "unverifiable"):
        for length in (5, MIN_EVENT_MINUTES, 30, 60):
            pool = runs[runs["minutes"].ge(length)]
            group = pool[pool["kind"].eq(kind)]
            for scope, same in (("same city", True), ("other cities", False)):
                observed = synced(group, pool, same).mean()
                chance = np.mean([synced(group, pool, same, pd.Timedelta(hours=h)).mean() for h in (-6, -3, 3, 6)])
                rows.append({"kind": kind, "min_minutes": length, "scope": scope, "runs": len(group),
                             "observed": round(observed, 3), "chance": round(chance, 3),
                             "beyond_chance": round(1 - chance / observed, 2) if observed else None})
    print(pd.DataFrame(rows).to_string(index=False))

    print("\nShare of runs (15 min to 1 day) starting in a rainy hour, against the city's share of rainy hours:")
    base = weather.assign(rain=weather["precipitation"].gt(0)).groupby("city")["rain"].mean()
    middle = runs[runs["minutes"].between(15, 1440)]
    table = middle.groupby(["kind", "city"]).agg(runs=("rain_at_start", "size"), rainy_start=("rain_at_start", "mean"))
    table["rainy_hours"] = table.index.get_level_values("city").map(base)
    print(table[table["runs"].ge(20)].round(3).to_string())

    rain_evidence(runs, weather)

    flat = runs[runs["kind"].eq("flat")]
    monthly = flat.groupby([flat["city"], flat["start"].dt.to_period("M")])["minutes"].sum().unstack(0, fill_value=0)
    print("\nFlat-zero minutes by month (meter running, every circuit at 0):")
    print(monthly.to_string())

    skardu = runs[runs["city"].eq("Skardu") & runs["kind"].eq("flat") & runs["minutes"].ge(MIN_EVENT_MINUTES)]
    homes = sorted(skardu["household_id"].unique())
    print(f"\nSkardu flat runs of {MIN_EVENT_MINUTES}+ min: share of the row home's runs with the column home starting "
          f"within {SYNC_MINUTES} min, observed / chance (column moved by {SHIFT}); pairs above 0.2 observed:")
    for row in homes:
        starts = skardu.loc[skardu["household_id"].eq(row), "start"].to_numpy()
        for column in homes:
            if row == column:
                continue
            pool = np.sort(skardu.loc[skardu["household_id"].eq(column), "start"].to_numpy())
            observed = (nearest_gap(starts, pool) <= np.timedelta64(SYNC_MINUTES, "m")).mean()
            chance = (nearest_gap(starts, np.sort(pool + SHIFT.to_timedelta64())) <= np.timedelta64(SYNC_MINUTES, "m")).mean()
            if observed > 0.2:
                print(f"  {row} ({len(starts)} runs) with {column}: {observed:.2f} / {chance:.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", type=Path, default=RELEASE_DIR)
    parser.add_argument("--output-dir", type=Path, default=ZERO_RUNS_DIR)
    args = parser.parse_args()

    households = pd.read_parquet(args.release / "households.parquet")
    weather = pd.read_parquet(args.release / "weather_hour.parquet", columns=["city", "hour_start", "precipitation"])
    frames = []
    for household_id, city in households.itertuples(index=False):
        minutes = pd.read_parquet(args.release / "household_minute.parquet",
                                  columns=["timestamp", "load_kw", "quality", "source_rows", "circuit_state"],
                                  filters=[("household_id", "==", household_id)])
        runs = household_runs(minutes.sort_values("timestamp"))
        frames.append(runs.assign(household_id=household_id, city=city,
                                  after_stamped_hour=runs["start"].isin(hour_stamped_starts(minutes))))
    runs = pd.concat(frames, ignore_index=True)
    runs["shared_start"] = shared_starts(runs)
    runs["other_city_start"] = shared_starts(runs, same_city=False)
    runs["rain_at_start"] = rain_at_start(runs, weather)
    runs["tag"] = tag(runs)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    columns = ["household_id", "city", "start", "end", "minutes", "kind", "shared_start", "other_city_start", "rain_at_start", "tag"]
    runs[columns].to_parquet(args.output_dir / "zero_runs.parquet", index=False)
    tagged_hours(runs).to_parquet(args.output_dir / "supply_cut_hours.parquet", index=False)
    evidence(runs, weather)
    hours = load_hours(args.release, columns=["household_id", "hour_start", "observed_minutes"])
    share = supply_cut_share(hours, args.output_dir).rename("share")
    by_city = share.to_frame().join(households.set_index("household_id")).groupby("city")["share"]
    print("\nShare of recorded minutes inside likely supply cuts, by city (median / max across homes):")
    print(by_city.agg(["median", "max"]).round(4).to_string())
    print(f"Homes above 1%: {share[share.gt(0.01)].round(3).sort_values(ascending=False).to_dict()}")
    print(f"\nWrote {len(runs):,} runs to {args.output_dir}")


if __name__ == "__main__":
    main()
