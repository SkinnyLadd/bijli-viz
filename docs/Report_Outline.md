# Report outline

The [technical report](../report/bijli-viz-report.pdf) runs 15–20 pages ([project statement](../references/Project_Statement.pdf), section 6). This outline fixes its sections, page budget, owners, and the repository documents each section draws on. Each fact keeps its main location in the source document; the report condenses it and quotes only figures that a script prints.

## Requirements covered

| Report requirement | Rubric weight | Section |
|---|---:|---|
| Dataset description and source | — | 2 |
| Cleaning, wrangling, and reduction process | 20% + 15% | 3, 4 |
| Visualization choices: why this chart, why this encoding | 25% | 5 |
| Insights and conclusions | 20% | 6, 8 |
| Ethics and limitations | 10% | 7 |
| Overall message and narrative | 20% | 1, 6, 8 |

## Sections

| # | Section | Pages | Owner | Draws on |
|---|---|---:|---|---|
| 1 | Introduction and question | 1 | All | [Project context: scope](PROJECT_CONTEXT.md#scope), [presentation outline](Presentation_Outline.md) |
| 2 | Dataset | 2 | Ahsan | [Dataset and selection report](REWD_P_Dataset_and_Selection_Report.md) |
| 3 | Data preparation and cleaning | 3.5 | Ahsan | [Preprocessing](REWD_P_Preprocessing.md), [analysis decisions](PROJECT_CONTEXT.md#analysis-decisions), [decision log](Decision_Log.md) |
| 4 | Data reduction | 2.5 | Jawad | [Data reduction analysis](REWD_P_Reduction_Analysis.md) |
| 5 | Visualization design | 3.5 | Maryam | [Visualization design and ethics](Report_Visualization_and_Ethics.md), sections 1–4 |
| 6 | Insights | 2 | All | [Daily timing](Daily_Timing_Analysis.md), [weather view](Visualization_Handoff.md#weather-association-view), [reduction analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides) |
| 7 | Ethics and limitations | 1.5 | Maryam | [Visualization design and ethics](Report_Visualization_and_Ethics.md), sections 5–6; [unresolved measurement definitions](PROJECT_CONTEXT.md#unresolved-measurement-definitions) |
| 8 | Conclusion and overall message | 0.5 | All | Sections 1 and 6 |
| — | References and appendix | 1.5 | Ahsan | [Dataset sources](REWD_P_Dataset_and_Selection_Report.md#sources), [decision log](Decision_Log.md) |

The section budget totals 18 pages. The cover and contents bring the PDF to 20 pages.

## Section contents

### 1. Introduction and question

- The question: when do the monitored homes peak, and what does hourly averaging hide?
- The audience: people who plan supply (distribution companies, the regulator, smart-meter programmes). They usually see hourly or monthly data, and the study period had frequent supply cuts ([zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages)).
- The message: the typical profile peaks at 01:00 in summer and rises before dawn in Ramadan. Hourly averaging hides a median third of the minute peak.

### 2. Dataset

- Source and publisher: REWD-P from the LUMS Energy Institute, with the earlier PRECON dataset (S3) cited as related work by the same group.
- Contents: 59 households in six cities, one-minute whole-house load, household metadata, and city weather. Figure: `figures/dataset/overview.png`.
- How it meets the requirements: record count and variable types ([fit with the course requirements](REWD_P_Dataset_and_Selection_Report.md#7-fit-with-the-course-requirements)).
- Why it was chosen over the alternatives, in brief ([unselected datasets](Unselected_Datasets_Legacy.md)).

### 3. Data preparation and cleaning

Structured by the rubric's cleaning items, each with its rule, its reason, and a before-and-after count from the [full audit](REWD_P_Preprocessing.md#full-v4-audit):

- **Missing values:** absent minutes, conflicting readings, and no-read zeros are kept as missing, never as zero.
- **Redundant records and attributes:** byte-identical files and repeated household-minute keys. Also state which source columns the release does not carry and why (for example, the sub-circuit channels summarized as `circuit_state`). See [source columns not released](REWD_P_Preprocessing.md#source-columns-not-released).
- **Outliers:** no valid reading is removed, with the evidence ([outliers](REWD_P_Preprocessing.md#outliers)).
- **Inconsistent categories:** metadata spellings mapped to one label ([household metadata](REWD_P_Preprocessing.md#household-metadata)).
- **Zero readings:** no-reads, likely supply cuts, and long zero-load runs, including the 0.5 W near-zero rule ([analysis decisions](PROJECT_CONTEXT.md#zero-readings-and-outages)).
- **Coverage:** the coverage view and the low-coverage homes ([coverage](REWD_P_Preprocessing.md#coverage)).
- **What the data hid:** a short table of the problems that looked like findings, each with its evidence and fix:
  - H039's copied days, stored as `repeated` (figure: `figures/data_issues/copied_days.png`);
  - hours stamped at minute 00 in H018, H053 and H058, and the false Karachi rain link they caused;
  - Skardu's weather file, which does not match Skardu ([Skardu weather](PROJECT_CONTEXT.md#skardu-weather)).

  Sources: [cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules), [zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages).
- **Before and after:** the audit table, one code snippet of a cleaning rule, and the coverage figure.

### 4. Data reduction

- Aggregation from minutes to hours, with the size and speed gain ([size and speed](REWD_P_Reduction_Analysis.md#size-and-speed)).
- What aggregation hides: retained peak share by window, and peak loss by hour and month ([what averaging hides](REWD_P_Reduction_Analysis.md#what-averaging-hides), [where and when](REWD_P_Reduction_Analysis.md#where-and-when)).
- Stratified sampling for the scatterplot matrix ([method](REWD_P_Reduction_Analysis.md#method)).
- Why the reduction is justified, and the trade-off it introduces.

### 5. Visualization design

- Six main views, three narrative charts and three supporting views.
- For each view: why this chart, why this encoding, and what the interaction adds.
- The report includes ten figures from `figures/`.

### 6. Insights

Three insights, each with its figure, population, limits, and what a planner could do with it:

| Insight | Figure | Action |
|---|---|---|
| Demand peaks after midnight in summer and rises before dawn in Ramadan | `figures/daily_timing/daily_timing.png` | Check peak windows and load-shedding schedules against these hours |
| In the hottest bins, median load reaches 1.6–2.4 times the household baseline | `figures/weather_association/weather_association.png` | Test temperature in demand forecasts |
| Hourly averages hide a median third of the minute peak; 15 minutes keeps 85.6% | `figures/reduction/reduction_comparison.png` | Store smart-meter data at 15 minutes or finer |

Supporting points: homes differ about 45-fold, and air conditioners have the strongest rank correlation with load ([household comparison](Report_Visualization_and_Ethics.md#22-household-comparison)). Evidence of possible supply cuts is strongest in Skardu, so they belong in limitations.

### 7. Ethics and limitations

- Avoiding misleading representations, accessibility, privacy, and bias.
- Limits: 59 homes, not a national sample; associations, not causes; unresolved measurement definitions.

### 8. Conclusion and overall message

The message from section 1, restated against the insights, and what wider minute-level metering would add.

### References and appendix

- References: REWD-P sources, PRECON (S3), the EU standby regulation behind the 0.5 W rule, and the software used.
- Appendix: commands to reproduce the release and figures, and the main decision-log rows.

## Format

From the repository root, run the following with Tectonic installed. The first build needs internet access to fetch TeX packages. The [source](../report/main.tex) uses the checked-in figures and includes the [section files](../report/sections/).

```sh
cd report
tectonic main.tex
```

Review `main.pdf` and copy it to `bijli-viz-report.pdf` for publication. From the repository root, run `python -m zipfile -c figures.zip figures` for the separate interactive submission. Appendix B explains how to open it.

When a fact changes, update its source document first and then the report, so the two stay consistent ([conventions](../CONVENTIONS.md#7-repository-maintenance)).
