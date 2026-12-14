# REWD-P: Dataset and Selection Report

**Project:** DS-366 Data Visualization, NUST SEECS  
**Dataset:** Residential Energy and Weather Data Pakistan (REWD-P)  
**Producer:** LUMS Energy Institute

## 1. Background and purpose

REWD-P combines electricity measurements from monitored Pakistani homes with household information and city-level weather. The producer describes smart-meter readings at one-minute intervals for whole-house usage and selected appliances, alongside building and demographic metadata. The collection was developed to study residential electricity patterns in relation to weather. [S1-S2]

The project focuses on a practical question: **how do weather, daily schedules, household differences, and available appliance measurements relate to electricity demand and peaks?** A related question concerns representation: what information is retained or lost when minute readings are summarized?

A single average can conceal different patterns. Similar average demand may arise from sustained use in one home and short peaks in another. Household comparisons also depend on which periods and appliances were observed. These distinctions give the project an understandable subject and enough depth for meaningful visual analysis.

The intended audience includes students, household-energy researchers, and people interested in residential energy efficiency. The scope is the monitored homes. It does not establish national household behavior, actual bill savings, or the causal effect of temperature.

## 2. Evidence basis

The tables and numerical examples summarize the reviewed release's recorded inventory and exploratory measurements. The [data setup](../data/DATA_ACCESS.md) verifies the pinned downloads and inventories archive members and workbook sheets. The [preprocessing release](REWD_P_Preprocessing.md) produces a separate row-level audit under its documented cleaning rules. The exploratory findings in this report come from the earlier profile.

Publisher descriptions and recorded inventory are distinguished where they differ. Questions and interpretation limits are stated separately from measured results. This report describes the dataset and the selection rationale; it is not a preprocessing specification or a completed analytical application.

## 3. Dataset contents

### 3.1 Components and observation units

REWD-P is a collection of related files rather than a uniform table.

| Component | Recorded inventory | Observation unit and role |
|---|---|---|
| Electricity | 69 original CSV files containing 35,734,531 rows. Counting each byte-distinct file once leaves 59 homes and 30,707,062 rows. Individual files have 2–13 columns. | A household timestamp with whole-house and available channel readings; supports demand profiles and peak analysis. |
| Household metadata | One workbook with 59 rows and 46 columns, matching the electricity household IDs. | A household; provides identifiers, city linkage, and contextual housing information. |
| Weather | Six city files, together 74,736 rows and 11 columns. Each contains 12,456 unique consecutive hourly timestamps. | A city-hour; provides weather context for household time summaries. |

The 30,707,062 electricity rows are counted **after duplicate-file reconciliation**, not after complete data cleaning. They include repeated household-minute keys. The recorded number of distinct household-minute keys is 30,376,162.

Many electricity observations belong to one home. One metadata record describes that home, while one city-hour weather record can supply context for several homes. All 59 household-city keys match the metadata. This structure supports linked analysis without treating every electricity reading as a different household.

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

LUMS advertises 60 households. The reviewed unique-file inventory and metadata both contain 59, which is the count used for this project. The reason for the difference is unresolved. [S1]

City comparisons describe these small groups of monitored homes. They cannot rank all households in the corresponding cities. Differences in housing, channel availability, seasons, and observation coverage may also affect the comparison.

### 3.3 Temporal coverage

| Component | Recorded coverage | Interpretation |
|---|---|---|
| Electricity | 16 July 2023–28 November 2024 | Combined archive range; individual homes have unequal coverage. Nominal resolution is one minute. |
| Weather | 1 July 2023 00:00–30 November 2024 23:00 | Hourly observations across 17 calendar months in each city file. |

The producer describes approximately 18 months of weather; the observed dates cover 17 calendar months. An archive’s first and last timestamps do not establish complete coverage for every household. [S1]

This period supports daily schedules and comparisons across observed seasons. It does not establish a long-run national energy trend. Calendar-based explanations require sufficient comparable observations and appropriate separation from weather and seasonal effects.

### 3.4 Variables and measurement meaning

| Variable type | Available concepts | Interpretation |
|---|---|---|
| Quantitative | Whole-house load, available appliance/circuit readings, and reported weather measurements | Magnitudes, distributions, variation, and relationships. |
| Categorical | Household ID, city, channel identity, and released housing categories | Group membership and measurement context. Household ID is an identifier, not a numeric scale. |
| Temporal | Household and weather timestamps | Time ordering, schedules, and temporal summaries. |
| Geographic context | City membership | Broad location context; this does not establish household coordinates. |

There are 96 distinct raw non-time column labels across the electricity files. Some homes record only time and whole-house load; others include selected appliances or combined circuits. An unmonitored appliance is unknown, not zero consumption. A combined circuit cannot automatically be interpreted as a separately measured appliance.

