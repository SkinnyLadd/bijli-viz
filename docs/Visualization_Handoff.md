# Visualization handoff

What Maryam needs to build the daily load profile with peak drill-down, the household comparison, and the weather association view, on the same rules as the coverage and reduction work. The [decision log](Decision_Log.md) explains each rule.

## Set up

1. Follow [Build a local release](REWD_P_Preprocessing.md#build-a-local-release) to download the sources and build `data/processed/v4` (older builds are out of date: v1 treats 427,291 no-read minutes as zero load, v2 splits near-zero spells into short zero runs, and v3 keeps H039's copied days). Run commands with `uv run --locked` so library versions match.
2. Run `uv run --locked python -m unittest discover -s tests` to confirm the checkout works.
3. Optional: `uv run --locked python -m scripts.analyze_reduction` writes the household-day and hourly peak tables under `data/processed/reduction/`, which the household comparison can reuse.
4. Run `uv run --locked python -m scripts.classify_zero_runs` to write the zero-run tags under `data/processed/zero_runs/`, which `supply_cut_share` reads.

## Shared code

Import from `scripts/analysis_common.py` instead of re-coding a rule:

| Name | Use |
|---|---|
| `load_hours(release, columns)` | The household-hour table joined to each household's city. |
| `usable_hour_mask(hours)` | Eligible hours outside a zero-load run of 24 hours or more. Use it for every comparison. |
| `load_metadata(release)` | Household attributes (`household_metadata.parquet`) with city and a `solar` flag. |
| `low_coverage_households(hours)` | Households with under half their monitored days usable; mark them, do not drop them. |
| `usable_day_hours(hours)` | Usable hours per household-day; keep days with at least `MIN_DAY_HOURS` (20). |
| `supply_cut_share(hours)` | Each household's share of recorded minutes inside likely supply cuts. Report it beside household and city comparisons. |
| `WEATHER_EXCLUDED_CITIES` | Cities left out of weather views (Skardu). |
| `CITY_ORDER`, `CITY_COLORS` | Fixed city order and colours, checked for colour-vision deficiency. Use the colours for lines and adjacent bars; in scatter plots, separate cities by position or small multiples, not colour. |
| `PRIMARY`, `SECONDARY`, `SEQUENTIAL_BLUES`, `INK`, `SECONDARY_INK`, `GRID` | Single-series colour, comparison colour, sequential scale, and text and grid colours. |
| `chart_style()` | Seaborn and matplotlib defaults used by the existing figures. |
| `slide_style()`, `SLIDE_SIZE`, `SLIDE_DIR`, `SOURCE` | The same defaults at presentation size, the chart area of a slide (12.3 × 5 in), the folder for slide versions, and the data credit every chart carries. |

Static figures use matplotlib and seaborn and are saved as PNG under `figures/<view>/`; interactive figures use Plotly and are saved as HTML with `include_plotlyjs="cdn"`. Plotly's PNG export needs Chrome, so the project does not use it. `scripts/plot_coverage.py` and `scripts/plot_reduction.py` are working examples of both.

## Views

### Daily load profile with peak drill-down

- **Hourly profile:** `household_hour.parquet`, `mean_load_kw` for usable hours of one household and date range.
- **Drill-down:** `household_minute.parquet`, read with `filters=[("household_id", "==", id)]` and cut to the selected hour or day. Never load the minute table whole: it has 30 million rows.
- **Why the drill-down matters:** an hourly mean shows a median of 66.6% of the hour's minute peak; a third of the peak is hidden (see the [reduction analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides)). Showing `peak_load_kw` beside the hourly mean makes the gap visible without the minute table.
- **Missing data:** plot non-eligible hours as gaps, not zeros. Minutes with quality `no_read` are missing, not zero.
- **Built:** `scripts/plot_daily_profile.py` writes the page's data to `figures/daily_profile/data/` and the report figure `figures/daily_profile/daily_profile.png`. The page `figures/daily_profile/index.html` loads that data with `fetch`, so open it through a web server rather than as a file:

  ```sh
  uv run --locked python -m scripts.plot_daily_profile
  python -m http.server -d figures/daily_profile 8000   # then open http://localhost:8000
  ```

  The page shows each household's typical day for a chosen calendar month (hourly mean, mean of each hour's minute peak, and the city mean), one real day picked by rule (the typical day, whose daily mean is closest to the month's median, or the peak day, which holds the month's highest minute), and the 60 minutes of a clicked hour. Minute detail ships only for these 1,350 picked days, which keeps household routines from being published in full.

### Household comparison

