# Dataset alternatives

REWD-P is the selected dataset for the DS-366 project. This document covers the five strongest alternatives and why household electricity and weather data won. The [REWD-P report](REWD_P_Dataset_and_Selection_Report.md) describes the selected collection.

LFS and the fire/air-quality combination were acquired and profiled. HIES, OONI, and PSL were assessed from their documentation and access routes only, and none was found unsuitable or inaccessible. The counts below come from the profiled inputs; their raw files and profiling code are not in this repository. Each alternative lost on this project's priorities, not on the quality of its data.

## Comparison overview

| Alternative | Question considered | Verification level | Main reason for choosing REWD-P instead |
|---|---|---|---|
| LFS 2024–25 | How does wage work coexist with unpaid household tasks and care? | Acquired and profiled | More demanding survey estimation and population definitions. |
| Punjab fires and Lahore PM2.5 | When do fire detections and pollution coincide or diverge? | Acquired fire files and one-monitor pollution pilot | Incomplete coverage and a heavier interpretation burden. |
| HIES | How much household spending goes to necessities? | Documentation reviewed | More unresolved expenditure definitions and module relationships. |
| OONI Pakistan | How does measured service reachability vary across networks and time? | Documentation reviewed | Greater networking and measurement expertise required. |
| Cricsheet PSL | How does match context relate to pressure, collapse, and recovery? | Documentation reviewed | Less demonstrated preparation depth and weaker originality. |

## 1. Labour Force Survey: wage work and household responsibilities

### Background and appeal

