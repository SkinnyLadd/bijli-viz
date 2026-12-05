# Project context

## Scope

**Official project name:** bijli-viz  
**Course:** DS-366 Data Visualization, NUST SEECS  
**Team:** three students  
**Dataset:** REWD-P, LUMS Energy Institute

The project concerns electricity demand, household differences, daily patterns, weather relationships, and peaks in monitored Pakistani homes. The [dataset report](REWD_P_Dataset_and_Selection_Report.md) describes the collection and explains its selection. The [alternatives document](Unselected_Datasets_Legacy.md) records why five other directions were not chosen.

The aim is an explainable visualization project with substantive analysis and a coherent narrative. The sample does not support national household estimates or causal claims about weather, outages, or bill savings without additional evidence.

## Requirements

The [project statement](../references/Project_Statement.pdf) is authoritative. The [course outline](../references/Course_Outline_DS366.docx) supplies course context.

| Requirement | Target |
|---|---|
| Dataset | At least 10,000 records and five variables spanning quantitative, categorical, and temporal types. |
| Preparation and wrangling | 20%; justified treatment of data issues and before/after documentation. |
| Data reduction | 15%; at least one justified technique with demonstrated usability improvement. |
| Visualization | 25%; at least six high-quality views, including two meaningful interactive views. |
| Analytical depth | 20%; non-trivial, evidence-supported insights and a coherent narrative. |
| Ethics and design | 10%; privacy, bias, accessibility, and honest visual encoding. |
| Team and presentation | 10%; meaningful participation and confident explanation by all three members. |
| Assessed outputs | A 15–20-page technical report and a 12–15-minute presentation. |

These are assessment requirements, not claims of implemented functionality. The selected collection combines electricity, metadata, and weather; an individual two-column meter file is not the whole dataset. Aggregation is allowed, and every reduced chart table need not contain 10,000 rows.

## Team responsibilities