- **Unit:** household-days with at least 20 usable hours (18,781 days, all 59 households).
- **Coverage:** households were monitored over different periods, and H005, H025, H027, and H053 have under half their monitored days usable (see [Coverage](REWD_P_Preprocessing.md#coverage)). Keep every household, show its coverage beside the comparison, compare matching calendar months, and mark `low_coverage_households(hours)` (H005, H025, H027, H053) rather than dropping them; see [uneven coverage](PROJECT_CONTEXT.md#uneven-coverage).
- **Explaining differences:** `load_metadata()` gives each home's attributes. Among the released fields, air conditioners have the strongest rank correlation with a home's mean load (0.63), followed by covered area, ceiling fans, LED bulbs, and rooms (0.47–0.54); `scripts/check_measurement_definitions.py` prints these. Mark or separate the eight `solar` homes; their `load_kw` is still total consumption.
- **Supply cuts:** zeros inside likely supply cuts stay as zero, because the home used no electricity. State each home's `supply_cut_share(hours)`: it is under 1% everywhere except H055 (13.8%), H053 (12.8%), and H043 (2.2%), and it helps explain Skardu's low demand. See [zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages).
- **Built:** `uv run --locked python -m scripts.plot_household_comparison` writes `figures/household_comparison/household_comparison_interactive.html` and `household_comparison.png` from the reduction analysis's `household_days.parquet`. Each home is summarized by its median daily mean load per calendar month. The "All months" view ranks the median of those monthly medians, with a bar from the home's lowest to highest month; each single-month view includes homes with at least 7 usable days in that month and shows the middle 50% of their days. Usable days and coverage sit beside every row. Across homes, the median of monthly medians runs from 0.05 kW (H059) to 2.09 kW (H012). The rank correlation with air conditioners is 0.62 on this summary (0.63 on the mean over kept hours).
- **Demand while supplied (optional):** if a view needs demand only while power was on, read `data/processed/zero_runs/supply_cut_hours.parquet` (`household_id`, `hour_start`, `likely_supply_cut_minutes`, `likely_outage_minutes`) and drop usable hours with `likely_supply_cut_minutes > 0`. The `supply_cut_share` docstring describes the same step. Say in the view which version it shows.

### Weather association view

- **Join by day:** weather hour labels most likely mark interval ends. Average hourly weather per city and date, and join it to household-day load on `city` and date. Do not join hour by hour.
- **Units:** °C and Pakistan Standard Time (see [units and clock](PROJECT_CONTEXT.md#weather-units-and-clock-alignment)).
- **Leave out `WEATHER_EXCLUDED_CITIES`:** Skardu's weather file does not match Skardu's observed climate. This leaves 16,357 household-days across 50 households.
- **Wording:** describe associations; temperature and season move together, so the view cannot show that heat causes demand.
- **Built:** `uv run --locked python -m scripts.plot_weather_association` writes `figures/weather_association/weather_association_interactive.html` and `weather_association.png`. Each household-day is joined to its city's daily mean temperature and dew point, and its load is also expressed relative to that home's median day, so homes of different size share one scale. Days are grouped into 2 °C bins per city; the line is the median day and the band the middle 50%, and bins with under 30 days are left as gaps. A dropdown switches between temperature and dew point, and between relative load and kW. Relative load rises with temperature in every city (Spearman 0.52 in Lahore to 0.83 in Karachi); in the hottest bin with enough days, the median home uses 1.6 (Islamabad) to 2.4 (Peshawar) times its typical day. The script prints these figures.

## Views already built

| View | Files | Interactive |
|---|---|---|
| Coverage | `figures/coverage/coverage.png`, `coverage_interactive.html` | Yes |
| Minute versus hourly peaks | `figures/reduction/reduction_comparison.png`, `peak_retention_interactive.html` | Yes |
| Peak loss by city, hour, and month | `figures/reduction/peak_loss_by_city.png`, `peak_loss_heatmap.png` | No |
| General comparison (scatterplot matrices) | `figures/reduction/splom_household_days.png`, `splom_households.png` | No |
| Daily load profile with peak drill-down | `figures/daily_profile/index.html`, `daily_profile.png` | Yes |
| Household comparison | `figures/household_comparison/household_comparison_interactive.html`, `household_comparison.png` | Yes |
| Weather association | `figures/weather_association/weather_association_interactive.html`, `weather_association.png` | Yes |
| Dataset overview (monitoring period of each home) | `figures/dataset/overview.png` | No |
| Daily timing (summer nights, Ramadan) | `figures/daily_timing/daily_timing.png` | No |
| Copied days (H039) | `figures/data_issues/copied_days.png` | No |

The scripts that draw the five presentation charts also write a slide version of each to `figures/slides/`: larger text, shorter titles, and the headline left to the slide. The [presentation outline](Presentation_Outline.md#slides) lists which slide uses which.

The [portfolio page](../figures/index.html) presents these views in a proposed walk-through order, each with its question, a checked finding, and links to the interactive and report versions, followed by the misleading-encoding, accessibility, privacy, and limits statements. Serve the `figures` folder so the daily profile can load its data: `python -m http.server -d figures 8000`, then open http://localhost:8000/. `tests/test_portfolio_links.py` checks that every link and image on the page exists and has a text description. The [visualization design and ethics](Report_Visualization_and_Ethics.md) draft explains each chart and encoding for the report.

With Maryam's three views, the portfolio needs six distinct views, at least two meaningfully interactive; choosing which to present is a team decision.

## Findings to build on

| Finding | Source |
|---|---|
| Hourly means hide a median 33.4% of each hour's minute peak; daily maxima lose 43.7%. | [Reduction analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides) |
| Peak loss is highest on winter daytime hours (December–February, 09:00–16:00, about 50%) and lowest on summer nights (May–September, 00:00–04:00, about 19%). | [Reduction analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides) |
| Pakistan had frequent outages in the study period; flat zero runs shared by neighbouring homes mark likely supply cuts, concentrated in Skardu's winter. | [Zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages) |
| In the first week of Ramadan, load at 04:00 rises in 47 of 51 homes, by a median of 35% of the daily mean (sehri). | [Daily timing: Ramadan](Daily_Timing_Analysis.md#ramadan) |
| In summer, night load (00:00–04:59) is higher in 49 of 52 homes, and the typical home's highest hour moves from 21:00 to 01:00. | [Daily timing: summer nights](Daily_Timing_Analysis.md#summer-nights) |
| H039's 15–26 May and 15–26 August 2024 are exact copies and are stored as missing; three homes have hours stamped at minute 00, also missing. | [Cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) |
| Daily mean temperature and daily mean load rise together (Spearman 0.47) while peakiness falls (−0.58). | [General comparison](REWD_P_Reduction_Analysis.md#general-comparison) |
