# Visualization design, ethics, and accessibility

The [technical report](../report/bijli-viz-report.pdf) draws on these design notes. The notes address the course requirements for "explanation of visualization choices", "how your visualization avoids misleading representations", "accessibility features", and "ethical concerns" ([project statement](../references/Project_Statement.pdf)). Cleaning and reduction are covered in the [preprocessing guide](REWD_P_Preprocessing.md) and the [reduction analysis](REWD_P_Reduction_Analysis.md).

The [decision log](Decision_Log.md) explains the alternatives we considered. The [portfolio page](../figures/index.html) presents the six main views and supporting charts.

## 1. The portfolio

| # | View | Question | Chart | Variables (type) | Interactive | Owner |
|---|---|---|---|---|---|---|
| 1 | Coverage | Which household-days can the analyses use? | Household-by-day state grid | Household, city (categorical); date (temporal); day state (categorical) | Yes | Ahsan Adil |
| 2 | Daily load profile with peak drill-down | What does a typical day look like, and what does the hourly view hide? | Linked line, bar-and-line, and minute line charts | Load in kW (quantitative); hour, minute, month (temporal); household (categorical) | Yes | Maryam Riaz |
| 3 | Minute versus hourly peaks | How much of the peak does hourly averaging hide? | Line chart of a typical day; peak retained by averaging window | Load, peak share (quantitative); averaging window (ordinal); city (categorical) | Yes | Jawad Alam |
| 4 | Peak loss by hour and month | When does averaging hide the most? | Heatmap | Peak loss (quantitative); hour, month (temporal) | No | Jawad Alam |
| 5 | Household comparison | How much does demand differ between homes, and what goes with higher demand? | Dot-and-range rows with a coverage strip; scatter against air conditioners | Load (quantitative); city, solar, coverage class (categorical); month (temporal); appliance count (discrete) | Yes | Maryam Riaz |
| 6 | Weather association | How does daily use move with temperature and dew point? | Small multiples of binned medians with bands | Load, relative load, temperature, dew point (quantitative); city (categorical and spatial) | Yes | Maryam Riaz |
| 7 | [Dataset overview](../figures/dataset/overview.png) | Which homes overlap in time? | Monitoring intervals by city | Household and city (categorical), date (temporal) | No | Team |
| 8 | [Daily timing](../figures/daily_timing/daily_timing.png) | When does relative demand rise in summer and Ramadan? | Paired profiles | Relative load (quantitative), hour and period (temporal) | No | Team |
| 9 | [Copied days](../figures/data_issues/copied_days.png) | Where do H039’s two traces match? | Overlaid minute traces | Load (quantitative), date and minute (temporal) | No | Team |
| — | Peak loss by city; two scatterplot matrices | Supporting views | Strip chart; scatterplot matrices | Load, peak, load factor, night share, temperature, humidity | No | Jawad Alam |

The portfolio holds six main views, five interactive, three narrative views and three supporting views. Together they use quantitative, categorical, and temporal variables, and city as a spatial grouping.

## 2. Design choices

### 2.1 Daily load profile with peak drill-down

![Typical January and June day for H002 and its typical June day at minute resolution](../figures/daily_profile/daily_profile.png)

**Question.** What does a household's typical day look like, and how much of its real minute-level peaks does the hourly view hide?

