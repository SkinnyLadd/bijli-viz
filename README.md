# bijli-viz

When do homes use the most electricity, and how much of a peak does an hourly average hide? We studied minute readings from 59 homes in six Pakistani cities using REWD-P from the LUMS Energy Institute. This is a DS-366 Data Visualization project at NUST SEECS.

[Website](https://bijli-viz.pages.dev) · [Technical report](report/bijli-viz-report.pdf) · [Slides](presentation/bijli-viz.pdf) · [PowerPoint with speaker notes](presentation/bijli-viz.pptx) · [Team catch-up and viva guide](docs/Project_Catch_Up_and_Viva.md)

## Findings

- [Timing](docs/Daily_Timing_Analysis.md) — The typical profile peaked at 21:00 in winter and 01:00 in summer. In the first week of Ramadan, 47 of 51 homes showed a rise at 04:00 relative to their daily mean.
- [Weather](docs/Visualization_Handoff.md#weather-association-view) — In five cities, median load in the hottest supported bins reached 1.55–2.37 times the household baseline. Season and temperature vary together.
- [Peaks](docs/REWD_P_Reduction_Analysis.md#what-averaging-hides) — Hourly means hid a median 33.4% of the highest minute. Fifteen-minute blocks retained a median 85.6%.

LUMS does not describe how it recruited these homes, so the findings apply to the sample.

## Team

Ahsan Adil worked on data preparation and coverage. Jawad Alam handled reduction and peak analysis. Maryam Riaz led visualization and presentation. See [assigned responsibilities](docs/PROJECT_CONTEXT.md#team-responsibilities).

## Explore the charts

Run this from the repository root, then visit [the portfolio](http://localhost:8000/). The charts use the checked-in files. Plotly loads over the internet.

```sh
python -m http.server --bind 127.0.0.1 -d figures 8000
```

Open the daily profile, choose H002 and June, then select an hour to see the minute readings. Press Ctrl+C to stop the server. Use the [slide PDF](presentation/bijli-viz.pdf) offline.

## Website

[bijli-viz.pages.dev](https://bijli-viz.pages.dev) shows the findings one at a time, opens any home hour by hour, and explains what we left out of the data. Its pages are in `site/`. The build script adds the daily profile data, the report and the slides. Every push to `main` runs the tests, then rebuilds and publishes the site through [a GitHub workflow](.github/workflows/website.yml).

To preview the site, run these from the repository root, then visit [the local copy](http://localhost:8001/):

```sh
uv run scripts/build_site.py
python -m http.server --bind 127.0.0.1 -d dist 8001
```

After a change to the cleaned tables, run `uv run --locked python -m scripts.export_site_data` to refresh `site/data/`.

## Reproduce the analysis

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
| [Visualization handoff](docs/Visualization_Handoff.md) | Tables, shared rules, and findings for each view. |
| [Visualization design and ethics](docs/Report_Visualization_and_Ethics.md) | Chart choices, visual encodings, accessibility, privacy and limits. |
| [Technical report](report/bijli-viz-report.pdf) | When Pakistan’s homes peak. [LaTeX source](report/main.tex) and [build instructions](docs/Report_Outline.md#format). |
| [Report outline](docs/Report_Outline.md) | Build instructions, sections and sources for the technical report. |
| [Presentation outline](docs/Presentation_Outline.md) | Slide plan, speakers and timing, spoken script, practice questions, backup slides, and likely questions for the final presentation. |
| [Presentation deck](presentation/bijli-viz.pptx) | The slides, with the script as speaker notes; [PDF copy](presentation/bijli-viz.pdf). |
| [Portfolio page](figures/index.html) | Six main views and three supporting charts. See [local setup](#explore-the-charts). |
| [Project statement](references/Project_Statement.pdf) | Official assessment requirements and rubric. |
| [Course outline](references/Course_Outline_DS366.docx) | Course scope and learning context. |

Coding agents start at the repository root with [AGENTS.md](AGENTS.md), which [CLAUDE.md](CLAUDE.md) imports, and follow [CONVENTIONS.md](CONVENTIONS.md).
