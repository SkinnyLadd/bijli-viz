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

The repository contains documentation, recorded dataset findings, official course references, and commands to acquire and preprocess the pinned REWD-P release. The raw files, inventory, and cleaned Parquet tables live in the local data directory. [Data access](../data/DATA_ACCESS.md) documents acquisition and verification.

## Analysis decisions

These decisions apply to the v1 release. Run `uv run --locked python -m scripts.check_measurement_definitions` after preprocessing to reproduce the evidence.

### Long zero-load runs

Household comparisons, city comparisons, daily load profiles, and the weather association view exclude eligible household-hours whose `zero_run_minutes` is at least 1,440 (24 hours). Zero runs shorter than 24 hours remain, because they may record supply interruptions within ordinary occupancy. Excluded hours stay in the cleaned tables and in the coverage view. The data cannot distinguish vacancy, meter faults, and long supply interruptions, so the report calls these periods extended zero-load periods and does not attribute a cause.

The cutoff excludes 9,546 of 482,525 eligible hours (1.98%) across 16 households. The largest shares are H050 (25.7%) and H001 (16.7%). Among city means of household mean load, Peshawar changes most, from 0.641 to 0.702 kW. Skardu changes from 0.361 to 0.365 kW, so the low Skardu demand is not explained by long zero runs.

### Weather units and clock alignment

Treat `temperature` and `dew` as degrees Celsius. City ranges run from −11.0 (Skardu) to 48.0 (Multan), monthly means follow each city's seasonal cycle, and dew point exceeds temperature in under 0.01% of rows. The publisher does not state the units; the report presents them as inferred from these values.

Treat weather and electricity timestamps as Pakistan Standard Time (UTC+5, no daylight saving) on the same recorded clock, and join them on `city` and `hour_start`. Mean solar radiation peaks at recorded hours 12 to 13 in every city, which matches local solar noon rather than UTC. The steepest evening rise in household load moves from 17:00 in November and December to 19:00 in April, following sunset.

Compare weather and electricity with daily aggregates. Daily values summarize each household-day and tolerate a residual clock offset of an hour or two.

## Unresolved measurement definitions

- Units and measurement semantics for weather fields other than temperature and dew point.
- Comparable appliance channels, combined circuits, and household metadata definitions.
- The effect of conflicting timestamps and unequal coverage on particular comparisons.
- Whether the reduction comparison applies the 24-hour zero-run exclusion.

These are limits on interpreting the data. Record a resolution only when supporting evidence exists. Maintain the distinction between power and energy, missing and zero values, and monitored and unmonitored appliances.

## Working rules

[CONVENTIONS.md](../CONVENTIONS.md) governs documentation, development, verification, and visualization. Team members share responsibility for interpreting findings and understanding the implementation. Use source attribution and follow the instructor's applicable academic-integrity requirements.
