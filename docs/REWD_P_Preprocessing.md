# REWD-P preprocessing

## Build a local release

Run these commands from the repository root. uv uses Python 3.14 and installs the dependencies pinned in `uv.lock`. The [setup guide](../data/DATA_ACCESS.md) documents the upstream files and manual verification.

```sh
uv python install 3.14
uv sync --locked
uv run --locked python scripts/setup_rewdp.py
uv run --locked python -m scripts.preprocess_rewdp
uv run --locked python -m unittest discover -s tests
uv run --locked python -m scripts.check_measurement_definitions
uv run --locked python -m scripts.classify_zero_runs
```

The preprocessing command checks the original files against the [source lock](../data/rewdp_sources.json) and publishes the complete output to `data/processed/v4/`. Release v2 stored blank-circuit zeros as missing; v3 also counts near-zero readings (at or below 0.5 W) in zero runs; v4 also stores days that exactly repeat another day as missing. Delete older local releases once v4 is built. The output is local and Git-ignored. To reproduce the release alongside an existing copy, use `--output-dir data/processed/verification`. To exercise one household, use `--household H001`, which writes `data/processed/pilot-H001/`. Each build uses a new directory so a failed or repeated run preserves a verified release.

Run `uv run --locked python -m scripts.print_cleaning_examples` after preprocessing to compare source and release rows for H050, H018 and the metadata spelling variants. The script only reads files.

## Table definitions

