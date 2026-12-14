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
| Assessed outputs | A 15–20-page technical report and a presentation. The statement sets 12–15 minutes; the instructor has since limited it to 5–6 core slides and 5–6 minutes of speaking. |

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

The repository contains documentation, recorded dataset findings, official course references, and commands to acquire and preprocess the pinned REWD-P release, the [data reduction analysis](REWD_P_Reduction_Analysis.md) and [coverage view](REWD_P_Preprocessing.md#coverage) with their figures, zero-run tags from `scripts/classify_zero_runs.py`, shared analysis rules in `scripts/analysis_common.py`, and a [visualization handoff](Visualization_Handoff.md). The raw files, inventory, and cleaned Parquet tables live in the local data directory. [Data access](../data/DATA_ACCESS.md) documents acquisition and verification.

## Analysis decisions

These decisions apply to the v4 release. Run `uv run --locked python -m scripts.check_measurement_definitions` after preprocessing to reproduce the evidence.

### Zero readings and outages

A whole-house reading of 0 can mean several different things. The sub-circuit channels in the raw files (dropped from the release) tell most of them apart, and preprocessing records the state of each minute's sub-circuits in `circuit_state`:

| Kind | Sub-circuits | Minutes | Treated as |
|---|---|---:|---|
| Blank | every one empty | 427,291 | missing: quality `no_read`, load null |
| Flat | every one exactly 0 | 525,247 | a valid 0: the meter ran and no current flowed |
| Unverifiable | none recorded (H001, H030) | 250,656 | a valid 0, cause unknown |
| Mixed | some show load | 6,912 | a valid 0, cause unknown |

A blank zero is a reading that was never taken but was written as 0. Whatever caused it, the household's consumption in that minute is unknown, so v2 stores it as missing. The rule removed the 71-day run in H050 that v1 treated as zero load.

**Outages in the study period.** Supply interruptions were frequent. NEPRA's [distribution performance report for FY2024-25](https://nepra.org.pk/M&E/PER/Distribution/2026/PER%202024-25%20Distribution%20Companies.pdf) gives these figures for FY2023-24 (July 2023 to June 2024), against targets of 13 interruptions and 14 minutes per consumer per year:

| City (utility) | Interruptions per consumer per year (SAIFI) | Outage minutes per consumer per year (SAIDI) | Reported load shedding, hours per day |
|---|---:|---:|---:|
| Islamabad (IESCO) | 16.33 | 915 | 2.5 |
| Lahore (LESCO) | 28.19 | 3,179 | 0.5 |
| Multan (MEPCO) | 31.57 | 3,727 | 0.7 |
| Peshawar (PESCO) | 180.59 | 13,744 | 11 |
| Karachi (K-Electric) | 71.31 | 4,169 | 8.52 |

Load shedding follows feeder losses, and low-loss feeders are exempt, so a household's experience depends on its feeder. Skardu is supplied by Gilgit-Baltistan's own utility, which NEPRA does not cover; residents reported up to 22 hours of load shedding a day in winter, when the hydropower plants freeze, and 18–20 hours in summer ([Dawn](https://www.dawn.com/news/1838539)). The same LUMS group's PRECON paper ([Nadeem and Arshad, 2019](https://doi.org/10.1145/3307772.3328317), section 3) notes that its meters lose power during an outage. A meter that switches off produces no reading, so an outage can appear as either a blank or a flat zero.

**Tags.** `scripts/classify_zero_runs.py` groups consecutive minutes of the same kind into runs and tags each run where the data support a cause:

- **Likely supply cut:** a flat run of at least 15 minutes that starts within 2 minutes of another home's such run in the same city. Homes on one supply line lose power together.
- **Likely outage:** a blank run of at least 15 minutes that starts with another home's in the same city.
- **Likely collection gap:** a blank run that starts with a home's in another city, which a local power cut cannot explain.
- **No-read** (other blanks) and **zero, cause unknown** (the rest) carry no cause.

Each rule is checked against chance by moving the other homes' runs 3 and 6 hours either way. For flat runs of 15 minutes or more, 7.1% start with a same-city neighbour against 1.4% by chance, and the share beyond chance rises with run length (80% at 15 minutes, 87% at 30, 100% at 60). Flat runs do not coincide across cities beyond chance. Blank runs coincide within a city rarely (0.6% of runs) but almost never by chance, and across cities at 15.2% against 5.8%. Rain is not used as evidence. Karachi's blank runs of 15 minutes to a day start in a rainy hour 4.9 times as often as its hours are rainy, but 389 of its 391 such runs come from one home, H018, and 388 of them fill hours whose readings were all stamped at minute 00, from 31 July to 17 August 2024 during the monsoon (see the [cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules)). None of the other 3 runs starts in a rainy hour. Lahore's ratio is 1.3, and all 397 of its runs come from H026.

| Kind | Tag | Runs | Minutes |
|---|---|---:|---:|
| Blank | likely outage | 5 | 70,774 |
| Blank | likely collection gap | 126 | 27,220 |
| Blank | no-read | 2,117 | 329,297 |
| Flat | likely supply cut | 174 | 121,997 |
| Flat | zero, cause unknown | 74,296 | 403,250 |
| Mixed and unverifiable | zero, cause unknown | 13,570 | 257,568 |

Skardu holds 482,321 of the 525,247 flat minutes. They follow the documented winter crisis, peaking in February 2024 (89,450 minutes) and falling below 3,000 a month from August 2024. They are not linked to rain (7.3% of runs start in a rainy hour against 7.6% of hours). Three Skardu homes appear to share a supply line: 88% of H053's flat runs of 15 minutes or more start within 2 minutes of one of H055's, and 33% of H057's do, against 0% when shifted by 3 hours. Outside Skardu, flat zeros are rare, so most outages there most likely appear as blanks (meter off) rather than as zero load.

Hours with no minute rows at all are a separate case. The one long gap shared across cities, 6 to 9 November 2023, removed readings from six homes in Islamabad, Lahore, and Peshawar at once (64 Islamabad hours shared by two or more homes against 1.3 expected by chance), which points to data collection rather than supply. `scripts/check_minute_readings.py` prints these figures.

**Decision.** Likely supply-cut zeros stay as zero in comparisons, because they record electricity the home actually used. Comparisons state each home's share of recorded minutes inside likely supply cuts, which `supply_cut_share` in `scripts/analysis_common.py` returns. The share is under 1% in every home except H055 (13.8%), H053 (12.8%), and H043 (2.2%). If a view needs demand while power was available, `data/processed/zero_runs/supply_cut_hours.parquet` lists the tagged minutes in each household-hour, and dropping hours with any likely supply-cut minutes gives that table without further inference. Tags are evidence-based labels, not confirmed causes, and the report calls them "likely".

### Long zero-load runs

Household comparisons, city comparisons, daily load profiles, and the weather association view exclude eligible household-hours whose `zero_run_minutes` is at least 1,440 (24 hours). Zero runs shorter than 24 hours remain, because they may record supply interruptions within ordinary occupancy. Excluded hours stay in the cleaned tables and in the coverage view. No-reads end a zero run, so the remaining long runs are flat, near-zero, or unverifiable zeros; the data cannot distinguish vacancy, meter faults, and long supply interruptions among them, so the report calls these periods extended zero-load periods and does not attribute a cause.

**Near-zero readings.** A zero run counts every valid reading at or below 0.5 W (0.0005 kW), not only exact zeros. Readings are whole joules per minute, and 1 J/min (0.0167 W) is the meter's smallest step above zero; 404,005 readings sit on that step, and positive readings rise smoothly from there with no natural gap. Before this rule, a long spell of 0 kW broken every few minutes by a 1 J reading did not count as a zero run: H053 kept multi-day spells at about 0.02 W and ranked as the lowest-demand home. 0.5 W is the European Union's limit for a single modern appliance in standby or off mode since 2013 ([European Commission](https://energy-efficient-products.ec.europa.eu/product-list/standby-networked-standby-and-mode_ar)), so a whole house at or below it has nothing measurable drawing power. The choice was tested against other cutoffs by counting the calendar days touched by a run of 24 hours or more:

| Cutoff | Skardu | Other cities |
|---|---:|---:|
| Exact 0 | 104 | 83 |
| 1 J/min | 176 | 83 |
| 0.25 W | 574 | 134 |
| 0.5 W (used) | 662 | 137 |
| 1 W | 732 | 140 |
| 5 W | 809 | 142 |

Outside Skardu the count barely changes between 0.25 W and 5 W, so the rule picks out the same spells whatever the exact cutoff. In Skardu it keeps rising with the cutoff, because some homes (H051, H057) run for days at a few watts, which may be real small loads; 0.5 W is the lowest cutoff at which the other cities settle, and it keeps those uncertain Skardu days. `scripts/check_minute_readings.py` prints this table. The [zero-run tags](#zero-readings-and-outages) still use exact zeros, because they rely on the sub-circuits all reading exactly 0.

The cutoff excludes 16,323 of 474,388 eligible hours (3.44%) across 17 households. The largest shares are in Skardu: H053 (65.8%), H051 (31.9%), H058 (22.9%), H055 (20.1%), and H052 (19.1%); outside Skardu, H001 (16.7%). Among city means of household mean load, Skardu changes most, from 0.362 to 0.416 kW, and stays the lowest city: the low Skardu demand is partly long near-zero spells, but not only that.

### What a minute reading measures

Each whole-house `load_kw` value is the average power over its minute, not an instantaneous sample. Three checks in `scripts/check_minute_readings.py` support this:

- **Whole joules:** in 53 of 59 source files, over 95% of sampled readings multiplied by 60,000 lie within 0.02 of a whole number, so each reading is a whole number of joules used in the minute divided by 60 seconds (0.596266667 kW is 35,776 J ÷ 60 s). Values chosen at random would pass about 4% of the time; the other six files pass 18–95% of the time.
- **Switch-offs:** when an air-conditioner circuit stops, a median 83% of switch-offs across 26 circuits pass through one minute at a partial value. An instantaneous sample would drop straight to zero.
- **Partial values are evenly spread:** those partial values are spread evenly between zero and running power (quartiles 0.23, 0.45, and 0.67 of running power, against 0.23, 0.45, and 0.68 for an even spread), as expected when a switch falls at a random second of the minute.

The publisher does not name the meters. The same LUMS group's earlier PRECON dataset ([Nadeem and Arshad, 2019](https://doi.org/10.1145/3307772.3328317), sections 3 and 4; [S3 in the dataset report](REWD_P_Dataset_and_Selection_Report.md#sources)) used eGauge meters with current clamps on the main breaker and selected sub-circuits, and named its whole-house column `Usage_kW`, one of the three names in REWD-P. Those meters store up to a year of one-minute data on board, so a lost internet connection alone did not lose readings. eGauge exports report average power over each interval ([eGauge export guide](https://kb.egauge.net/books/eguard-portfolio-manager/page/mass-csv-export)). REWD-P's equipment is therefore consistent with eGauge but not confirmed. The PRECON paper also notes that its meters lose power during outages and do not record appliances running on a UPS, but do record UPS batteries recharging afterwards; if REWD-P works the same way, loads during outages are missing from the data. 26 of the 58 REWD-P households with metadata report a UPS, so in those homes recorded load can understate use during an outage and overstate it while the batteries recharge. See [zero readings and outages](#zero-readings-and-outages).

`Usage` is total consumption, not grid import. H028 and H029 have a solar generation channel, recorded as negative power up to 7.0 and 8.7 kW and not included in the release. In H028, `Usage` equals the sum of its circuits whether or not the panels are generating; in H029 the median difference stays within 0.05 kW. Neither reads zero while generating. No reading in any home is negative.

Consequences for the analysis: a "minute peak" is the highest one-minute average, so instantaneous peaks, such as a compressor starting, are higher still and the [reduction analysis](REWD_P_Reduction_Analysis.md) understates what averaging hides. Minute timestamps are taken to mark the start of each minute; the export convention is not documented.

### Weather source

The weather files are outdoor, city-level observations: one file per city, with wind speed (up to 111 km/h), wind direction, precipitation, solar radiation, and UV index, which indoor sensors do not record. Pressure is reduced to sea level (city medians 1,006–1,012 hPa), so it carries no altitude information. The [LUMS dataset page](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html) does not name the provider or collection method. The ten released fields match the hourly elements of [Visual Crossing's weather data](https://www.visualcrossing.com/resources/documentation/weather-data/weather-data-documentation/), and `solar_energy` equals `solar_radiation` × 3,600 / 10⁶ (W/m² over one hour expressed in MJ/m²), as its [unit definitions](https://www.visualcrossing.com/resources/documentation/weather-api/unit-groups-and-measurement-units/) describe. The data are consistent with that provider, but the publisher has not confirmed it.

### Weather units and clock alignment

The project uses degrees Celsius for `temperature` and `dew`, and Pakistan Standard Time (UTC+5, no daylight saving) for both weather and electricity timestamps. The publisher states neither; both are inferred from the released values.

- **Units:** city ranges run from −11.0 (Skardu) to 48.0 (Multan), monthly means follow each city's seasonal cycle, and dew point exceeds temperature in under 0.01% of rows.
- **Weather clock:** mean solar radiation peaks at recorded hour 13 in Islamabad, Karachi, Multan, and Peshawar and at hour 12 in Lahore and Skardu. Local solar noon falls near 12:00–12:30 PKT, whereas a UTC clock would place the peak near 07:00.
- **Electricity clock:** the steepest evening rise in household load comes at 17:00 in November and December, 18:00 from January to March, and 19:00 in April, tracking sunset. From May to October it comes at 20:00–22:00, consistent with night-time cooling rather than sunset. A UTC clock would place the winter rise near midday. In Ramadan, load rises at 03:00–05:00, before the dawn meal ([daily timing](Daily_Timing_Analysis.md#ramadan)), where a UTC clock would place it near midnight.

Weather hour labels most likely mark the end of each interval. Visual Crossing defines hourly solar radiation as the average over the preceding hour, so the hour labelled 13 covers 12:00–13:00, which contains solar noon in four of the six cities. The release column `hour_start` keeps the recorded label. Do not rely on hour-level alignment between weather and electricity.

### Daily weather comparison

The weather association view compares household-days with city-days. A household-day is used when at least 20 of its 24 hours are eligible and not excluded by the zero-run cutoff. Its daily load is the mean `mean_load_kw` of those hours. Daily weather is the mean of the city's hourly values for the same date. The rule keeps 18,781 of 21,500 household-days (87.4%) and all 59 households.

### Skardu weather

The weather association view excludes Skardu. Its weather file does not match observations for Skardu town. For January 2024 the file gives a mean daily minimum of −1.2 °C and a mean daily maximum of 15.7 °C. The Pakistan Meteorological Department reported Skardu as the coolest station that month, with a mean monthly minimum of −7.8 °C ([PMD monthly climate summary, January 2024](https://cdpc.pmd.gov.pk/Pakistan_Monthly_Climate_Summary_Jan_2024.pdf); the document was unavailable when checked, and the figure comes from its indexed text). We also reviewed published January climate averages for Skardu; these are likewise far below the file's values, for example a mean maximum of about 3 °C over 1961–2009 ([Climates to Travel](https://climatestotravel.com/climate/pakistan/skardu)). The file also records 1,467 mm of precipitation from December 2023 to November 2024, close to Islamabad's 1,444 mm. The location the values represent is unknown. Skardu electricity remains in every other view. Without Skardu, the weather view uses 16,357 household-days across 50 households.

### Uneven coverage

Household and city comparisons keep every household and show each one's coverage beside the comparison. Households were monitored over different periods: most from 1 November 2023 to 30 October 2024, most Skardu homes from July 2023 to July 2024. Comparing whole periods would mix seasons into city differences, so comparisons across cities or households match calendar months. Households with under half their monitored days usable (H005, H025, H027, and H053) are marked as low-coverage rather than dropped. The [coverage view](REWD_P_Preprocessing.md#coverage) gives the counts.

The evidence for this choice compares city means of daily load under three options. Dropping the four low-coverage homes moves only Islamabad (0.616 to 0.633 kW), Lahore (1.029 to 1.098 kW), and Skardu (0.409 to 0.426 kW). Restricting every home to November 2023 to June 2024 lowers every city by 6–22% and keeps 12,213 of 18,781 usable days, because it removes most of summer. The difference between periods is larger than the difference made by the four homes.

## Unresolved measurement definitions

- The REWD-P meter model and setup, and whether a minute's timestamp marks its start or end.
- Which blank and flat zeros are outages: the [zero-run tags](#zero-readings-and-outages) are likely causes, not confirmed ones.
- The weather provider and station selection, which the publisher does not state.
- Units and measurement semantics for weather fields other than temperature and dew point.
- Comparable appliance channels and combined circuits. Household metadata definitions are not published for REWD-P; the PRECON survey defines the same fields (see [household metadata](REWD_P_Preprocessing.md#household-metadata)).
- The effect of conflicting timestamps and unequal coverage on particular comparisons.

These are limits on interpreting the data. Record a resolution only when supporting evidence exists. Maintain the distinction between power and energy, missing and zero values, and monitored and unmonitored appliances.

## Working rules

[CONVENTIONS.md](../CONVENTIONS.md) governs documentation, development, verification, and visualization. Team members share responsibility for interpreting findings and understanding the implementation. Use source attribution and follow the instructor's applicable academic-integrity requirements.
