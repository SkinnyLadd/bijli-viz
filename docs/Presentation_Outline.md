# Presentation outline

Six core slides plus the title and closing take about 5 minutes 15 seconds. Keep the five backup slides for questions.

**Audience.** People who plan Pakistan's electricity supply: distribution companies, the regulator, and smart-meter programmes. The final slide gives planners three checks to run locally.

**Message.** The typical profile peaks at 01:00 in summer. Relative load rises at 04:00 in Ramadan. Hourly averaging hides a median 33.4% of the minute peak.

**Deck.** [`presentation/bijli-viz.pptx`](../presentation/bijli-viz.pptx), with a [PDF copy](../presentation/bijli-viz.pdf) for machines without the Bahnschrift font. The speaker notes are the script below. In `presentation/`, run `npm ci` then `npm run build`. The [builder](../presentation/build_deck.js) reads the eight script sections below and the chart files. Check for manual PowerPoint edits before rebuilding, then export the updated deck as PDF.

## Requirements covered

| Requirement ([project statement](../references/Project_Statement.pdf)) | Where |
|---|---|
| Introduction of the dataset | Slide 1 |
| Cleaning, before and after | Slide 2; backup B1 |
| Exploratory analysis | Slides 3–5 |
| 2–3 key insights with visuals | Slides 3, 4, 5, summed up on slide 6 |
| Overall message | Closing slide |
| Ethics and design awareness | Slide 6 (limits); questions 5–7 |
| All members contribute | Ahsan 2:00, Maryam 1:50, Jawad 1:15, all 0:10; each takes questions |

## Slides

| # | Headline | Chart | Speaker | Time |
|---|---|---|---|---|
| Title | When Pakistan's homes peak | — | Maryam | 0:15 |
| 1 | 59 homes, 6 cities, a reading every minute | `figures/slides/overview.png` | Ahsan | 0:45 |
| 2 | How we caught three data problems | `figures/slides/copied_days.png` | Ahsan | 1:15 |
| 3 | Summer peaks at 1 am. Demand rises at 4 am in Ramadan | `figures/slides/daily_timing.png` | Maryam | 1:00 |
| 4 | On the hottest days, median load reaches 1.6–2.4× normal | `figures/slides/weather_association.png` (temperature row only) | Maryam | 0:35 |
| 5 | Hourly averages hide a third of the typical peak | `figures/slides/reduction_comparison.png` | Jawad | 0:30 |
| 6 | What planners should check | Three actions; a small clock marks 01:00 and 03:00–05:00 | Jawad | 0:45 |
| Closing | When do short peaks matter? | — | All | 0:10 |

The slide numbers above exclude the title. The speaker notes follow the eight script sections below.

## Script

About 580 words. Allow five minutes for speech at roughly 116 words per minute and 15 seconds for transitions.

### Title (Maryam)

"What time do homes in Pakistan use the most electricity? We studied minute readings to see what a planner might miss in an hourly average."

### 1. The dataset (Ahsan)

"Each line here represents one home. The LUMS Energy Institute published these readings as REWD-P. They cover 59 homes across Islamabad, Karachi, Lahore, Multan, Peshawar and Skardu.

The first readings are from July 2023 and the last from November 2024. Look at Skardu at the bottom. Most of those lines end earlier, so comparing entire records would give the cities different mixes of seasons.

We have over 29 million valid minute readings, a household survey and hourly weather for each city."