| File | Key | Columns and interpretation |
|---|---|---|
| `households.parquet` | `household_id` | Project ID assigned by sorting normalized city and source house number, and `city`. The lookup uses only the metadata needed to link households and cities. |
| `household_metadata.parquet` | `household_id` | 43 household attributes from the metadata workbook with standardized names and types: 9 categorical fields (for example `tenure`, `grid_connection`, `roof`), resident counts, plot and covered area, building details, and appliance counts. Missing values stay null. See [Household metadata](#household-metadata). |
| `household_minute.parquet` | `household_id`, `timestamp` | Whole-house `load_kw`, `quality` (`valid`, `missing`, `conflict`, `no_read`, or `repeated`), `source_rows` contributing to the minute, and `circuit_state`: the raw sub-circuit channels in that minute, `none` (the home records no sub-circuits), `blank` (all empty), `all_zero`, or `some_load`. Generation channels are not counted as sub-circuits. Absent minute keys remain gaps. |
| `household_hour.parquet` | `household_id`, `hour_start` | `expected_minutes`, `observed_minutes`, `valid_minutes`, `conflicting_minutes`, and `eligible`. `mean_load_kw` and `peak_load_kw` are populated for eligible hours. `zero_minutes` counts valid readings of exactly 0 kW, `near_zero_minutes` counts valid readings at or below 0.5 W (including exact zeros), and `zero_run_minutes` gives the length of the longest zero run that overlaps the hour, measured across hour boundaries. All bins within the household's observed span appear, including gaps. |
| `weather_hour.parquet` | `city`, `hour_start` | `temperature`, `humidity`, `dew`, `precipitation`, `wind_speed`, `wind_direction`, `pressure`, `solar_radiation`, `solar_energy`, and `uv_index`. Values retain their source units. The hour keys use the recorded clock; the [analysis decisions](PROJECT_CONTEXT.md#weather-units-and-clock-alignment) treat it as the electricity clock and note that the labels most likely mark interval ends. |

### Source columns not released

| Source columns | Why | What the release keeps |
|---|---|---|
| Sub-circuit and appliance channels: most of the 96 distinct column labels the electricity files use besides the timestamp | They differ from home to home, and no view needs them | Their state in each minute, `circuit_state`, which tells a no-read from a real zero |
| Solar generation channels (H028, H029) | Only two homes record generation, and `load_kw` measures consumption whether or not the panels generate | The `solar` flag that `load_metadata()` adds for the eight homes with panels or a net meter |
| `Room Dimensions` in the metadata | It lists one or two rooms in mixed formats, with no consistent meaning | — |
| `House` and `City` in the metadata | They are replaced by the project keys | `household_id` and `city` |

Two pairs of fields overlap. `solar_energy` approximately equals `solar_radiation` × 3,600 / 10⁶ ([weather source](PROJECT_CONTEXT.md#weather-source)); it is kept as published and no view uses it. Total residents should equal permanent plus temporary residents, but the two differ in two homes ([household metadata](#household-metadata)), so neither is derived from the others.

`manifest.json` records the scope, input checksums, code and lockfile checksums, timestamp convention, and table row counts. `audit.json` records the household and release totals, including source rows, removed duplicate files, duplicate minute keys, rejected or missing values, absent minutes, weather coverage, eligible hours, and eligible hours whose 60 readings are all zero. Use the manifest and audit to compare two builds before using their tables together.

## Cleaning and coverage rules

- Match electricity filenames to workbook `City` and `House` keys. Verify that each city and house number has one byte-distinct electricity CSV. Count copies separately in the audit. City names are trimmed and title-cased, and house numbers are parsed from the metadata `House` labels. The three whole-house column labels in the source files (`Usage (kW)`, `Usage..kW.`, `Usage_kW`) all become `load_kw`.
- Read household timestamps on the recorded clock with no timezone conversion. Date-only values represent midnight. Accept timestamps at exact minute boundaries. The minute table combines rows with the same household and minute. Agreeing finite readings yield one value. Conflicting readings or groups without a usable reading yield a null load with a quality flag. Preserve finite values, including zero and negative values. The audit distinguishes missing load values from invalid ones and counts rejected timestamp rows.
- Expected coverage spans a household's first through last parseable minute. Clip the expected minute counts for the first and last hourly bins to that span. A bin qualifies for comparison when all 60 minutes have valid readings. Compute mean and peak power in kW from those same minutes. Missing readings and gaps remain visible in coverage counts.
- A whole-house 0 whose sub-circuits are all blank has no corroborating measurement. We treat it as a no-read: its load is null and its quality `no_read`. Other zeros remain valid unless a separate rule, such as the copied-day check, invalidates the minute. The [analysis decisions](PROJECT_CONTEXT.md#zero-readings-and-outages) give the evidence and the tags `scripts/classify_zero_runs.py` adds to zero runs.
- A complete day whose 1,440 readings exactly repeat, in order, another day of the same household is a copy, not a measurement: every copy's load is null and its quality `repeated`, because the data cannot show which date the readings belong to. Days with fewer than 100 distinct readings are not compared, since flat days, such as a vacant home reading 0, can repeat without being copies. Only H039 has repeated days: 15–26 May and 15–26 August 2024 are identical, 34,560 minutes in all.

  `uv run --locked python -m scripts.plot_copied_days` draws the two copies from the original file and prints the match: all 17,280 minutes are equal, against none of the 4,320 minutes after the copies.

  ![H039: 15–26 May and 15–26 August 2024 drawn on one axis; the lines coincide only on the copied days](../figures/data_issues/copied_days.png)

- Some hours hold all their readings at minute 00: the export lost the minutes, so 38 to 60 readings share one minute key. They disagree, so the minute is a `conflict`, and the rest of the hour is absent or has no reading; the hour is not eligible. The audit counts these minute-00 conflicts (`hour_stamped_minutes`). The readings cannot be placed within their hour, so they stay missing.
- A zero run is a sequence of consecutive minute keys that all have a valid load at or below 0.5 W (`NEAR_ZERO_KW`, 0.0005 kW); a higher, missing, or conflicting reading or an absent minute ends it. Near-zero readings count because the meter records whole joules per minute, and spells of 0 kW broken by single 1 J readings are otherwise split into short runs; the [analysis decisions](PROJECT_CONTEXT.md#long-zero-load-runs) give the evidence for the cutoff. Long runs may reflect supply interruptions, vacancy, or meter faults, and the release does not decide which. Analyses that exclude or separate them should state the `zero_run_minutes` threshold they apply.
- Metadata column names are trimmed and renamed to snake_case. Free-text values are trimmed, lower-cased, and mapped to standard labels through an explicit table in the script; numeric fields must parse as numbers, and counts must be whole. An unmapped value or a changed set of columns stops the build.
- Weather is keyed separately by city and recorded hour. Require unique hourly keys and matching city names. The release preserves weather units as published. Weather-linked comparisons follow the units and clock convention in the [analysis decisions](PROJECT_CONTEXT.md#weather-units-and-clock-alignment).

## Full v4 audit

| Stage | Count |
|---|---:|
| Rows across 69 original electricity CSVs | 35,734,531 |
| Rows after removing 10 byte-identical copies | 30,707,062 |
| Rows excluded for timestamps off the minute boundary | 9 |
| Excess rows combined within repeated household-minute keys | 330,900 |
| Published household-minute rows | 30,376,153 |
| Published minute rows with a valid load | 29,227,756 |
| Minute rows stored as `no_read` (0 kW with every sub-circuit blank) | 427,291 |
| Minute rows stored as `repeated` (copied days) | 34,560 |
| Published household-hour bins | 515,786 |
| Household-hour bins eligible for peak comparison | 474,388 |
| Eligible bins whose 60 readings are all 0 kW | 7,579 |

The nine excluded rows were recorded 41 seconds into consecutive minutes. Their intended minute keys are unverified. Of the published minute rows, 678,775 had no usable source reading and 7,771 had disagreeing finite readings for the same household and minute. 5,338 of those conflicts are hours stamped at minute 00: 389 in H018 (31 July to 17 August 2024), 2,921 in H053 and 2,028 in H058 (July to December 2023). Of the 782,815 valid zero-load minutes, 525,247 have every sub-circuit at 0, 250,656 come from the two homes without sub-circuits (H001, H030), and 6,912 have load on some sub-circuit. Another 1,169,918 valid readings are positive but at or below 0.5 W. Among eligible bins, 32,264 overlap a zero run of at least 60 minutes and 16,323 overlap one of at least 24 hours. The weather table contains 74,736 city-hour rows. The local audit gives the corresponding breakdown by household and city.

## Outliers

No reading is removed as an outlier. Every valid reading is a physically plausible whole-house load: the highest is 18.90 kW (H026), 53 minutes exceed 15 kW, and no reading is negative. No household's maximum is more than 6.37 times its own 99.9th percentile (H059: 3.71 kW against 0.58 kW), which is the kind of short spike the reduction analysis measures rather than noise to discard. Long zero-load runs, which could reflect vacancy, outages or equipment faults, are flagged rather than removed; see the zero-run rule above. `scripts/check_measurement_definitions.py` prints these figures.

## Household metadata

The workbook's free text uses several spellings for one meaning. Each value maps to one label, for example `Cemeted` to `cemented`; `Fall Ceiling`, `Fall Celling`, and `Fal Ceiling` to `false_ceiling`; `3 phase` and `3 Phase` to `three_phase`; and `Residing as tenant` to `rented`. Labels that combine materials keep the main finish: two "cemented" exterior walls with paint become `painted`, and `White Cement` and `Plaster` become `cement_plaster`. `Other Electronic Devices` becomes a count (`other_devices`), so H008's two massage chairs and H027's one keep their number but not their type. `Room Dimensions` is not released: it lists one or two rooms in mixed formats. The mapping table in `scripts/preprocess_rewdp.py` is the full record.

REWD-P publishes no field definitions. The same group's PRECON survey ([Nadeem and Arshad, 2019](https://doi.org/10.1145/3307772.3328317), section 4; [S3](REWD_P_Dataset_and_Selection_Report.md#sources)) records the same fields and defines them: children are under 14, adults 14 to 59, and seniors over 60, close to the REWD-P column labels (0–13, 14–60, above 60); temporary residents are occupants who are away for several days at a time for jobs or studies. The project reads the REWD-P fields with these definitions, which the publisher has not confirmed.

Values are released as published, including these inconsistencies, which `scripts/check_measurement_definitions.py` prints:

- H012 is missing 30 of the 43 fields; 34 values are missing in total.
- The three age groups add up to permanent residents in 52 of 58 households and to all residents in 37, so they most likely count permanent residents. Permanent plus temporary residents should equal the total, but differ in two homes: H033 records 0 total residents against 7 permanent and 1 temporary, and H031 records 4 against 5 and 1.
- `covered_area` has no stated unit. It equals the plot area in marla for 29 households and is smaller for 28; for H022 it is 120 against a 65-marla plot.
- Eight households have solar panels or a net meter (H008, H010, H021, H026, H028, H029, H033, H034). Their `load_kw` is total consumption, not grid import (see [what a minute reading measures](PROJECT_CONTEXT.md#what-a-minute-reading-measures)), but their grid bills and demand differ from other homes. `load_metadata()` in `scripts/analysis_common.py` adds a `solar` flag for them. The release does not include the generation channel recorded for H028 and H029.
- H037's roof was concrete with reflective paint applied "in July"; the year is not stated.

## Coverage

`uv run --locked python -m scripts.plot_coverage` draws one row per household and one column per day from 16 July 2023 to 28 November 2024, and prints the counts below. A day is usable with at least 20 usable hours (eligible and outside a zero run of 24 hours or more); otherwise it is a long zero-load day if any hour overlaps such a run, partial if any minute has a valid reading, and a gap if none has (a day of no-reads counts as a gap).

| Day state | Household-days |
|---|---:|
| Usable | 18,781 |
| Partial | 1,036 |
| Long zero-load run | 766 |
| No readings (gap) | 917 |
| Outside the household's monitoring period | 8,118 |

Most households are monitored from 1 November 2023 to 30 October 2024 (44 start and 39 end on those dates); most Skardu homes run from July 2023 to July 2024, so city comparisons mix seasons unless they match months. `uv run --locked python -m scripts.plot_dataset_overview` draws each home's monitoring period by city.

![Each home's monitoring period, grouped by city](../figures/dataset/overview.png) Four households have under half their monitored days usable: H005 (25.8%), H025 (26.6%), H027 (11.2%), and H053 (18.9%). Comparisons keep them and mark them as low-coverage; see [uneven coverage](PROJECT_CONTEXT.md#uneven-coverage).

![Household-day coverage](../figures/coverage/coverage.png)

The interactive version, `figures/coverage/coverage_interactive.html`, shows each day's state and usable hours on hover.

## Team handoff

Views read the release through the shared rules in `scripts/analysis_common.py`. The [visualization handoff](Visualization_Handoff.md) gives the tables, rules, and findings for each view. The minute table has 30 million rows; read one household at a time with `pd.read_parquet(path, filters=[("household_id", "==", "H001")])` rather than loading it whole.