**Why this chart.** The view has three linked panels: the typical 24-hour profile for a household and calendar month, one real day, and the 60 minutes of a selected hour. A line suits the typical profile because the hours are ordered and continuous. The real day pairs hourly bars with the minute line drawn over them, so the gap between the hourly summary and the spikes it averages is visible in one place. We rejected an overview of all minutes: a year of one home holds 525,600 points, far more than a chart can show distinctly ([reduction analysis](REWD_P_Reduction_Analysis.md#size-and-speed)).

**Encoding.** Position on a zero-based kW axis carries every value. The hourly mean is blue and solid. The hourly peak is orange, dashed or drawn as triangles, so it does not depend on colour alone. The shaded area between the mean and peak lines is labelled as the part hidden by hourly averaging. The city mean is a thin grey dotted line for context. Likely supply cuts are shaded grey on the real day, so a run of zeros reads as a cut rather than as low demand.

**Interaction.** The household and month selectors switch to a matched profile. The day-type switch moves between a typical day (daily mean closest to the month's median) and a peak day (holding the month's highest minute). Clicking an hour opens its minutes, and the view starts on the hour with the day's highest minute. Each control answers a question, and the caption states the hidden share for the selected hour.

**Data rules.** The view uses usable hours on days with at least 20 usable hours. Hours and minutes without valid readings are gaps, not zeros. Likely supply-cut zeros are kept as zero use. Real days are chosen by rule, giving 1,350 days, two for each of 675 household-months.

**Build.** `uv run --locked python -m scripts.plot_daily_profile` writes the page's data to `figures/daily_profile/data/` and the report figure. The page loads that data with `fetch`, so it needs a [local server](../README.md#explore-the-charts).

**What it shows.** Across the 31,302 usable hours with positive peaks on the picked days, the hourly mean hides a median 33.9% of each hour's highest minute, close to the 33.4% measured over the 453,946 usable hours with a positive peak in the reduction analysis.

### 2.2 Household comparison

![Households grouped by city with median daily load and coverage, and load against air conditioners](../figures/household_comparison/household_comparison.png)

**Question.** How much does daily electricity demand differ between the 59 homes, and which household attributes go with higher demand?

**Why this chart.** Each home has one row with a dot for its median and a bar for its spread, grouped by city and sorted within each city. Fifty-nine boxplots would crowd the page. A bar chart of means would hide spread and be pulled up by a few heavy days. Usable days and coverage sit in a strip beside every row, so a reader sees how much data supports each comparison.

**Encoding.** Position carries the median and the spread. City colour appears only on rows that sit together, where the six colours can be told apart. Solar homes are drawn as diamonds and low-coverage homes as hollow markers; a dagger marks homes whose recorded minutes include at least 1% likely supply cuts. The scatter against air conditioners uses one colour, with solar homes outlined.

**Interaction.** Homes were monitored over different periods, so a dropdown matches calendar months. "All months" ranks each home by the median of its monthly medians, with a bar from its lowest to highest month. Each single month shows homes with at least 7 usable days in it, 50 to 56 of the 59, and states the count. Hover gives the median, the spread, the days, the coverage, the supply-cut share, the solar status, and the number of air conditioners.

**What it shows.** A home's typical daily mean load runs from 0.05 kW (H059) to 2.09 kW (H012). Skardu homes use least (city median 0.29 kW), and Karachi and Lahore most (0.82 kW each). Air conditioners have the strongest rank correlation with load (0.62), followed by ceiling fans (0.56), LED bulbs (0.49), and covered area (0.47). These attributes rise together, so the chart shows a relationship within this sample only.

**Data rules.** The view uses the 18,781 household-days with at least 20 usable hours. Likely supply-cut zeros stay as zero because the meter recorded zero, and each home's share is shown ([zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages)). The air-conditioner correlation is 0.62 on the median of monthly medians and 0.63 on the mean over all usable hours.

**Build.** Run `uv run --locked python -m scripts.plot_household_comparison` after the [reduction analysis](REWD_P_Reduction_Analysis.md#run-it), which writes the household-day table it reads, and `scripts.classify_zero_runs`, which writes the supply-cut tags.

### 2.3 Weather association

![Relative load against daily mean temperature and dew point in five cities](../figures/weather_association/weather_association.png)

**Question.** How does a home's daily electricity use change with outdoor temperature and humidity, city by city?

**Why this chart.** The view uses small multiples, one panel per city on a shared temperature scale. Each panel shows the median day in each 2 °C bin and a band for the middle 50% of days. Plotting all 16,357 household-days would obscure dense clusters. A fitted curve would imply a functional form the data cannot support. Bins with fewer than 30 days are left as gaps.

**Encoding.** By default, load is each day's value divided by that home's median day. A value of 1.0 is a typical day for the home, marked with a dashed line. This lets homes whose loads differ about 45-fold share one scale and compares relative use across weather conditions. The absolute kW version is one click away. Cities are compared by position across panels; each panel's colour only repeats its title.

**Interaction.** A single dropdown switches between temperature and dew point and between relative and absolute load. Hover gives each bin's range, median, middle 50%, and the number of days and homes behind it.

**Data rules.** Weather is joined by day on city and date, never hour by hour, because weather hour labels most likely mark interval ends. Skardu is excluded because its weather file does not match Skardu's observed climate. Temperature and dew point are treated as °C ([units and clock](PROJECT_CONTEXT.md#weather-units-and-clock-alignment)).

**What it shows.** Relative load rises with temperature in every city (Spearman 0.52 in Lahore to 0.83 in Karachi). In the hottest bin with enough days, the median home uses 1.6 (Islamabad) to 2.4 (Peshawar) times its typical day. Dew point shows the same direction, slightly weaker (0.40 to 0.74). Season, holidays, and day length move with temperature, so the view describes an association.

**Build.** `uv run --locked python -m scripts.plot_weather_association` writes both versions of the chart and prints these figures.

### 2.4 Overview, timing and copied days

The overview aligns monitoring intervals on a shared calendar so readers can see how much of each season overlaps. An interval shows first and last observations. The coverage grid shows the gaps inside it.

The timing chart pairs winter with summer and the week before Ramadan with its first week. Dividing each home’s mean at each hour by its mean daily load for the same period gives small and large homes equal weight in the median profile. The [timing analysis](Daily_Timing_Analysis.md) gives the paired samples.

The copied-days chart aligns May and August by day of month. H039’s traces coincide on days 15–26 and separate afterwards. The three preceding days have no August readings. The chart uses the original readings because the [cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) mask both copies.

### 2.5 Portfolio page

The [portfolio page](../figures/index.html) puts the six main views in walk-through order, from what data exists to what drives demand. Each card gives the view's question, one checked finding with its source, a caveat on its sample, and links to the interactive and report versions. It is plain HTML with relative links, so the `figures` folder can be hosted as it is.

### 2.6 Shared rules and slide versions

Every chart takes its cutoffs, city order, colours and text styles from `scripts/analysis_common.py`, so a rule changes in one place. Static figures use matplotlib and seaborn. Interactive ones use Plotly, which loads over the internet.

The scripts behind the five presentation charts also write a slide version to `figures/slides/`, with larger text and no headline.

## 3. Avoiding misleading representations

- **Honest axes.** Bar and line charts of load start at zero. The one exception is the household-day scatterplot matrix, which uses logarithmic axes; the figure says so and counts the near-zero days it omits. City panels share their axes, so slopes compare directly.
- **Missing is not zero.** Hours without all 60 valid minutes, `no_read` minutes, and gaps are drawn as breaks. Zeros inside likely supply cuts stay as zero use, and the view says so.
- **Thin data is hidden and counted.** Weather bins under 30 days, single months under 7 days, and low-coverage homes are left out or marked, and the counts appear on the figure or in hover.
- **Robust summaries.** Daily load is skewed, so comparisons use medians and middle-50% ranges rather than means.
- **No cherry-picking.** Example days are chosen by rule: the day closest to the median, and the day holding the highest minute. Sampling uses fixed seeds.
- **Every figure states its sample.** Footnotes give the unit, the inclusion rule, the exclusions, and the source.
- **Association wording.** Weather, appliance, and outage relationships are described as associations within 59 homes.

## 4. Accessibility

- **Colour.** The palette in `scripts/analysis_common.py` was checked for colour-vision deficiency. Six city colours are used only on lines and adjacent rows; in scatter-like views, cities are separated by position or panels.
- **Second cues.** Series also differ by line style (solid, dashed, dotted) or marker shape (circle, triangle, diamond, hollow), so no comparison relies on colour alone.
- **Labels.** Axes state units (kW, °C), titles ask the view's question, and hover text spells out values and counts.
- **Text alternatives.** The portfolio includes alt text for each image. We check it with `tests/test_portfolio_links.py`. Links name their target.
- **Controls.** The daily profile uses native selects and radio buttons, which work with a keyboard. The other interactive views use Plotly dropdowns and hover, which need a mouse or touch; their report figures carry the same content as static images.
- **Small screens.** The portfolio and interactive views were checked in a narrow browser window (625 px). Captions wrap, and the portfolio falls back to one column.

## 5. Ethical considerations

**Privacy.** Households appear only as anonymous IDs (H001 to H059), with no address or person-level detail. Minute traces can reveal daily routines, such as when a home wakes, sleeps, or is empty. The daily profile therefore publishes minute detail only for two rule-picked days per household-month, not the full minute table. Household attributes are shown only as counts linked to anonymous IDs.

**Attribution.** The LUMS Energy Institute publishes REWD-P as open-source but names no licence ([dataset report](REWD_P_Dataset_and_Selection_Report.md#sources)). Every chart and the site therefore credit the source, the site links to the publisher's download page instead of re-hosting the original files, and it publishes only what the views need.

**Bias and representativeness.**
- **Sample.** The data comes from 59 monitored homes, 10 in each city and 9 in Skardu; 51 are owner-occupied and 8 rented. How the homes were recruited is not published, so the results describe these homes, not Pakistani households in general.
- **Coverage.** Homes were monitored over different periods; comparisons therefore match calendar months and show coverage beside every home.
- **Weather.** Skardu's weather file does not represent Skardu, so the weather view leaves it out while keeping Skardu electricity everywhere else.
- **Solar homes.** Their load is total consumption, not grid import, and they are marked.
- **Supply cuts.** Likely supply cuts count as zero use, which lowers the measured demand of affected homes (above 1% only for H055, H053, and H043). Each home's share is reported.

**Sensitive interpretation.** The views do not claim that heat, appliances, or outages cause demand, and they do not rank cities in general from 9–10 homes each. Long spells at or below 0.5 W, such as H010's readings of about 0.00001 kW from 23 to 28 June 2024, count as zero runs, so they are excluded like long exact-zero runs ([long zero-load runs](PROJECT_CONTEXT.md#long-zero-load-runs)).

## 6. Limitations

- Unresolved measurement definitions remain: units of the other weather fields, the meter model, the timestamp convention, and which zeros are confirmed outages ([unresolved definitions](PROJECT_CONTEXT.md#unresolved-measurement-definitions)).
- Minute readings are one-minute averages, so instantaneous peaks can be higher.
- Months from July to November pool two years and the others one.
- The weather view compares days within each city, but season and weather cannot be separated with this sample.
