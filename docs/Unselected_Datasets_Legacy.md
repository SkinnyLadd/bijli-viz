# Dataset alternatives

REWD-P is the selected dataset for the DS-366 project. This document explains the five strongest alternatives considered and the trade-offs behind choosing household electricity and weather data. The [REWD-P report](REWD_P_Dataset_and_Selection_Report.md) describes the selected collection in detail.

The alternatives reached different levels of verification. LFS and the fire/air-quality combination were acquired and profiled. HIES, OONI, and PSL were assessed through source documentation and access routes. The recorded counts below summarize the profiled inputs; their raw files and executable profiling code are not included in this repository. Documentation-only candidates were not proven unsuitable or inaccessible.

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

This was the closest alternative to REWD-P. Household responsibilities are culturally relatable, and the distinction between participation in an activity and time spent by participants offers a useful analytical story. Social researchers and organizations studying work-family support are recognizable audiences.

### Evidence and limitations

The recorded profile contains **325,445 people, 167 variables, 53,974 households, and 3,759 sample blocks**. Work, care, and survey-design fields occur in the same person table. Four quarter codes provide temporal comparisons, but do not track the same people over time.

Correct interpretation depends on the [survey questionnaire](https://www.pbs.gov.pk/wp-content/uploads/2020/07/Questionnaire-of-LFS-2024-25-Final.pdf). Section 10 covers people aged 10 and over. The `S5C1` wage-work response does not capture every employment category, and a negative response does not mean unemployment. Activity hours are conditional on participation. Survey weights, eligibility, and response denominators therefore matter as much as the visible values.

### Why it was not selected

LFS offered a strong social narrative, but defensible estimates require survey-design knowledge that all three members must understand. A broad group difference also risks becoming the same comparison repeated in several charts. REWD-P provides a more direct connection between measurements, household comparisons, temporal detail, and aggregation. Its preparation and visualization work can be explained through concrete examples of demand and peaks.

## 2. Punjab fire detections and Lahore air quality

### Background and appeal

This direction compared [NASA FIRMS detections](https://firms.modaps.eosdis.nasa.gov/country/) across the two Punjab regions with PM2.5 measured at the [StateAir/US Diplomatic Post Lahore station](https://explore.openaq.org/locations/8664). The question concerned when the two signals agree and when they diverge. It combined local environmental relevance with geographic and temporal analysis.

### Evidence and limitations

The recorded 2023 profile retained **74,458 detections** after the selected geographic, confidence, type, and local-calendar filters. The pollution series contained **6,931 valid hourly observations**. A rule requiring at least 18 valid hours per day produced **290 matched daily observations**; complete wind-day overlap covered only **173** of those days.

The [FIRMS definitions](https://firms.modaps.eosdis.nasa.gov/content/descriptions/FIRMS_VIIRS_Firehotspots.html) identify presumed vegetation-fire detections, not confirmed crop-residue burning or distinct fire events. One pollution station cannot describe all Lahore exposures. Seasonal gaps, atmospheric conditions, spatial choices, and repeated observations complicate the relationship. Correlation cannot establish a pollution share or national responsibility.

### Why it was not selected

This candidate offered strong maps and authentic integration work, but several limitations affected the central comparison simultaneously. Explaining them clearly would take a substantial portion of the presentation. REWD-P has a more direct relationship between its measured quantities and the household-demand question.

The fire project was not rejected simply because an association was modest or the daily table had fewer than 10,000 rows. The [project statement](../references/Project_Statement.pdf) permits aggregation; the source fire records exceeded the threshold. The main constraint was the limited joint evidence for the pollution question.

## 3. HIES: household necessities and spending choices

### Background and appeal

The [Household Integrated Economic Survey](https://www.pbs.gov.pk/hies/) provides income and consumption information with supporting questionnaires, coding material, and survey reports. The question considered was which household groups spend the largest shares on food, housing, and energy, and how much remains for other expenditures.

This direction connected directly to living standards and household budgeting. Its practical appeal came from comparing spending patterns across groups while keeping distributions and household circumstances visible.

### Evidence and limitations

Official microdata routes and documentation were identified, but the relevant raw tables were not profiled. Exact analytical counts, module joins, variable completeness, and comparable expense definitions remained unverified.

Expenditure analysis also requires consistent reference periods, survey weights, and treatment of cash, in-kind, and imputed components. Observed spending does not by itself establish minimum needs or affordability. Comparing monetary values across waves introduces an additional price-basis question.

### Why it was not selected

HIES was a credible alternative with strong practical relevance. Its analytical readiness was less established than REWD-P's, and substantial definition and linkage work remained before assessing the final comparison. A broad necessities-share narrative also risked becoming predictable without sufficiently detailed household comparisons. REWD-P combined a similarly relatable household theme with demonstrated temporal detail and measurement-based analytical opportunities.

## 4. OONI Pakistan: measured digital reachability

### Background and appeal

[OONI](https://docs.ooni.org/data/) collects internet measurements from volunteer-operated probes. The Pakistan direction examined when selected services show reachability anomalies and whether those patterns differ across observed networks and periods. This was a distinctive digital-infrastructure topic with relevance to network observers and digital-rights researchers.

### Evidence and limitations

Public archive access and Pakistan-specific observations were documented, but a defined Pakistan/date/test extract was not acquired or profiled. Its qualifying row count, comparable test coverage, and missingness were therefore unverified. OONI provides a bulk archive; its API is not intended for transfers of tens of thousands of measurements.

The [interpretation guide](https://ooni.org/support/interpreting-ooni-data/) distinguishes anomalies from confirmed interference and discusses false positives. Changes in probes, selected services, or test versions can affect apparent trends. Volunteer measurements are not representative user counts, and an unobserved period cannot be labelled uninterrupted access.

### Why it was not selected

OONI offered originality, but required substantial networking and measurement knowledge alongside the visualization work. A network-by-service comparison can be misleading when measurement activity changes. REWD-P had more clearly established empirical readiness and a more accessible observation model for the team. The decision concerned scope and interpretation effort, not a finding that OONI data were unreliable.

## 5. Cricsheet PSL: match context and pressure

### Background and appeal

[Cricsheet](https://cricsheet.org/downloads/) provides ball-by-ball cricket data. The PSL direction examined how dot-ball pressure relates to collapse or recovery under different innings, targets, and match phases. It offered familiar local context and a more focused question than player leaderboards.

The [JSON format](https://cricsheet.org/format/json/) separates match information, innings, overs, and deliveries. Those observation levels support contextual analysis, provided that legal deliveries, extras, and match outcomes are defined consistently.

### Evidence and limitations

The archive route and schema were documented, but the delivery records were not independently counted or profiled. Published match totals cannot substitute for the number of genuine delivery observations when assessing the record requirement. The pressure-and-recovery comparison also lacked a verified count of comparable situations.

### Why it was not selected

The main disadvantages were weaker demonstrated preparation depth and a greater risk of a familiar sports-analysis project. Flattening structured JSON is useful wrangling, but does not automatically establish substantial real-world data problems. REWD-P offered stronger observed links between data quality, temporal reduction, household differences, and interpretation.

## Selection rationale

REWD-P offered the best overall fit for this project: a relatable Pakistani household setting, demonstrated data preparation needs, fine temporal detail, and several connected analytical questions. The alternatives remain useful examples of the trade-offs considered. Their exclusion reflects the project's priorities, rather than a general judgment that these datasets cannot support strong research.
