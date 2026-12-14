# bijli-viz

A three-person DS-366 Data Visualization project at NUST SEECS, studying electricity demand in monitored Pakistani homes using LUMS Energy Institute's REWD-P collection.

The repository contains dataset documentation, selection rationale, project requirements, and commands to acquire and preprocess the pinned REWD-P release. The setup command downloads the original files locally, and preprocessing produces the cleaned tables.

Run `python scripts/setup_rewdp.py` with Python 3.11 or newer to acquire and inventory the data. [Data access](data/DATA_ACCESS.md) covers the source files and manual verification. To build the cleaned tables, follow the [preprocessing guide](docs/REWD_P_Preprocessing.md#build-a-local-release).

## Documentation

| Document | Purpose |
|---|---|
| [Project context](docs/PROJECT_CONTEXT.md) | Scope, requirements, analysis decisions, and unresolved measurement definitions. |
| [Dataset and selection report](docs/REWD_P_Dataset_and_Selection_Report.md) | Dataset background, contents, recorded findings, and reasons for choosing REWD-P. |
| [Unselected datasets](docs/Unselected_Datasets_Legacy.md) | Five alternatives and the trade-offs behind the selection. |
| [Conventions](CONVENTIONS.md) | Shared documentation, implementation, evidence, and design rules. |
| [Repository workflow](docs/Agent_Handoff_Guide.md) | How contributors and coding agents work with this repository. |
| [Data access](data/DATA_ACCESS.md) | Original source routes and local data availability. |
| [Preprocessing](docs/REWD_P_Preprocessing.md) | Locked environment, cleaning rules, and cleaned Parquet release. |
| [Data reduction analysis](docs/REWD_P_Reduction_Analysis.md) | What hourly aggregation saves and hides relative to minute data, with figures. |
| [Daily timing analysis](docs/Daily_Timing_Analysis.md) | How load shifts by hour in Ramadan and in summer. |
| [Decision log](docs/Decision_Log.md) | Every methodological choice, the alternative not taken, and the reason. |
| [Visualization handoff](docs/Visualization_Handoff.md) | Tables, shared rules, and findings for each planned view. |
| [Visualization design and ethics](docs/Report_Visualization_and_Ethics.md) | Design notes on why each chart and encoding, avoiding misleading representations, accessibility, ethics, and limits. |
| [Technical report](report/bijli-viz-report.pdf) | When Pakistan’s homes peak. [LaTeX source](report/main.tex) and [build instructions](docs/Report_Outline.md#format). |
| [Report outline](docs/Report_Outline.md) | Sections, page budget, owners, and source documents for the technical report. |
| [Presentation outline](docs/Presentation_Outline.md) | Slide plan, speakers and timing, spoken script, questions to give other groups, backup slides, and likely questions for the final presentation. |
| [Presentation deck](presentation/bijli-viz.pptx) | The slides, with the script as speaker notes; [PDF copy](presentation/bijli-viz.pdf). |
| [Portfolio page](figures/index.html) | All views in walk-through order with their questions and findings. Serve with `python -m http.server -d figures 8000` and open http://localhost:8000/. |
| [Project statement](references/Project_Statement.pdf) | Official assessment requirements and rubric. |
| [Course outline](references/Course_Outline_DS366.docx) | Course scope and learning context. |

For coding agents, [AGENTS.md](AGENTS.md) provides the reading order. [CLAUDE.md](CLAUDE.md) imports that same guidance. Begin at the repository root and follow [CONVENTIONS.md](CONVENTIONS.md).
