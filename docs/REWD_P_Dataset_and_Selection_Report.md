# REWD-P: Dataset and Selection Report

**Project:** DS-366 Data Visualization, NUST SEECS  
**Dataset:** Residential Energy and Weather Data Pakistan (REWD-P)  
**Producer:** LUMS Energy Institute

## 1. Background and purpose

REWD-P combines electricity measurements from monitored Pakistani homes with household information and city-level weather. The producer describes one-minute smart-meter readings of whole-house use and selected appliances, with building and demographic metadata, collected to study residential electricity use in relation to weather. [S1-S2]

We studied how demand varies by hour, weather and household characteristics. We also measured how much detail hourly averages lose.

Two homes can have the same average demand even if one draws power steadily and the other in bursts. Household comparisons also depend on which periods and appliances were observed.

The presentation addresses electricity planners. Students and household-energy researchers can use the same comparisons to study residential demand. Results describe the monitored homes only; they do not establish national household behavior, actual bill savings, or the causal effect of temperature.

## 2. Evidence basis

The tables and figures in this report come from the recorded inventory and an earlier exploratory profile of the release. The [data setup](../data/DATA_ACCESS.md) verifies the pinned downloads and inventories archive members and workbook sheets. The [preprocessing release](REWD_P_Preprocessing.md) produces its own row-level audit under its cleaning rules. Where the publisher's description and the recorded inventory differ, this report gives both.

## 3. Dataset contents

### 3.1 Components and observation units

| Component | Recorded inventory | Observation unit and role |
|---|---|---|
| Electricity | 69 original CSV files containing 35,734,531 rows. Counting each byte-distinct file once leaves 59 homes and 30,707,062 rows. Individual files have 2–13 columns. | A household timestamp with whole-house and available channel readings; supports demand profiles and peak analysis. |
| Household metadata | One workbook with 59 rows and 46 columns, matching the electricity household IDs. | A household; provides identifiers, city linkage, and contextual housing information. |
| Weather | Six city files, together 74,736 rows and 11 columns. Each contains 12,456 unique consecutive hourly timestamps. | A city-hour; provides weather context for household time summaries. |