Recorded whole-house load is expressed in kW. Power is a rate, whereas energy is an amount used over an interval; a mean kW value and a kWh total are different quantities. Exact measurement semantics are necessary before integration or summation. Some generation channels contain negative readings; the [analysis decisions](PROJECT_CONTEXT.md#what-a-minute-reading-measures) resolve their sign convention.

The metadata inventory confirms city and housing categories. The producer describes building and demographic information, but the complete definitions of the 46 fields are not established in this report. No specific income, occupancy, or building attribute should be assumed from that broad description. [S1]

The project catalogue describes temperature, pressure, humidity, dew, precipitation, wind direction, wind speed, solar radiation, solar energy, and UV index. These are documented concepts, not an exact released-column dictionary. The publisher does not state weather units or clock conventions; the project's [analysis decisions](PROJECT_CONTEXT.md#weather-units-and-clock-alignment) infer them from the released values. [S2]

## 4. Why REWD-P was selected

**Local relevance.** Electricity use and household routines are familiar subjects for a Pakistani audience. The measurements come from actual homes across six cities, while the focus on monitored households keeps the scope concrete.

**Substantial analytical depth.** The dataset combines time, weather, household context, and selected appliance readings. It supports questions about timing, typical behavior, extremes, and differences between homes rather than a single ranking or trend.

**Real preparation needs.** Duplicate files, repeated timestamps, missing observations, and differing channel inventories have been observed. These issues matter to the validity of comparisons and provide authentic preparation work without manufacturing errors.

**Meaningful reduction.** Minute-level readings contain detail that temporal summaries can obscure. Comparing equivalent periods at different resolutions connects data reduction directly to the interpretation of demand and peaks.

**A coherent visual subject.** Time profiles, distributions, household comparisons, and detailed episodes examine different aspects of the same problem. This offers variety while keeping a recognizable central question.

**Manageable conceptual scope.** The data volume is substantial, but the units are understandable: homes, timestamps, channels, and city weather. The recorded hourly analysis demonstrates a workable linked subset. No runtime, memory, or application-performance benchmark is claimed.

REWD-P offered the strongest overall balance of these qualities for this project. The [alternative-dataset record](Unselected_Datasets_Legacy.md) explains the trade-offs for the five unselected directions. The rationale does not depend on claiming that those alternatives were unusable.

## 5. Recorded exploratory findings

An hourly comparison retained an hour only when it contained 60 nonmissing whole-house readings and no duplicated minute. **482,515 of 509,630 observed household-hours** met that rule and matched a city-weather hour. This is coverage among observed hours, not a common complete calendar for every home. The matching assumed that the timezone-naive electricity and weather sources used the same local clock; matching keys does not independently confirm physical alignment.

Comparing reported temperatures of at least 30 with those below 25, **56 of 59 homes** had higher mean load in the higher-temperature group. The median within-house difference was **0.423 kW**, and all homes had observations in both groups. The temperature unit remains unconfirmed, and the comparison mixes season and time of day. It therefore describes an association rather than a causal heat effect.

In Lahore House 1, the TV-lounge AC channel averaged **0.420 kW** during the highest 1% of whole-house minutes and **0.042 kW** during the remaining minutes. This is an appliance-associated pattern in one monitored home, not a general estimate of appliance contribution.

That home’s minute maximum was **3.901 kW**, compared with a maximum qualifying hourly mean of **2.655 kW**. The comparison changes both resolution and completeness eligibility. An isolated measure of averaging loss requires identical retained time support; the whole contrast cannot be attributed to smoothing alone.

These findings motivate questions about comparable weather conditions, household variation, and peak episodes. They do not establish a completed project narrative.

## 6. Data quality overview

The recorded inventory contains ten duplicated files, **330,900 excess household-minute key rows**, and **570,459 absent minute slots** within household-specific observed spans. Of the excess key rows, **130,056** remain conflicting after exact repeats are removed. Whole-house readings include **685,975 missing values** and **1,244,047 zeros**.

These are different conditions. Missing observations must not silently become zero demand; zeros do not prove load shedding; and conflicting readings require evidence-based interpretation. Channel definitions, weather units, clock alignment, and unequal coverage also affect valid comparisons. Detailed transformation rules are outside this report.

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

The required six high-quality visualizations, including two interactive views, are assessment requirements rather than implemented repository features. The same distinction applies to the final 15–20-page technical report and 12–15-minute presentation. The [course outline](../references/Course_Outline_DS366.docx) supplies the related learning context.

## 8. Scope and limitations

The sample contains 59 monitored homes, not millions of independent households. Repeated readings provide temporal detail but do not establish population representativeness. City weather is contextual information and does not necessarily describe indoor conditions or each home’s exact local environment.

The available channels do not provide a complete appliance decomposition. Weather relationships can be confounded by season, schedules, household characteristics, and observation choices. Actual tariff savings, outage detection, national demand estimates, and causal cultural explanations exceed the established evidence.

Detailed traces can expose household routines. Public outputs require appropriate anonymization, necessary rather than excessive detail, and source attribution. The producer describes the data as open-source but names no licence [S1][S2]; the project credits the source and does not re-host the original files ([design and ethics](Report_Visualization_and_Ethics.md#5-ethical-considerations)). Repository-wide evidence and implementation rules are in [CONVENTIONS.md](../CONVENTIONS.md).

## Sources

- **[S1]** [LUMS Energy Institute: REWD-P](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html). Producer description and links to the electricity archive, weather archive, and metadata workbook. Publisher headline counts are distinguished from the recorded inventory above.
- **[S2]** [FAIR Forward: Residential Energy and Weather Data](https://fair-forward.github.io/datasets/projects/ui_54-promoting_energy_conservation_and_market_analysis/). Project purpose and component descriptions.
- **[S3]** Nadeem, A., and Arshad, N. (2019). [PRECON: Pakistan Residential Electricity Consumption Dataset](https://doi.org/10.1145/3307772.3328317). *Proceedings of the Tenth ACM International Conference on Future Energy Systems (e-Energy '19)*, 6 pages ([PDF](https://web.lums.edu.pk/~eig/pdf/PRECON.pdf)). An earlier minute-level dataset from the same LUMS group: its senior author is the contact listed for REWD-P [S2], and REWD-P's metadata fields and the `Usage_kW` column name follow its survey and export format. The REWD-P pages do not cite it, and its homes were selected differently (owner-occupied, Lahore only, whereas REWD-P includes 8 rented homes in six cities). The project uses it as supporting evidence about the group's methods, not as documentation of REWD-P.
- [Project Statement](../references/Project_Statement.pdf). Official dataset requirements, deliverables, and assessment rubric.
- [Course Outline DS-366](../references/Course_Outline_DS366.docx). Course content and learning context.