| Owner | Assigned deliverables |
|---|---|
| Ahsan Adil — Data preparation | Acquire and profile REWD-P, build the reproducible cleaning workflow, and provide cleaned household-minute and household-hour tables with units and coverage. Produce the coverage visualization and document the before-and-after cleaning counts in the report. |
| Jawad Alam — Data reduction and peak analysis | Compare minute peaks and hourly means over the same eligible household-hours. Measure the row-count reduction and quantify how much hourly averaging lowers visible peaks. Deliver a runnable analysis, one comparison visualization, and the report’s reduction section. |
| Maryam Riaz — Visualization and presentation | Integrate the six-view portfolio and own the interactive daily load profile and peak drill-down, a household comparison, and a weather association view at daily resolution under the [analysis decisions](#analysis-decisions). Lead visual design, accessibility, and the presentation walkthrough. |

Ahsan validates the preprocessing on one household before building the full release. Jawad and Maryam use the same verified release to work in parallel. Jawad compares minutes and hourly summaries over the same eligible hours. Maryam uses the hourly profile and matching minute detail for the local demo. The [preprocessing guide](REWD_P_Preprocessing.md) defines the handoff tables and their coverage rules.

All three members select two or three verified findings, write the narrative together, and present their own contributions. Deliver six distinct views, at least two meaningfully interactive, and document the cleaning changes and the trade-off introduced by aggregation in the report.

## Repository contents

The repository contains documentation, recorded dataset findings, official course references, and commands to acquire and preprocess the pinned REWD-P release, the [data reduction analysis](REWD_P_Reduction_Analysis.md) and [coverage view](REWD_P_Preprocessing.md#coverage) with their figures, shared analysis rules in `scripts/analysis_common.py`, and a [visualization handoff](Visualization_Handoff.md). The raw files, inventory, and cleaned Parquet tables live in the local data directory. [Data access](../data/DATA_ACCESS.md) documents acquisition and verification.

## Analysis decisions

These decisions apply to the v1 release. Run `uv run --locked python -m scripts.check_measurement_definitions` after preprocessing to reproduce the evidence.

### Long zero-load runs

Household comparisons, city comparisons, daily load profiles, and the weather association view exclude eligible household-hours whose `zero_run_minutes` is at least 1,440 (24 hours). Zero runs shorter than 24 hours remain, because they may record supply interruptions within ordinary occupancy. Excluded hours stay in the cleaned tables and in the coverage view. The data cannot distinguish vacancy, meter faults, and long supply interruptions, so the report calls these periods extended zero-load periods and does not attribute a cause.

Zero-load hours rarely coincide across homes in the same city. Complete all-zero hours shared by at least two homes occur less often than independent homes would produce in Islamabad (155 against 307 expected), at most 1.5 times as often in Peshawar and Skardu, and never in Karachi, Lahore, or Multan. No three homes outside Skardu are all-zero in the same hour. City-wide power cuts would make zeros coincide, so most zeros are household-specific; outages on individual feeders remain possible. The one long gap shared across cities, 6 to 9 November 2023, removed readings from six homes in Islamabad, Lahore, and Peshawar at once, which points to data collection rather than supply. `scripts/check_minute_readings.py` prints these figures.

The cutoff excludes 9,546 of 482,525 eligible hours (1.98%) across 16 households. The largest shares are H050 (25.7%) and H001 (16.7%). Among city means of household mean load, Peshawar changes most, from 0.641 to 0.702 kW. Skardu changes from 0.361 to 0.365 kW, so the low Skardu demand is not explained by long zero runs.

### What a minute reading measures

Each whole-house `load_kw` value is the average power over its minute, not an instantaneous sample. Three checks in `scripts/check_minute_readings.py` support this:

- **Whole joules:** in 53 of 59 source files, over 95% of sampled readings multiplied by 60,000 lie within 0.02 of a whole number, so each reading is a whole number of joules used in the minute divided by 60 seconds (0.596266667 kW is 35,776 J ÷ 60 s). Values chosen at random would pass about 4% of the time; the other six files pass 18–95% of the time.
- **Switch-offs:** when an air-conditioner circuit stops, a median 83% of switch-offs across 26 circuits pass through one minute at a partial value. An instantaneous sample would drop straight to zero.
- **Partial values are evenly spread:** those partial values are spread evenly between zero and running power (quartiles 0.23, 0.45, and 0.67 of running power, against 0.23, 0.45, and 0.68 for an even spread), as expected when a switch falls at a random second of the minute.

The publisher does not name the meters. The same LUMS group's earlier PRECON dataset used eGauge meters with current clamps on the main breaker and selected sub-circuits, and named its whole-house column `Usage_kW`, one of the three names in REWD-P ([PRECON paper](https://web.lums.edu.pk/~eig/pdf/PRECON.pdf), sections 3 and 4). eGauge exports report average power over each interval ([eGauge export guide](https://kb.egauge.net/books/eguard-portfolio-manager/page/mass-csv-export)). REWD-P's equipment is therefore consistent with eGauge but not confirmed. The PRECON paper also notes that its meters lose power during outages and do not record appliances running on a UPS, but do record UPS batteries recharging afterwards; if REWD-P works the same way, loads during outages are missing from the data.

`Usage` is total consumption, not grid import. H028 and H029 have a solar generation channel, recorded as negative power up to 7.0 and 8.7 kW and not included in the release. In H028, `Usage` equals the sum of its circuits whether or not the panels are generating; in H029 the median difference stays within 0.05 kW. Neither reads zero while generating. No reading in any home is negative.

Consequences for the analysis: a "minute peak" is the highest one-minute average, so instantaneous peaks, such as a compressor starting, are higher still and the [reduction analysis](REWD_P_Reduction_Analysis.md) understates what averaging hides. Minute timestamps are taken to mark the start of each minute; the export convention is not documented.

### Weather source

The weather files are outdoor, city-level observations: one file per city, with wind speed (up to 111 km/h), wind direction, precipitation, solar radiation, and UV index, which indoor sensors do not record. Pressure is reduced to sea level (city medians 1,006–1,012 hPa), so it carries no altitude information. The [LUMS dataset page](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html) does not name the provider or collection method. The ten released fields match the hourly elements of [Visual Crossing's weather data](https://www.visualcrossing.com/resources/documentation/weather-data/weather-data-documentation/), and `solar_energy` equals `solar_radiation` × 3,600 / 10⁶ (W/m² over one hour expressed in MJ/m²), as its [unit definitions](https://www.visualcrossing.com/resources/documentation/weather-api/unit-groups-and-measurement-units/) describe. The data are consistent with that provider, but the publisher has not confirmed it.

### Weather units and clock alignment

The project uses degrees Celsius for `temperature` and `dew`, and Pakistan Standard Time (UTC+5, no daylight saving) for both weather and electricity timestamps. The publisher states neither; both are inferred from the released values.

- **Units:** city ranges run from −11.0 (Skardu) to 48.0 (Multan), monthly means follow each city's seasonal cycle, and dew point exceeds temperature in under 0.01% of rows.
- **Weather clock:** mean solar radiation peaks at recorded hour 13 in Islamabad, Karachi, Multan, and Peshawar and at hour 12 in Lahore and Skardu. Local solar noon falls near 12:00–12:30 PKT, whereas a UTC clock would place the peak near 07:00.
- **Electricity clock:** the steepest evening rise in household load comes at 17:00 in November and December, 18:00 from January to March, and 19:00 in April, tracking sunset. From May to October it comes at 20:00–22:00, consistent with night-time cooling rather than sunset. A UTC clock would place the winter rise near midday.

Weather hour labels most likely mark the end of each interval. Visual Crossing defines hourly solar radiation as the average over the preceding hour, so the hour labelled 13 covers 12:00–13:00, which contains solar noon in four of the six cities. The release column `hour_start` keeps the recorded label. Do not rely on hour-level alignment between weather and electricity.

### Daily weather comparison

The weather association view compares household-days with city-days. A household-day is used when at least 20 of its 24 hours are eligible and not excluded by the zero-run cutoff. Its daily load is the mean `mean_load_kw` of those hours. Daily weather is the mean of the city's hourly values for the same date. The rule keeps 19,508 of 21,500 household-days (90.7%) and all 59 households.

### Skardu weather

The weather association view excludes Skardu. Its weather file does not match observations for Skardu town. For January 2024 the file gives a mean daily minimum of −1.2 °C and a mean daily maximum of 15.7 °C. The Pakistan Meteorological Department reported Skardu as the coolest station that month, with a mean monthly minimum of −7.8 °C ([PMD monthly climate summary, January 2024](https://cdpc.pmd.gov.pk/Pakistan_Monthly_Climate_Summary_Jan_2024.pdf); the document was unavailable when checked, and the figure comes from its indexed text). We also reviewed published January climate averages for Skardu; these are likewise far below the file's values, for example a mean maximum of about 3 °C over 1961–2009 ([Climates to Travel](https://climatestotravel.com/climate/pakistan/skardu)). The file also records 1,467 mm of precipitation from December 2023 to November 2024, close to Islamabad's 1,444 mm. The location the values represent is unknown. Skardu electricity remains in every other view. Without Skardu, the weather view uses 16,542 household-days across 50 households.

### Uneven coverage

Household and city comparisons keep every household and show each one's coverage beside the comparison. Households were monitored over different periods: most from 1 November 2023 to 30 October 2024, most Skardu homes from July 2023 to July 2024. Comparing whole periods would mix seasons into city differences, so comparisons across cities or households match calendar months. Households with under half their monitored days usable (H005, H025, H027) are marked as low-coverage rather than dropped. The [coverage view](REWD_P_Preprocessing.md#coverage) gives the counts.

The evidence for this choice compares city means of daily load under three options. Dropping the three low-coverage homes moves only Islamabad (0.613 to 0.630 kW) and Lahore (1.005 to 1.067 kW). Restricting every home to November 2023 to June 2024 lowers every city by 8–21% and keeps 12,768 of 19,508 usable days, because it removes most of summer. The difference between periods is larger than the difference made by the three homes.

## Unresolved measurement definitions

- The REWD-P meter model and setup, and whether a minute's timestamp marks its start or end.
- Whether supply outages appear as missing minutes or as zero readings.
- The weather provider and station selection, which the publisher does not state.
- Units and measurement semantics for weather fields other than temperature and dew point.
- Comparable appliance channels, combined circuits, and household metadata definitions.
- The effect of conflicting timestamps and unequal coverage on particular comparisons.

These are limits on interpreting the data. Record a resolution only when supporting evidence exists. Maintain the distinction between power and energy, missing and zero values, and monitored and unmonitored appliances.

## Working rules

[CONVENTIONS.md](../CONVENTIONS.md) governs documentation, development, verification, and visualization. Team members share responsibility for interpreting findings and understanding the implementation. Use source attribution and follow the instructor's applicable academic-integrity requirements.