Sources: [coverage](REWD_P_Preprocessing.md#coverage), [table definitions](REWD_P_Preprocessing.md#table-definitions).

### 2. What the data hid (Ahsan)

"Look at the blue and orange lines. They're May and August in the same Multan home. For twelve days you can only see one line. All 17,280 minutes match exactly. After that they split. We couldn't tell which dates were right, so we marked both copies as missing.

In Karachi, gaps seemed almost five times as likely to start in rain as we'd expect from the share of rainy hours. One home accounted for 389 of the 391 gaps we checked. Its export had put entire hours of readings under a single timestamp. That undermined the rain explanation.

Skardu's weather file put average January highs near 16 degrees. Its lows also disagreed with the Met Office. We left Skardu out of the weather comparison and kept its electricity readings.

We also treated a zero with every circuit blank as missing. That affected 427,291 minutes."

Sources: [zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages), [cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules), [Skardu weather](PROJECT_CONTEXT.md#skardu-weather).

### 3. When homes peak (Maryam)

"Read these charts from noon to noon. One on the vertical axis means the home's average load for that period. We put each home on its own scale, then took the median at each hour so that large homes wouldn't dominate.

On the left, the winter peak is at nine in the evening. In summer it moves to one in the morning. Relative night use rose in 49 of 52 homes.

On the right, compare the first week of Ramadan with the week before. At four in the morning, around sehri, relative load rose in 47 of 51 homes. The typical profile went from about two thirds of its daily average to roughly the average."

Source: [daily timing analysis](Daily_Timing_Analysis.md).

### 4. Heat (Maryam)

"Here each dot groups days in a two-degree temperature range. One means a typical day for that home. In the hottest groups with enough observations, median load ranged from about 1.6 times normal in Islamabad to 2.4 in Peshawar.

Homes themselves differed about 45-fold. Among the attributes we checked, air conditioner count had the strongest association with typical load."

Sources: [weather association view](Report_Visualization_and_Ethics.md#23-weather-association), [household comparison](Report_Visualization_and_Ethics.md#22-household-comparison).

### 5. What averages hide (Jawad)

"On the left, blue shows one Islamabad home's minute readings. The orange steps show hourly means. Look at the spikes that disappear.

On the right we repeat the comparison across all homes. The hourly mean keeps about two thirds of the highest minute in the median case. Fifteen-minute blocks keep about 86 percent."

Source: [reduction analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides).

### 6. What planners should check (Jawad)

"Before changing peak tariffs or load-shedding schedules, check whether local feeders also see high demand around one in the morning in summer and before dawn in Ramadan.

Test whether adding temperature improves demand forecasts. And where short peaks matter, keep readings at least every fifteen minutes.

We have 59 homes, so we can't generalise to Pakistan. Season and holidays also change with temperature. We can see that hotter days tend to have higher loads, but we can't isolate the effect of heat."

### Closing (all)

"Our takeaway for planners is to check when homes peak and how much the averaging window hides. Thank you. Questions?"

## Questions to give other groups

Give each group one question as written. Allow about 20 seconds per answer. Use the backup slide where indicated.

| # | Question | Answers | Answer |
|---|---|---|---|
| 1 | "How do you know the Ramadan rise isn't just the season changing?" | Maryam | "We compared the first week of Ramadan with the week right before it, so the season barely moves. 47 of 51 homes rose at 4 am. Over the whole month against the four weeks before, it's 45 of 53." |
| 2 | "Can you actually see load-shedding in the data?" | Ahsan | "We see likely cuts, especially in Skardu. We look for two homes in a city going flat within two minutes of each other for at least 15 minutes each. The backup chart counts all flat zeros. Confirming a cut would take feeder records." (B2) |
| 3 | "How did you catch the copied days?" | Ahsan | "We compared each complete day with at least 100 distinct readings with its other days. Only H039 matched: twelve days, all 17,280 minutes identical, while the days after them don't match at all. We can't tell which copy is real, so both are stored as missing." |
| 4 | "Who would use these findings?" | Jawad | "People who plan supply: distribution companies, the regulator, and anyone rolling out smart meters. And anyone reusing this dataset, because now they know its traps." |
| 5 | "Does heat cause the extra use?" | Maryam | "We can't prove that. Each home is compared with its own normal day, which accounts for differences in baseline use, but season and holidays move with temperature too, so we call it an association." |
| 6 | "Are 59 homes enough to say anything about Pakistan?" | Jawad | "Not for the whole country. These are monitored homes in six cities. That's why our recommendations say 'check', not 'change'." |
| 7 | "How did you make sure the charts don't mislead?" | Maryam | "Load bars start at zero. Gaps show missing observations. The profile uses different line styles, the household chart uses marker shapes and the weather view labels each city separately." |

### Backup slides

After the closing slide, for questions only.

| # | Slide | Chart | Supports |
|---|---|---|---|
| B1 | Cleaning before and after | Audit table from [Full v4 audit](REWD_P_Preprocessing.md#full-v4-audit) | Cleaning questions |
| B2 | Flat zeros in Skardu | Flat-zero minutes by month ([zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages)) | Question 2 |
| B3 | When peaks are hidden | `figures/reduction/peak_loss_heatmap.png` | Follow-ups on slide 5 |
| B4 | Homes compared | `figures/household_comparison/household_comparison.png` | Follow-ups on slide 4 |
| B5 | Coverage | `figures/coverage/coverage.png` | Questions on gaps and missing data |

### Other likely questions

| Question | Short answer | Source |
|---|---|---|
| Why medians, not means? | Daily load is skewed; a few heavy days would pull a mean up. | [Design and ethics, §3](Report_Visualization_and_Ethics.md#3-avoiding-misleading-representations) |
| Why 20 usable hours for a day? | Requiring 24 would drop three households (H027, H054 and H059); 20 keeps 87.4% of days and all 59 homes. | [Daily comparison](PROJECT_CONTEXT.md#daily-weather-comparison) |
| What about solar homes? | Their load is total consumption, not grid import; they are marked separately. | [Decision log](Decision_Log.md#cleaning) |
| Why 59 homes, not 60? | Only 59 appear in both the electricity files and the metadata. | [Decision log](Decision_Log.md#dataset-and-scope) |
| Is the data private? | Homes appear only as anonymous IDs. Minute traces reveal routines, so minute detail is shown only for rule-picked days. LUMS publishes the data as open-source; every chart credits them. | [Design and ethics, §5](Report_Visualization_and_Ethics.md#5-ethical-considerations) |

## Logistics

- No live demo. All charts are static images, so the talk does not depend on the room's network.
- Rehearse to time. If over, cut the 45-fold sentence on slide 4 first, then the survey reference on slide 1.
