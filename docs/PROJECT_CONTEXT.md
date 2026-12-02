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

## Repository contents

The repository contains documentation, recorded dataset findings, original-source links, and the official course references. Raw data, profiling code, processed datasets, and runnable analysis are not included. There is no established analysis command or chosen visualization framework. [Data access](../data/DATA_ACCESS.md) describes the source components and their availability.

## Unresolved measurement definitions

- The timezone and clock convention shared by electricity and weather.
- Exact units and measurement semantics for each weather and electrical field.
- Comparable appliance channels, combined circuits, and household metadata definitions.
- The effect of conflicting timestamps and unequal coverage on particular comparisons.

These are limits on interpreting the data. Record a resolution only when supporting evidence exists. Maintain the distinction between power and energy, missing and zero values, and monitored and unmonitored appliances.

## Working rules

[CONVENTIONS.md](../CONVENTIONS.md) governs documentation, development, verification, and visualization. Team members share responsibility for interpreting findings and understanding the implementation. Use source attribution and follow the instructor's applicable academic-integrity requirements.
