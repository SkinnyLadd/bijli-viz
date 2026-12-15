# bijli-viz

When do homes use the most electricity, and how much of a peak does an hourly average hide? We studied minute readings from 59 homes in six Pakistani cities using REWD-P from the LUMS Energy Institute. This is a DS-366 Data Visualization project at NUST SEECS.

[Website](https://bijli-viz.pages.dev) · [Technical report](report/bijli-viz-report.pdf) · [Slides](presentation/bijli-viz.pdf) · [PowerPoint with speaker notes](presentation/bijli-viz.pptx)

## Findings

- [Timing](docs/Daily_Timing_Analysis.md) — The typical profile peaked at 21:00 in winter and 01:00 in summer. In the first week of Ramadan, 47 of 51 homes showed a rise at 04:00 relative to their daily mean.
- [Weather](docs/Report_Visualization_and_Ethics.md#23-weather-association) — In five cities, median load in the hottest supported bins reached 1.55–2.37 times the household baseline. Season and temperature vary together.
- [Peaks](docs/REWD_P_Reduction_Analysis.md#what-averaging-hides) — Hourly means hid a median 33.4% of the highest minute. Fifteen-minute blocks retained a median 85.6%.

LUMS does not describe how it recruited these homes, so the findings apply to the sample.

## Team

Ahsan Adil worked on data preparation and coverage. Jawad Alam handled reduction and peak analysis. Maryam Riaz led visualization and presentation.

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

## Build the report

Install [Tectonic](https://tectonic-typesetting.github.io/), then run this from the repository root. The first build downloads TeX packages.

```sh
cd report
tectonic main.tex
```

Check `main.pdf`, then copy it over `bijli-viz-report.pdf`. To pack the interactive charts for submission, run `python -m zipfile -c figures.zip figures` from the repository root.

## Documentation

| Document | What it covers |
|---|---|
| [Project context](docs/PROJECT_CONTEXT.md) | Scope, requirements and the evidence behind each analysis decision |
| [Dataset report](docs/REWD_P_Dataset_and_Selection_Report.md) | What REWD-P contains and why we chose it |
| [Data access](data/DATA_ACCESS.md) | Where the source files come from and how to verify them |
| [Preprocessing](docs/REWD_P_Preprocessing.md) | Cleaning rules, table definitions and before-and-after counts |
| [Reduction analysis](docs/REWD_P_Reduction_Analysis.md) | What hourly averages save and what they hide |
| [Daily timing](docs/Daily_Timing_Analysis.md) | How demand shifts in summer and Ramadan |
| [Design and ethics](docs/Report_Visualization_and_Ethics.md) | Chart choices, accessibility, privacy and limits |
| [Decision log](docs/Decision_Log.md) | Each choice, the alternative and the reason |
| [Presentation outline](docs/Presentation_Outline.md) | Slides, speakers and script |
| [Conventions](CONVENTIONS.md) | Rules for documentation, code and Git |
| [Project statement](references/Project_Statement.pdf) | Course requirements and rubric |

Coding agents start at the repository root with [AGENTS.md](AGENTS.md), which [CLAUDE.md](CLAUDE.md) imports, and follow [CONVENTIONS.md](CONVENTIONS.md).
