# bijli-viz | Team catch-up and viva guide

**Short on time?** Read the opening answer and the numbers below, then practise [the six slides](#13-walk-through-the-talk). For a mock viva, cover the answers in [the question bank](#15-viva-practice) and take turns answering questions outside your own role.

## 1. The project in one minute

We asked when homes use the most electricity and how much of a short peak disappears when we average readings by hour. We used REWD-P from the LUMS Energy Institute, covering 59 homes in six Pakistani cities. We checked the minute readings for gaps, duplicate periods and misleading zeros before comparing hours.

The typical profile peaked at 9 pm in winter and 1 am in summer. We also saw a rise at 4 am during Ramadan. Hotter days tended to have higher loads in the five cities with usable weather. Hourly means hid a median third of the highest minute. We would check local feeder records before changing peak windows, because different homes can peak at different times.

| Remember | What it means |
|---|---|
| 59 homes, 6 cities | Ten per city except Skardu, which has nine. |
| 29,227,756 | Valid minute readings after cleaning. |
| 60, 20, 24 | An eligible hour needs 60 valid minutes. A usable day needs 20 usable hours. A zero run lasting 24 hours excludes overlapping hours from demand comparisons. |
| 18,781 → 16,357 | Usable household-days, then the subset for weather after excluding Skardu. |
| 49/52 and 47/51 | Higher relative summer night load and higher relative 04:00 load in Ramadan's first week, respectively. |
| 33.4% lost, 85.6% kept | Median loss with hourly means and median retention with 15-minute blocks, each relative to the highest minute in the hour. |

## 2. Why REWD-P?

Imagine two homes with the same hourly average. One draws steady power. The other runs several appliances together for a few minutes. An hourly table makes the homes look alike. Minute readings let us measure the difference and test how much detail we can afford to lose.

REWD-P links those readings to a survey and weather. It also gave us a cleaning problem with consequences for the conclusions. A timestamp error almost turned into a finding about rain and outages.

We considered two survey datasets (LFS and HIES), fires and air quality, OONI internet measurements and PSL matches. The [selection report](REWD_P_Dataset_and_Selection_Report.md) and [alternatives](Unselected_Datasets_Legacy.md) explain the trade-offs. Our reason for choosing this collection was the combination of a familiar local question, several measurement scales and a way to quantify the cost of aggregation.

## 3. What one record means

| Source | One row | How we use it |
|---|---|---|
| Electricity | One home's timestamp, whole-house load and any monitored channels | Compare peaks and averages for the same home and time. |
| Survey | One home | Attach attributes such as appliance counts. The workbook has 46 columns. The release has a project ID and 43 attributes. |
| Weather | One city and recorded hour | Average by city and date before matching to household-days. |

The homes are in Islamabad, Karachi, Lahore, Multan, Peshawar and Skardu. Electricity spans July 2023 to November 2024, with different dates per home. Weather starts on 1 July 2023 and ends on 30 November 2024. Ten households on one city-date share one weather observation after aggregation.

**Power and energy.** kW measures the rate of use. kWh measures energy. A 3 kW load sustained for one minute uses 3/60 = 0.05 kWh. For a complete hour, summing the 60 minute averages and dividing by 60 gives the mean power in kW. Multiplying by one hour gives energy in kWh. Never sum kW readings and call the result kWh.

**Measurement evidence.** Many readings correspond to whole joules over 60 seconds. When air conditioners switch off, the circuit often records an intermediate minute. Both observations support interpreting readings as minute averages. An instantaneous surge can be larger. The earlier PRECON study gives context, but LUMS does not identify the REWD-P meter model.

## 4. Follow one reading through the project

```text
Pinned electricity ZIP + survey workbook       Weather ZIP
                 |                                 |
      Match city and house number             City-hour table
                 |                                 |
       Project ID and minute quality          City-day means
                 |                                 |
       Complete hours + zero-run rules             |
                 |                                 |
       Usable days -------------------- join by city and date
                 |                                 |
       Timing, peaks and households           Weather charts
```

Take H050 at 01:04 on 16 March 2024. Whole-house usage says zero but every sub-circuit is blank. We keep the timestamp, set the load to null and record `no_read`. That hour fails the 60-minute rule. Its date can still qualify if at least 20 other hours are usable. A gap in a chart can therefore be evidence of a check working correctly.

## 5. Explain the cleaning decisions

Start with the [v4 audit](REWD_P_Preprocessing.md#full-v4-audit). Each row below answers a different counting question.

| Stage | Count | What changed |
|---|---:|---|
| Original CSV rows | 35,734,531 | 69 electricity files, including duplicates. |
| Unique file rows | 30,707,062 | Remove ten byte-identical files. |
| Published minutes | 30,376,153 | Reject nine timestamps off the minute boundary and combine 330,900 excess rows at repeated keys. |
| Valid minutes | 29,227,756 | Exclude 678,775 missing, 7,771 conflicting, 427,291 no-read and 34,560 copied minutes from valid loads. |
| Eligible hours | 474,388 | All 60 minute loads valid. |
| Usable hours | 458,065 | Remove 16,323 hours touching an extended zero run. |
| Hours with a defined peak ratio | 453,946 | A further 4,119 hours have a zero peak. Dividing by zero is undefined. |

An absent key has no row. A null load has a row with unusable information. A valid zero records zero at the meter. Those cases affect coverage differently.

- **Blank circuits and a whole-house zero** give a no-read. We cannot infer consumption.
- **All circuits at zero** give a flat zero. Two flat runs of at least 15 minutes each starting within two minutes of each other in different homes in the same city suggest a supply cut.
- **No circuits recorded, or some showing load** leaves the cause uncertain. We retain the recorded zero unless another quality rule applies.
- **Extended zero runs** include valid readings at or below 0.5 W for at least 24 consecutive hours. Even a tiny positive reading can otherwise split a long spell. The rule affects comparisons, while the release and coverage grid retain the evidence.

The supply-cut tags use exact zeros. They ask whether homes went flat together. The 0.5 W rule asks whether very low readings persisted. A gap breaks a run.

We mapped variants such as “Cemeted” and “Cemented” to the same roof category. Unrecognised spellings stop the build. We left conflicting survey answers unchanged. We also kept high loads. The largest valid reading was 18.90 kW, and trimming genuine spikes would bias a peak study.

## 6. Four cases to explain without notes

| Case | Evidence | Decision |
|---|---|---|
| H039 in Multan | 15–26 May and 15–26 August matched across 17,280 minutes. None of the next 4,320 matched. | We cannot identify the correct dates. Mask both copies, or 34,560 minutes. |
| H018 in Karachi | At 01:00 on 31 July, 60 different loads shared a timestamp. The next 59 rows showed zero with blank circuits. | Flag the conflict and no-reads. H018 accounted for 389 of 391 blank runs in the rain check. Drop rain as outage evidence. |
| H050 in Peshawar | 102,176 consecutive no-read minutes, or 70.96 days. | Counting these as zero would make the household look unusually frugal. |
| Skardu weather | January 2024 mean daily lows were −1.2 °C in the file versus −7.8 °C reported by PMD. The file also implied unusually high rainfall. | Exclude Skardu from weather comparisons. Its electricity remains useful elsewhere. |

See the [source comparisons](PROJECT_CONTEXT.md#analysis-decisions) and [copied traces](../figures/data_issues/copied_days.png). The copied-day check compares complete days with at least 100 distinct readings to avoid flagging identical flat days.

## 7. How reduction works

We use clock-aligned, non-overlapping blocks within a complete hour. For a 15-minute window we calculate four block means and take the largest. Compare that value with the highest minute in the same hour.

**Example for practice.** Suppose the highest minute is 3 kW, the highest quarter-hour mean is 2.7 kW and the hourly mean is 2 kW. The quarter-hour retains 2.7/3 = 90%. Hourly loss is (3 − 2)/3 = 33.3%. The complete hour still accounts for 2 kWh. We lost information about when power was drawn.

| Window | 1 minute | 5 minutes | 15 minutes | 30 minutes | 60 minutes |
|---|---:|---:|---:|---:|---:|
| Median share retained | 100% | 95.5% | 85.6% | 75.9% | 66.6% |

The hourly release has about 59 times fewer rows and uses about one twenty-third of the disk space. The ratio differs from 60 because the release includes incomplete hours and missing minutes. The [benchmark](REWD_P_Reduction_Analysis.md#size-and-speed) measures one household-year. Timing varies by machine.

For the daily scatterplot matrix, we sampled 300 days per city from five cities with usable weather, using seed 366. Equal allocation keeps one city from dominating the display. One near-zero day falls outside the logarithmic display rule, leaving 1,499 plotted days. The peak-loss calculation uses the full qualifying population.

## 8. How to read the charts

Start at the [portfolio](../figures/index.html) using the [server instructions](../README.md#explore-the-charts). For each chart, identify the unit, the comparison and one limitation.

| View | What to point at | Why this design works |
|---|---|---|
| Coverage | Hover over a day in one household row. | The grid shows when gaps occur. A single percentage would hide their timing. |
| Daily profile | Choose H002, June, switch between typical and peak days, then click an hour. | The three panels separate a month’s routine, a real day and the minutes behind a bar. |
| Minute versus hourly | Trace H006 on 23 June and toggle a city in the interactive legend. | One trace shows what disappears. The distribution shows how common the loss is. |
| Peak-loss heatmap | Compare winter days with summer nights. | A shared colour scale shows two time dimensions at once. Darker means greater percentage loss. |
| Household comparison | Switch from all months to one month. Read coverage next to the dot. | Dots show medians. Ranges show variation. Diamonds mark solar homes and hollow markers flag low coverage. |
| Weather | Switch between temperature and dew point, then between relative load and kW. | Shared city panels let us compare shapes. The band covers the middle half of household-days. |

The report adds [monitoring intervals](../figures/dataset/overview.png), [copied days](../figures/data_issues/copied_days.png) and [paired daily profiles](../figures/daily_timing/daily_timing.png). The portfolio also has a city strip chart and two scatterplot matrices. A dot in one matrix represents a day. In the other it represents a home.

## 9. Statistics in plain language

- A **mean** uses every value. A **median** is the middle ordered value. A short spike changes the mean more than the median. We use means to average power over time and medians to describe a typical case across observations.
- The **25th and 75th percentiles** bound the middle half. Their difference is the interquartile range. A weather band shows spread in observed days, not a confidence interval for the median.
- **Spearman correlation** compares ranks. A positive value means high ranks on one measure tend to accompany high ranks on the other. A correlation of 0.62 does not mean a 62% increase.
- **Profile normalization** divides the home's mean at a clock hour by its mean daily load in that period. A ratio of 1.25 means 25% above its baseline. For weather we divide a day's mean by the home's median day.
- **Paired change** compares each home with itself. A change from 0.70 to 1.05 is 35 percentage points of baseline. It is a 50% increase relative to the starting ratio. Say which quantity you mean.

## 10. Defend the findings

**Timing.** The [seasonal comparison](Daily_Timing_Analysis.md#summer-nights) requires 30 usable days in each season. In 52 paired homes the median profile peaks at 21:00 in winter and 01:00 in summer. The Ramadan comparison uses four usable days in each of two adjacent weeks. At 04:00, relative demand rose in 47 of 51 homes. The median paired change was 34.8 percentage points. The whole-month check found 45 of 53 higher. Sehri fits this timing. We did not observe meals.

**Weather.** Across 16,357 household-days from 50 homes, city-level rank correlations between temperature and relative load range from 0.52 to 0.83. In the hottest 2 °C bin with at least 30 household-days per city, median relative load ranges from 1.55 in Islamabad to 2.37 in Peshawar. These are different temperature ranges. Test whether weather improves forecasts before using it operationally.

**Peaks.** The median hourly loss was 33.4%. Daily maxima lost 43.7% because the comparison now takes the highest hourly mean and highest minute across the usable hours of a day. These may come from different hours. For short peaks keep minute data where possible. Fifteen minutes is a storage compromise.

## 11. Privacy, accessibility and bias

An anonymous trace can still suggest when someone is home. The profile carries two rule-selected examples per household-month. The public charts credit LUMS, and the repository links to the original files. A public download does not tell us what redistribution is allowed.

The daily profile uses line styles and shapes alongside colour. The household view shows coverage and solar markers. Native selectors work with a keyboard, but some Plotly details require hover or touch. Use the static charts and captions when those controls are inaccessible.

Only eight homes are rented. Recruitment is unknown, coverage varies and the utility supplying a home may interrupt power. Solar generation can reduce grid imports. A UPS can shift recorded use into a later charging period. A measured zero cannot reveal unmet demand.

## 12. Where the code lives

| Task | Files to open |
|---|---|
| Check downloads against SHA-256 | [Source lock](../data/rewdp_sources.json) and [setup](../scripts/setup_rewdp.py) |
| Clean and aggregate | [Preprocessing](../scripts/preprocess_rewdp.py) and [rules](REWD_P_Preprocessing.md) |
| Check assumptions and show real rows | [Measurement checks](../scripts/check_measurement_definitions.py), [minute checks](../scripts/check_minute_readings.py), [examples](../scripts/print_cleaning_examples.py) |
| Tag runs and apply shared cutoffs | [Run classification](../scripts/classify_zero_runs.py) and [shared rules](../scripts/analysis_common.py) |
| Compute findings | [Reduction](../scripts/analyze_reduction.py) and [timing](../scripts/analyze_daily_timing.py) |
| Draw the charts | [Visualization handoff](Visualization_Handoff.md) and the [plot scripts](../scripts/) |

Python and pandas handle joins and grouping. PyArrow reads and writes Parquet, a column-oriented format that lets us read selected fields and filter by home. Matplotlib and seaborn draw static figures. Plotly powers the interactive charts. uv locks package versions. The manifest identifies the build and the audit counts what happened to rows.

For the full sequence, use Appendix A of the [report](../report/bijli-viz-report.pdf). To check an existing v4 release, run these from the repository root.

```sh
uv run --locked python scripts/setup_rewdp.py --local-only
uv run --locked python -m scripts.print_cleaning_examples
uv run --locked python -m unittest discover -s tests
```

## 13. Walk through the talk

| Speaker | Slide | Point and handoff |
|---|---|---|
| Maryam | Title | Ask what hourly averages miss. Give Ahsan the data question. |
| Ahsan | 1 | Trace a Skardu line. Explain unequal monitoring. |
| Ahsan | 2 | Show the overlapping days, the broken hour and the weather discrepancy. Hand Maryam the cleaned sample. |
| Maryam | 3 | Explain 1.0 before reading the curves. Point to 21:00, 01:00 and the 04:00 rise. |
| Maryam | 4 | Read one hot bin. Ask Jawad what an hourly record would hide. |
| Jawad | 5 | Compare the minute trace with the hourly steps and read the retention curve. |
| Jawad | 6 | Suggest feeder checks, forecast testing and finer metering. State the sampling limit. |
| All | Closing | Invite questions. Use backup slides only if needed. |

The [script and timings](Presentation_Outline.md#script) target 5:15. Keep the [slide PDF](../presentation/bijli-viz.pdf) open in case fonts or connectivity fail. The core talk requires no live demo.

## 14. Team responsibilities

Ahsan owns preparation, coverage and the audit. Jawad owns aggregation and peak analysis. Maryam owns the portfolio, interaction design and presentation. Everyone shares interpretation. Use the [assigned roles](PROJECT_CONTEXT.md#team-responsibilities) when explaining the split and describe your own contribution accurately.

## 15. Viva practice

### Dataset and cleaning

| # | Question | Answer |
|---|---|---|
| 1 | Why 59 homes when LUMS says 60? | Only 59 match across the unique electricity files and survey. We do not know why the advertised count differs. |
| 2 | Is the sample large enough? | It supports comparisons inside this sample. Millions of minutes still come from only 59 homes. |
| 3 | What is the primary key? | Household ID plus timestamp for a minute. Weather uses city plus hour. |
| 4 | Why remove files before rows? | Byte-identical files repeat entire records. Removing copies first avoids counting them as within-file errors. |
| 5 | Why reject nine timestamps? | They fall 41 seconds into their minutes. Rounding would assign them to unverified keys. |
| 6 | What if repeated readings agree? | Merge agreeing finite values. Conflicting values become null because we cannot choose a reliable one. |
| 7 | Why leave blanks unfilled? | Interpolation could erase a peak or create consumption during a supply interruption. |
| 8 | Why retain a high outlier? | A short real spike is exactly what the reduction study measures. Magnitude alone does not establish an error. |
| 9 | Why leave out appliance channels? | Labels and circuit groupings vary by home. An unmonitored appliance has unknown use. |
| 10 | Why keep solar energy in weather? | It approximately duplicates hourly radiation after unit conversion. We preserve the published field and omit it from analysis. |
| 11 | What was wrong with H018? | Many different readings shared minute 00. The original minute order cannot be recovered reliably. |
| 12 | Could a vacant house trigger the copied-day rule? | The check requires a complete day with at least 100 distinct readings, which rules out a flat day. |

### Zeros and coverage

| # | Question | Answer |
|---|---|---|
| 13 | Why 0.5 W? | It catches tiny positive readings that split negligible-load runs. We tested other cutoffs. Skardu was most sensitive. |
| 14 | Why 24 hours? | A full day of negligible use can dominate a comparison. We keep shorter spells, which may include ordinary interruptions. |
| 15 | What breaks a zero run? | A higher reading, missing minute, conflict or gap in time. |
| 16 | Why keep likely-cut zeros? | They describe recorded load. Excluding them would answer a different question about periods without suspected cuts. |
| 17 | How did you test coincidence? | Shift other homes' events by three and six hours either way. Same-city flat starts coincided 7.1% of the time versus 1.4% under the shifts. |
| 18 | Does a shared start prove an outage? | No. We need independent feeder logs. Cross-city gaps may reflect data collection. |
| 19 | Why require 60 minutes? | A missing minute could contain the peak. All averaging windows need the same input. |
| 20 | Why allow four hours missing per day? | Requiring all 24 loses H027, H054 and H059. Twenty keeps 87.4% of monitored days and all homes. |
| 21 | Why mark low coverage? | The reader needs to see which medians depend on relatively few observed days. |
| 22 | Why match calendar months? | Whole monitoring periods contain different mixes of summer and winter. |

### Reduction and statistics

| # | Question | Answer |
|---|---|---|
| 23 | Why aggregation instead of PCA? | We needed interpretable clock hours and kW. We can measure the cost of averaging directly. |
| 24 | Is the hourly mean the hourly peak? | No. One averages 60 values. The other takes the largest of those minute averages. |
| 25 | Why exclude zero peaks from ratios? | Both numerator and denominator would be zero. The hours still count in coverage. |
| 26 | Does averaging lose energy? | A complete interval mean multiplied by its duration preserves energy. The shape within the interval disappears. |
| 27 | Does every hour lose a third? | No. The middle half of hours retain 45.1–83.9% of their peaks. |
| 28 | Why 33.9% in the profile? | Its 31,302 positive-peak hours come from selected days. The 33.4% result uses 453,946 hours. |
| 29 | Would 15 minutes catch every spike? | No. Median retention is 85.6%. A brief surge can still disappear. |
| 30 | Did excluding long runs drive the result? | Including them moved the window medians by at most 0.21 percentage points. |
| 31 | Why stratify by city? | Equal counts keep cities with more observations from dominating the scatterplot. |
| 32 | Why Spearman? | Ranks capture a tendency to rise or fall together without assuming a straight line. |
| 33 | Why 0.62 and 0.63 for air conditioners? | The chart uses the median of monthly medians. The measurement check uses mean load across usable hours. |
| 34 | Why use a fixed seed? | Readers can reproduce the same sample using the locked environment. |

### Interpretation and design

| # | Question | Answer |
|---|---|---|
| 35 | Why compare adjacent Ramadan weeks? | It limits seasonal change. Different daily routines and weather can still matter. |
| 36 | Can you claim an iftar peak? | Evening differences change direction across comparisons. The pre-dawn rise is more consistent. |
| 37 | Why five cities for weather? | Skardu's file disagrees with station observations. We cannot verify which location it represents. |
| 38 | Why join by date? | An hour label could mark the start in one file and the end in another. |
| 39 | Why leave small bins blank? | Fewer than 30 household-days give thin support. Many homes may also share the same weather date. |
| 40 | Does the heat chart establish cause? | No. Season, holidays and daylight also change. We have no controlled intervention. |
| 41 | Why not sum all home peaks? | They can occur at different times. A feeder peak requires simultaneous readings and information about grid imports. |
| 42 | What makes the controls useful? | Switch a month to compare matched periods, then select an hour to see the spikes behind its average. |
| 43 | How did you reduce privacy risk? | Use project IDs, avoid addresses and publish limited example traces. Routines can still be inferred. |
| 44 | What would improve the study? | Recruit a broader sample, verify clock and meter definitions and compare suspected cuts with feeder records. |

## 16. Last-minute revision

Before speaking, name the unit and sample behind your number. Point to the evidence, give one plausible interpretation and say what remains uncertain.

- **Clock:** 21:00 winter, 01:00 summer, 04:00 Ramadan rise.
- **Coverage:** 60 valid minutes, 20 usable hours, 24-hour exclusion.
- **Weather:** 50 homes, five cities, 16,357 household-days.
- **Resolution:** 33.4% hourly loss, 43.7% daily maximum loss, 85.6% quarter-hour retention.
- **Limits:** small sample, uneven coverage, uncertain outages, city weather and possible backup power.