The 30,707,062 electricity rows are counted after removing duplicate files, not after full cleaning, so they include repeated household-minute keys. The initial profile counted 30,376,162 distinct household timestamps. Nine were 41 seconds past a minute boundary. Excluding them leaves [30,376,153 household-minute keys in v4](REWD_P_Preprocessing.md#full-v4-audit).

Each home has many electricity readings and one metadata record, and one city-hour weather record applies to every home in that city. All 59 household-city keys match the metadata.

### 3.2 Geographic coverage

| City | Recorded homes |
|---|---:|
| Lahore | 10 |
| Multan | 10 |
| Peshawar | 10 |
| Karachi | 10 |
| Islamabad | 10 |
| Skardu | 9 |
| **Total** | **59** |

LUMS advertises 60 households. The unique files and the metadata both contain 59, the count this project uses; the reason for the difference is unknown. [S1]

City comparisons describe these small groups of monitored homes and cannot rank the households of whole cities. Differences in housing, channel availability, season, and coverage may also affect a comparison.

### 3.3 Temporal coverage

| Component | Recorded coverage | Interpretation |
|---|---|---|
| Electricity | 16 July 2023–28 November 2024 | Combined archive range; individual homes have unequal coverage. Nominal resolution is one minute. |
| Weather | 1 July 2023 00:00–30 November 2024 23:00 | Hourly observations across 17 calendar months in each city file. |

The producer describes about 18 months of weather; the files cover 17 calendar months. [S1] An archive’s first and last timestamps do not mean every household is covered throughout.

The records span several seasons but are too short for long-term trends. Weather and changes in routine can coincide.

### 3.4 Variables and measurement meaning

| Variable type | Available concepts | Interpretation |
|---|---|---|
| Quantitative | Whole-house load, available appliance/circuit readings, and reported weather measurements | Magnitudes, distributions, variation, and relationships. |
| Categorical | Household ID, city, channel identity, and released housing categories | Group membership and measurement context. Household ID is an identifier, not a numeric scale. |
| Temporal | Household and weather timestamps | Time ordering, schedules, and temporal summaries. |
| Geographic context | City membership | Broad location context; this does not establish household coordinates. |

There are 96 distinct raw non-time column labels across the electricity files. Some homes record only time and whole-house load; others include selected appliances or combined circuits. An unmonitored appliance is unknown, not zero consumption. A combined circuit is not a separately measured appliance.

Whole-house load is recorded in kW. Power is a rate and energy an amount over an interval, so a mean kW value and a kWh total are different quantities; summing readings into energy requires knowing exactly what each reading measures. Some generation channels contain negative readings; the [analysis decisions](PROJECT_CONTEXT.md#what-a-minute-reading-measures) resolve their sign convention.

The metadata contains city and housing categories. The producer calls it building and demographic information but does not define the 46 fields, so do not assume a specific income, occupancy, or building attribute from that description. [S1]

The project catalogue lists temperature, pressure, humidity, dew, precipitation, wind direction, wind speed, solar radiation, solar energy, and UV index, without an exact column dictionary. The publisher does not state weather units or clock conventions; the project's [analysis decisions](PROJECT_CONTEXT.md#weather-units-and-clock-alignment) infer them from the released values. [S2]

## 4. Why REWD-P was selected

**Local relevance.** Electricity use and household routines are familiar to a Pakistani audience, and the readings come from real homes in six cities.

**Analytical depth.** The dataset combines time, weather, household context, and selected appliance readings, so it supports questions about timing, typical behavior, extremes, and differences between homes, beyond a single ranking or trend.

**Real preparation needs.** The data contain duplicate files, repeated timestamps, missing observations, and differing channel inventories. Each affects whether a comparison is valid, so the preparation work fixes real errors instead of planted ones.

**Reduction with a measurable cost.** Summarizing minute readings over time hides detail. Comparing the same periods at different resolutions shows how much that changes what demand and peaks look like.

**One subject, several views.** Time profiles, distributions, household comparisons, and detailed episodes each look at a different side of the same question.

**Understandable units.** The data volume is large, but the units are homes, timestamps, channels, and city weather. The [reduction benchmark](REWD_P_Reduction_Analysis.md#size-and-speed) measures the cost of loading and plotting one home at two resolutions.

### Alternatives considered

We profiled the first two alternatives. For the other three we reviewed documentation and access routes only. All five were usable; REWD-P fit the project better.

| Alternative | Question considered | Why we chose REWD-P instead |
|---|---|---|
| [Labour Force Survey 2024–25](https://www.pbs.gov.pk/labour-force-statistics/) (325,445 people) | How does wage work coexist with unpaid household tasks and care? | Sound estimates need survey weights and population definitions that all three of us would have had to master. |
| [Punjab fires](https://firms.modaps.eosdis.nasa.gov/country/) and [Lahore PM2.5](https://explore.openaq.org/locations/8664) (2023) | When do fire detections and pollution coincide? | Only 290 days had enough data from both, and one monitor cannot describe all of Lahore. |
| [Household Integrated Economic Survey](https://www.pbs.gov.pk/hies/) | How much household spending goes to necessities? | Expense definitions and links between survey modules were still unresolved. |
| [OONI Pakistan](https://docs.ooni.org/data/) | How does the reachability of online services vary across networks and time? | It needs networking expertise, and changes in volunteer measurement can look like trends. |
| [Cricsheet PSL](https://cricsheet.org/downloads/) | How does match context relate to pressure, collapse and recovery? | It showed less need for real data preparation, and sports analysis is a common project topic. |

## 5. Recorded exploratory findings

These early selection checks used different filters from v4. They are historical observations. For the presentation, use the [daily weather comparison](Report_Visualization_and_Ethics.md#23-weather-association) and the [matched peak analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides).

The initial hourly comparison kept an hour only when it had 60 nonmissing whole-house readings and no duplicated minute. 482,515 of 509,630 observed household-hours met that rule and matched a city-weather hour. This is coverage among observed hours, not a complete common calendar for every home. The match assumed that the timezone-naive electricity and weather files share one local clock, which matching keys alone does not confirm.

Comparing reported temperatures of at least 30 with those below 25, 56 of 59 homes had higher mean load in the warmer group, by a median of 0.423 kW within each home; every home had observations in both groups. The temperature unit remains unconfirmed, and the comparison mixes season and time of day, so it describes an association, not a heat effect.

In Lahore House 1, the TV-lounge AC channel averaged 0.420 kW during the highest 1% of whole-house minutes and 0.042 kW during the remaining minutes. This describes one monitored home, not appliance contribution in general.

That home’s highest minute was 3.901 kW and its highest qualifying hourly mean 2.655 kW. The two differ in resolution and in which hours qualify, so the gap is not all smoothing; measuring averaging loss alone needs the same minutes on both sides.

## 6. Data quality overview

The initial inventory counted ten duplicated files, 330,900 excess household-minute key rows, and 570,459 absent minute slots within household-specific observed spans. Of the excess key rows, 130,056 remain conflicting after exact repeats are removed. Raw whole-house readings included 685,975 missing values and 1,244,047 zeros.

The [v4 audit](REWD_P_Preprocessing.md#full-v4-audit) counts missing minute slots after excluding the nine off-boundary timestamps, giving 570,468 absent slots. It counts conflicts by minute after grouping source rows, giving 7,771 conflicting minutes. Use the v4 counts when explaining cleaning.

Each needs different handling: a missing observation must not become zero demand, a zero does not prove load shedding, and a conflicting reading needs evidence before it is resolved. Channel definitions, weather units, clock alignment, and unequal coverage also affect which comparisons are valid. The [preprocessing guide](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) gives the cleaning rules.

## 7. Fit with the course requirements

The [official project statement](../references/Project_Statement.pdf) requires at least 10,000 records and five variables spanning quantitative, categorical, and temporal types. REWD-P satisfies these at the connected-collection level. An isolated two-column meter file is not the full dataset. The statement permits aggregation and does not impose a separate 10,000-row minimum on every reduced chart table.

| Assessment criterion | Weight | Relevance to REWD-P |
|---|---:|---|
| Preparation and wrangling | 20% | Real measurement and coverage issues require justified treatment. |
| Data reduction | 15% | Temporal summaries create a clear usability-versus-detail trade-off. |
| Visualization variety and quality | 25% | The data support complementary temporal, distributional, and multivariate questions. |
| Analytical depth | 20% | Household differences and sensitivity are more informative than a broad pooled correlation. |
| Ethics and design | 10% | Household privacy, unequal coverage, and representativeness require explicit treatment. |
| Team collaboration and presentation | 10% | The observation units and comparisons are explainable across three members. |

The [portfolio](../figures/index.html) contains six main views, five interactive. The [technical report](../report/bijli-viz-report.pdf) has 20 pages. The [talk](Presentation_Outline.md) follows the instructor’s shorter 5–6 minute format documented in [project context](PROJECT_CONTEXT.md#requirements).

## 8. Scope and limitations

The sample is 59 monitored homes. Many readings per home add temporal detail but do not make the sample representative. City weather gives context; it does not describe indoor conditions or each home’s immediate surroundings.

The appliance channels do not add up to a full breakdown of each home's load. Season, schedules, household characteristics, and observation choices can confound weather relationships. The evidence does not support claims about tariff savings, outage detection, national demand, or cultural causes.

Detailed traces can expose household routines, so public outputs need anonymous IDs, only the detail a question needs, and source attribution. The producer describes the data as open-source but names no licence [S1][S2]; the project credits the source and does not re-host the original files ([design and ethics](Report_Visualization_and_Ethics.md#5-ethical-considerations)). Repository-wide evidence and implementation rules are in [CONVENTIONS.md](../CONVENTIONS.md).

## Sources

- **[S1]** [LUMS Energy Institute: REWD-P](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html). Producer description and links to the electricity archive, weather archive, and metadata workbook. Publisher headline counts are distinguished from the recorded inventory above.
- **[S2]** [FAIR Forward: Residential Energy and Weather Data](https://fair-forward.github.io/datasets/projects/ui_54-promoting_energy_conservation_and_market_analysis/). Project purpose and component descriptions.
- **[S3]** Nadeem, A., and Arshad, N. (2019). [PRECON: Pakistan Residential Electricity Consumption Dataset](https://doi.org/10.1145/3307772.3328317). *Proceedings of the Tenth ACM International Conference on Future Energy Systems (e-Energy '19)*, 6 pages ([PDF](https://web.lums.edu.pk/~eig/pdf/PRECON.pdf)). An earlier minute-level dataset from the same LUMS group: its senior author is the contact listed for REWD-P [S2], and REWD-P's metadata fields and the `Usage_kW` column name follow its survey and export format. The REWD-P pages do not cite it, and its homes were selected differently (owner-occupied, Lahore only, whereas REWD-P includes 8 rented homes in six cities). The project uses it as supporting evidence about the group's methods, not as documentation of REWD-P.
- [Project Statement](../references/Project_Statement.pdf). Official dataset requirements, deliverables, and assessment rubric.
