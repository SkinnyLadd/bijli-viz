# REWD-P data reduction analysis

## Question

The cleaned release stores whole-house load at one-minute resolution (30,376,153 household-minute rows). Most views summarize it by hour (515,786 household-hour rows). This analysis asks what that aggregation buys and what it costs:

1. How much smaller and faster is the hourly table?
2. Over exactly the same minutes, how much lower is the hourly mean than the minute peak?
3. How quickly do peaks fade as the averaging window grows from 1 to 60 minutes?
4. When, and in which homes, does hourly averaging hide the most?

## Run it

Build the [v4 release](REWD_P_Preprocessing.md#build-a-local-release) first, then run:

```sh
uv run --locked python -m scripts.analyze_reduction
uv run --locked python -m scripts.plot_reduction
```

The [analysis script](../scripts/analyze_reduction.py) writes its tables and `summary.json` to the Git-ignored `data/processed/reduction/` and prints the figures for the size, loss, and household sections. The [plotting script](../scripts/plot_reduction.py) writes the figures to [figures/reduction/](../figures/reduction/) and prints the heatmap, correlation, and household-range figures quoted below. Add `--household H001` to the analysis for a one-household pilot, with `--output-dir` pointing elsewhere so the full results stay intact. The figures below come from the `v4` release built by preprocessing script SHA-256 `9d19df30…`, in which no-read zeros and copied days are missing and zero runs include readings at or below 0.5 W.

## Method

**Aggregation (the reduction technique).** Hours count only when all 60 minutes have valid readings (`eligible` in the release), so minute and hourly values describe exactly the same minutes. Following the [analysis decisions](PROJECT_CONTEXT.md#long-zero-load-runs), hours that overlap a zero-load run of 24 hours or more are excluded. That leaves 458,065 of 474,388 eligible hours. Each kept hour is split into clock-aligned blocks of 1, 5, 15, 30, and 60 minutes, and the highest block mean is what the hour would show if the data were stored at that resolution. The 1-minute value equals the release's `peak_load_kw` and the 60-minute value equals its `mean_load_kw`; the script stops if either disagrees.

**Peak loss** is `1 − block peak / minute peak`. Ratios use only hours with a positive minute peak; 4,119 kept hours are all-zero and have no peak to lose.

**Stratified sampling (second technique, for the household-day scatterplot matrix).** A household-day is usable when at least 20 of its 24 hours are kept, as set out in the [analysis decisions](PROJECT_CONTEXT.md#daily-weather-comparison). That gives 18,781 days. Plotting all of them overplots; a simple random sample would follow each city's day count. The matrix therefore draws 300 days from each of the five cities with usable weather (seed 366). Skardu is left out because its [weather file is unreliable](PROJECT_CONTEXT.md#skardu-weather).

## Results

### Size and speed

| Measure | Minute | Hourly | Ratio |
|---|---:|---:|---:|
| Rows in the release | 30,376,153 | 515,786 | 59× |
| Parquet file size | 260.7 MB | 11.4 MB | 23× |
| One household-year (H001): rows | 525,600 | 8,760 | 60× |
| One household-year: in-memory frame | 8.02 MB | 0.13 MB | 62× |
| One household-year: load time | 0.0717 s | 0.0158 s | ~4.5× |
| One household-year: line-plot draw time | 0.5645 s | 0.1894 s | ~3× |

Times are medians of five runs on one Windows 11 laptop with Python 3.14 and vary between runs and machines. The row and memory ratios do not. The practical gain is that a year of every household fits comfortably in memory and on screen at hourly resolution; at minute resolution, a single year-long line holds 525,600 points, far more than a chart can show distinctly.

### What averaging hides

![Minute readings against hourly means for one typical day, and the share of the minute peak kept at each averaging window](../figures/reduction/reduction_comparison.png)

*Panel A shows the household-day whose daily-maximum loss is closest to the median across full days. It was chosen by rule, not by eye.*

| Averaging window | Median share of minute peak kept | Middle 50% of hours |
|---|---:|---:|
| 1 minute | 100% | 100–100% |
| 5 minutes | 95.5% | 83.7–98.8% |
| 15 minutes | 85.6% | 66.2–95.5% |
| 30 minutes | 75.9% | 54.5–90.6% |
| 60 minutes | 66.6% | 45.1–83.9% |

- Across 453,946 hours with a positive peak, the median loss is **33.4%** in relative terms and 0.221 kW in absolute terms. In a quarter of hours the loss exceeds 54.9%.
- Over a whole day, the highest hourly mean is a median **43.7% (1.11 kW) below the day's highest minute**, across 18,781 usable household-days.
- For each home's single highest reading, hourly averaging hides a median 33.7%, ranging from 8.7% to 87.2% across the 59 homes.
- Including hours in long zero-load runs moves the medians by at most 0.21 percentage points and the quartiles by at most 0.85 (the 5-minute lower quartile). Most of those hours are at or near zero and either drop out of the ratios or add very low-load hours.

An interactive version of Panel B ([peak_retention_interactive.html](../figures/reduction/peak_retention_interactive.html)) adds one line per city; click a city in the legend to show or hide it, and hover for the value and the number of household-hours behind it. It loads Plotly from a CDN, so it needs an internet connection.

### Where and when

![Median hourly peak loss per household, by city](../figures/reduction/peak_loss_by_city.png)

The median household loses between 28% (Skardu) and 41% (Islamabad) of its peak to hourly averaging. Spread within each city is wide, and Skardu's nine homes range from 3% to 50%, so the city medians rest on 9–10 homes each and do not rank cities in general.

![Median hourly peak loss by hour of day and month](../figures/reduction/peak_loss_heatmap.png)

Median loss runs from 15% to 53% across hour-of-day and month cells. It is highest in winter daytime, averaging 50% over December to February from 09:00 to 16:00, and lowest on summer nights, averaging 19% over May to September from 00:00 to 04:00. The months July to November contain two years of data and the rest one, so the months are not equally weighted. One possible explanation, not tested here: summer nights are dominated by steady cooling loads, while winter days mix short appliance bursts with a low base.

### General comparison

![Scatterplot matrix of household-days: daily mean, daily minute peak, peak-to-mean ratio, temperature, humidity](../figures/reduction/splom_household_days.png)

Across the 1,499 plotted household-days, daily minute peak rises with daily mean load (Spearman ρ = 0.81), while the peak-to-mean ratio falls (ρ = −0.68): low-use days are the spikiest relative to their average. Warmer days tend to have higher mean load (ρ = 0.47) and a lower peak-to-mean ratio (ρ = −0.58). These are associations within the sample, confounded by season, household, and city. One near-zero day (daily mean below 0.01 kW) is omitted from this figure so the logarithmic axes stay readable.

![Scatterplot matrix of the 59 households](../figures/reduction/splom_households.png)

Across homes, minute peak rises with mean load, but load factor (mean ÷ minute peak) stays low everywhere (0.015–0.19): every home draws briefly at many times its average. Night share, the share of load from 22:00 to 05:59, ranges from 0.20 to 0.51. A few homes combine high zero-reading shares with low coverage, so their summaries rest on less data.

Both matrices use one colour. Six city colours cannot be told apart reliably in a scatterplot by readers with colour-vision deficiency; city comparisons are therefore shown by position, in the city strip chart above.

## Interpretation for the project

Hourly aggregation cuts the data about 60-fold and suits the questions about daily routines, seasons, and weather. It smooths short peaks. A typical hour's mean is a third below its highest minute, and a day's highest hourly mean is over 40% below its highest minute. Views that show demand peaks, such as the peak drill-down, need minute detail or must state that hourly values understate peaks. Fifteen-minute blocks keep a median 85.6% of the minute peak with one-fifteenth of the minute rows, a middle option should a view need it.

## Limitations

- Each minute reading is the average power over that minute (see [what a minute reading measures](PROJECT_CONTEXT.md#what-a-minute-reading-measures)). The minute peak is therefore the highest one-minute average; instantaneous peaks may be higher, so the loss reported here is a lower bound on what averaging hides.
- Only complete hours enter the comparison, so hours with gaps, missing readings, or conflicts are not represented.
- The 59 homes are a monitored sample, not a representative one. City results rest on 9–10 homes.
- Load and draw times describe one machine and vary between runs.