The [Pakistan Bureau of Statistics Labour Force Survey](https://www.pbs.gov.pk/labour-force-statistics/) includes demographic, education, employment, earnings, and activity information. The question considered was how participation in household tasks and care differs among clearly defined work and demographic groups.

This was the closest alternative to REWD-P. Household responsibilities are familiar to a local audience, and the survey separates whether people do an activity from how long participants spend on it. Social researchers and organizations studying work-family support would use the results.

### Evidence and limitations

The recorded profile contains **325,445 people, 167 variables, 53,974 households, and 3,759 sample blocks**. Work, care, and survey-design fields occur in the same person table. Four quarter codes provide temporal comparisons, but do not track the same people over time.

Correct interpretation depends on the [survey questionnaire](https://www.pbs.gov.pk/wp-content/uploads/2020/07/Questionnaire-of-LFS-2024-25-Final.pdf). Section 10 covers people aged 10 and over. The `S5C1` wage-work response does not capture every employment category, and a negative response does not mean unemployment. Activity hours are conditional on participation. Survey weights, eligibility, and response denominators therefore matter as much as the visible values.

### Why it was not selected

Defensible LFS estimates need survey-design knowledge that all three members would have to understand, and a broad group difference risks becoming the same comparison repeated in several charts. REWD-P links measurements, household comparisons, temporal detail, and aggregation more directly, and its preparation and visualization work can be explained through concrete examples of demand and peaks.

## 2. Punjab fire detections and Lahore air quality

### Background and appeal

This direction compared [NASA FIRMS detections](https://firms.modaps.eosdis.nasa.gov/country/) across the two Punjab regions with PM2.5 measured at the [StateAir/US Diplomatic Post Lahore station](https://explore.openaq.org/locations/8664). The question was when the two signals agree and when they diverge, which needed both geographic and temporal analysis.

### Evidence and limitations

The recorded 2023 profile kept 74,458 detections after the geographic, confidence, type, and local-calendar filters. The pollution series contained 6,931 valid hourly observations. Requiring at least 18 valid hours per day left 290 matched days, and complete wind data covered only 173 of them.

The [FIRMS definitions](https://firms.modaps.eosdis.nasa.gov/content/descriptions/FIRMS_VIIRS_Firehotspots.html) identify presumed vegetation-fire detections, not confirmed crop-residue burning or distinct fire events. One pollution station cannot describe all Lahore exposures. Seasonal gaps, atmospheric conditions, spatial choices, and repeated observations complicate the relationship. Correlation cannot establish a pollution share or national responsibility.

### Why it was not selected

The fire data allowed good maps and real integration work, but several of the limits above hit the central comparison at once, and explaining them would take much of the presentation. REWD-P's measurements answer its household-demand question more directly.

The size of the daily table did not decide it: the [project statement](../references/Project_Statement.pdf) permits aggregation, and the source fire records exceeded 10,000 rows. Nor did a modest association. The main constraint was how few days had both fire and pollution evidence.

## 3. HIES: household necessities and spending choices

### Background and appeal

The [Household Integrated Economic Survey](https://www.pbs.gov.pk/hies/) provides income and consumption information with supporting questionnaires, coding material, and survey reports. The question considered was which household groups spend the largest shares on food, housing, and energy, and how much remains for other expenditures.

The topic bears directly on living standards and household budgets, and would compare spending across groups while keeping distributions and household circumstances visible.

### Evidence and limitations

Official microdata routes and documentation were identified, but the relevant raw tables were not profiled. Exact analytical counts, module joins, variable completeness, and comparable expense definitions remained unverified.

Expenditure analysis also requires consistent reference periods, survey weights, and treatment of cash, in-kind, and imputed components. Observed spending does not by itself establish minimum needs or affordability. Comparing monetary values across waves introduces an additional price-basis question.

### Why it was not selected

HIES had not been profiled, unlike REWD-P, and much definition and linkage work remained before the comparison could even be assessed. A broad necessities-share story also risked being predictable without detailed household comparisons. REWD-P offered an equally familiar household theme with temporal detail already shown in its profile.

## 4. OONI Pakistan: measured digital reachability

### Background and appeal

[OONI](https://docs.ooni.org/data/) collects internet measurements from volunteer-operated probes. The Pakistan direction examined when selected services show reachability anomalies and whether those patterns differ across observed networks and periods. Network observers and digital-rights researchers would use the results.

### Evidence and limitations

Public archive access and Pakistan-specific observations were documented, but a defined Pakistan/date/test extract was not acquired or profiled. Its qualifying row count, comparable test coverage, and missingness were therefore unverified. OONI provides a bulk archive; its API is not intended for transfers of tens of thousands of measurements.

The [interpretation guide](https://ooni.org/support/interpreting-ooni-data/) distinguishes anomalies from confirmed interference and discusses false positives. Changes in probes, selected services, or test versions can affect apparent trends. Volunteer measurements are not representative user counts, and an unobserved period cannot be labelled uninterrupted access.

### Why it was not selected

OONI was original but needed networking and measurement expertise on top of the visualization work, and a network-by-service comparison misleads when measurement activity changes. REWD-P had already been profiled, and its observation units were easier for the team to explain.

## 5. Cricsheet PSL: match context and pressure

### Background and appeal

[Cricsheet](https://cricsheet.org/downloads/) provides ball-by-ball cricket data. The PSL direction examined how dot-ball pressure relates to collapse or recovery under different innings, targets, and match phases. The league is familiar locally, and the question is narrower than player leaderboards.

The [JSON format](https://cricsheet.org/format/json/) separates match information, innings, overs, and deliveries. Those observation levels support contextual analysis, provided that legal deliveries, extras, and match outcomes are defined consistently.

### Evidence and limitations

The archive route and schema were documented, but the delivery records were not independently counted or profiled. Published match totals cannot substitute for the number of genuine delivery observations when assessing the record requirement. The pressure-and-recovery comparison also lacked a verified count of comparable situations.

### Why it was not selected

PSL showed less need for real data preparation, and sports analysis is a familiar project type. Flattening structured JSON is useful wrangling but is not evidence of real-world data problems. In REWD-P, data quality, temporal reduction, household differences, and interpretation were already visibly linked.

## Selection rationale

REWD-P fit this project best: a familiar Pakistani household setting, demonstrated data preparation needs, fine temporal detail, and several connected analytical questions.
