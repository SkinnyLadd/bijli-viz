# Report outline

The technical report runs 15–20 pages ([project statement](../references/Project_Statement.pdf), section 6). This outline fixes its sections, page budget, owners, and the repository documents each section draws on. Each fact keeps its main location in the source document; the report condenses it and quotes only figures that a script prints.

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
| 1 | Introduction and question | 1 | All | [Project context: scope](PROJECT_CONTEXT.md#scope), [presentation outline](Presentation_Outline.md#12-overall-message--proposal-team-to-confirm-all-05-min) |
| 2 | Dataset | 2 | Ahsan | [Dataset and selection report](REWD_P_Dataset_and_Selection_Report.md) |
| 3 | Data preparation and cleaning | 3.5 | Ahsan | [Preprocessing](REWD_P_Preprocessing.md), [analysis decisions](PROJECT_CONTEXT.md#analysis-decisions), [decision log](Decision_Log.md) |
| 4 | Data reduction | 2.5 | Jawad | [Data reduction analysis](REWD_P_Reduction_Analysis.md) |
| 5 | Visualization design | 3.5 | Maryam | [Visualization design and ethics](Report_Visualization_and_Ethics.md), sections 1–4 |
| 6 | Insights | 2 | All | [Presentation outline: key insights](Presentation_Outline.md#10-key-insights--proposal-team-to-confirm-all-15-min) |
| 7 | Ethics and limitations | 1.5 | Maryam | [Visualization design and ethics](Report_Visualization_and_Ethics.md), sections 5–6; [unresolved measurement definitions](PROJECT_CONTEXT.md#unresolved-measurement-definitions) |
| 8 | Conclusion and overall message | 0.5 | All | Sections 1 and 6 |
| — | References and appendix | 1.5 | Ahsan | [Dataset sources](REWD_P_Dataset_and_Selection_Report.md#sources), [decision log](Decision_Log.md) |

The budget totals 18 pages, which leaves room inside the 20-page limit for figures.

## Section contents

### 1. Introduction and question

- The question: what minute-level, per-home data shows about household electricity demand in Pakistan that hourly or averaged views hide.
- Why it matters: utilities and planners usually see hourly or monthly data, and the [reduction analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides) shows what that hides; the study period also had frequent supply cuts ([zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages)).
- The overall message in one paragraph, once the team confirms it.

### 2. Dataset

- Source and publisher: REWD-P from the LUMS Energy Institute, with the earlier PRECON dataset (S3) cited as related work by the same group.
- Contents: 59 households in six cities, one-minute whole-house load, household metadata, and city weather.
- How it meets the requirements: record count and variable types ([fit with the course requirements](REWD_P_Dataset_and_Selection_Report.md#7-fit-with-the-course-requirements)).
- Why it was chosen over the alternatives, in brief ([unselected datasets](Unselected_Datasets_Legacy.md)).

### 3. Data preparation and cleaning

Structured by the rubric's cleaning items, each with its rule, its reason, and a before-and-after count from the [full audit](REWD_P_Preprocessing.md#full-v4-audit):

- **Missing values:** absent minutes, conflicting readings, and no-read zeros are kept as missing, never as zero.
- **Redundant records and attributes:** byte-identical files and repeated household-minute keys. Also state which source columns the release does not carry and why (for example, the sub-circuit channels summarized as `circuit_state`). No document states this yet, so add it to the [preprocessing guide](REWD_P_Preprocessing.md) first and then cite it.
- **Outliers:** no valid reading is removed, with the evidence ([outliers](REWD_P_Preprocessing.md#outliers)).
- **Inconsistent categories:** metadata spellings mapped to one label ([household metadata](REWD_P_Preprocessing.md#household-metadata)).
- **Zero readings:** no-reads, likely supply cuts, and long zero-load runs, including the 0.5 W near-zero rule ([analysis decisions](PROJECT_CONTEXT.md#zero-readings-and-outages)).
- **Coverage:** the coverage view and the low-coverage homes ([coverage](REWD_P_Preprocessing.md#coverage)).
- **Before and after:** the audit table, one code snippet of a cleaning rule, and the coverage figure.

### 4. Data reduction

- Aggregation from minutes to hours, with the size and speed gain ([size and speed](REWD_P_Reduction_Analysis.md#size-and-speed)).
- What aggregation hides: retained peak share by window, and peak loss by hour and month ([what averaging hides](REWD_P_Reduction_Analysis.md#what-averaging-hides), [where and when](REWD_P_Reduction_Analysis.md#where-and-when)).
- Stratified sampling for the scatterplot matrix ([method](REWD_P_Reduction_Analysis.md#method)).
- Why the reduction is justified, and the trade-off it introduces.

### 5. Visualization design

- The six-view portfolio and the question each view answers.
- For each view: why this chart, why this encoding, and what the interaction adds.
- Figures: one per view, taken from `figures/`.

### 6. Insights

The two or three key insights the team confirms. Each insight cites the figure that supports it, states its population and limits, and links it to a real-world implication.

### 7. Ethics and limitations

- Avoiding misleading representations, accessibility, privacy, and bias.
- Limits: 59 homes, not a national sample; associations, not causes; unresolved measurement definitions.

### 8. Conclusion and overall message

The overall message, restated against the insights, and what minute-level data would add for future work.

### References and appendix

- References: REWD-P sources, PRECON (S3), the EU standby regulation behind the 0.5 W rule, and the software used.
- Appendix: commands to reproduce the release and figures, and the main decision-log rows.

## Format

The report is written in LaTeX and compiled to PDF. When a fact changes, update its source document first and then the report, so the two stay consistent ([conventions](../CONVENTIONS.md#7-repository-maintenance)).
