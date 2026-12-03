# REWD-P preprocessing

## Build a local release

Run these commands from the repository root. uv uses Python 3.14 and installs the dependencies pinned in `uv.lock`. The [setup guide](../data/DATA_ACCESS.md) documents the upstream files and manual verification.

```sh
uv python install 3.14
uv sync --locked
uv run --locked python scripts/setup_rewdp.py
uv run --locked python -m scripts.preprocess_rewdp
uv run --locked python -m unittest discover -s tests
```

The preprocessing command checks the original files against the [source lock](../data/rewdp_sources.json) and publishes the complete output to `data/processed/v1/`. The output is local and Git-ignored. To reproduce the release alongside an existing copy, use `--output-dir data/processed/verification`. To exercise one household, use `--household H001`, which writes `data/processed/pilot-H001/`. Each build uses a new directory so a failed or repeated run preserves a verified release.

## Table definitions

| File | Key | Columns and interpretation |
|---|---|---|
| `households.parquet` | `household_id` | Project ID assigned by sorting normalized city and source house number, and `city`. The lookup uses only the metadata needed to link households and cities. |
| `household_minute.parquet` | `household_id`, `timestamp` | Whole-house `load_kw`, `quality` (`valid`, `missing`, or `conflict`), and `source_rows` contributing to the minute. Absent minute keys remain gaps. |
| `household_hour.parquet` | `household_id`, `hour_start` | `expected_minutes`, `observed_minutes`, `valid_minutes`, `conflicting_minutes`, and `eligible`. `mean_load_kw` and `peak_load_kw` are populated for eligible hours. All bins within the household's observed span appear, including gaps. |
| `weather_hour.parquet` | `city`, `hour_start` | `temperature`, `humidity`, `dew`, `precipitation`, `wind_speed`, `wind_direction`, `pressure`, `solar_radiation`, `solar_energy`, and `uv_index`. Values retain their source units. The hour keys use the recorded clock, whose alignment with electricity is unresolved. |

`manifest.json` records the scope, input checksums, code and lockfile checksums, timestamp convention, and table row counts. `audit.json` records the household and release totals, including source rows, removed duplicate files, duplicate minute keys, rejected or missing values, absent minutes, weather coverage, and eligible hours. Use the manifest and audit to compare two builds before using their tables together.

## Cleaning and coverage rules

- Match electricity filenames to workbook `City` and `House` keys. Verify that each city and house number has one byte-distinct electricity CSV. Count copies separately in the audit.
- Read household timestamps on the recorded clock with no timezone conversion. Date-only values represent midnight. Accept timestamps at exact minute boundaries. The minute table combines rows with the same household and minute. Agreeing finite readings yield one value. Conflicting readings or groups without a usable reading yield a null load with a quality flag. Preserve finite values, including zero and negative values. The audit distinguishes missing load values from invalid ones and counts rejected timestamp rows.
- Expected coverage spans a household's first through last parseable minute. Clip the expected minute counts for the first and last hourly bins to that span. A bin qualifies for comparison when all 60 minutes have valid readings. Compute mean and peak power in kW from those same minutes. Missing readings and gaps remain visible in coverage counts.
- Weather is keyed separately by city and recorded hour. Require unique hourly keys and matching city names. The release preserves weather units as published. Confirm temperature units and clock alignment before a weather-linked comparison.

## Full v1 audit

| Stage | Count |
|---|---:|
| Rows across 69 original electricity CSVs | 35,734,531 |
| Rows after removing 10 byte-identical copies | 30,707,062 |
| Rows excluded for timestamps off the minute boundary | 9 |
| Excess rows combined within repeated household-minute keys | 330,900 |
| Published household-minute rows | 30,376,153 |
| Published minute rows with a valid load | 29,689,607 |
| Published household-hour bins | 515,786 |
| Household-hour bins eligible for peak comparison | 482,525 |

The nine excluded rows were recorded 41 seconds into consecutive minutes. Their intended minute keys are unverified. Of the published minute rows, 678,775 had no usable source reading and 7,771 had disagreeing finite readings for the same household and minute. The weather table contains 74,736 city-hour rows. The local audit gives the corresponding breakdown by household and city.

## Team handoff

Use the full `v1` build for both analysis and the local demo. Jawad can join minutes to eligible hours by household and the timestamp floored to an hour, then compare minute maxima and hourly means within that support. Maryam can filter by `household_id` and a time window to read an hourly profile and the matching minute detail. Both can read the Parquet files with pandas in the locked environment.
