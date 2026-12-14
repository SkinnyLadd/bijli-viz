# Presentation outline

Six core slides, plus a title and a closing slide, in about 5 minutes 15 seconds. Each slide has a headline that states the finding, one chart, and a short script. Every number comes from the document linked beside it.

**Audience.** People who plan Pakistan's electricity supply: distribution companies, the regulator, and smart-meter programmes. Every finding ends in something they could check or change.

**Message.** Plan for the minute, not the hour: home demand peaks at midnight in summer and before dawn in Ramadan, and hourly data hides a third of each peak.

**Deck.** [`presentation/bijli-viz.pptx`](../presentation/bijli-viz.pptx), with a [PDF copy](../presentation/bijli-viz.pdf) for machines without the Bahnschrift font. The speaker notes are the script below. `presentation/build_deck.js` drew the first version from `figures/slides/` and this outline (`npm install`, then `npm run build`, in `presentation/`); a rebuild overwrites edits made in PowerPoint, so once the deck is edited by hand, edit it there.

## Requirements covered

| Requirement ([project statement](../references/Project_Statement.pdf)) | Where |
|---|---|
| Introduction of the dataset | Slide 1 |
| Cleaning, before and after | Slide 2; backup B1 |
| Exploratory analysis | Slides 3–5 |
| 2–3 key insights with visuals | Slides 3, 4, 5, summed up on slide 6 |
| Overall message | Closing slide |
| Ethics and design awareness | Slide 6 (limits); questions 5–7 |
| All members contribute | Ahsan 2:00, Maryam 1:50, Jawad 1:15, all 0:10; each answers planted questions |

## Slides

| # | Headline | Chart | Speaker | Time |
|---|---|---|---|---|
| Title | When Pakistan's homes peak | — | Maryam | 0:15 |
| 1 | 59 homes, 6 cities, a reading every minute | `figures/slides/overview.png` | Ahsan | 0:45 |
| 2 | Three times the data misled us | `figures/slides/copied_days.png` | Ahsan | 1:15 |
| 3 | Peaks move: past midnight in summer, before dawn in Ramadan | `figures/slides/daily_timing.png` | Maryam | 1:00 |
| 4 | Hot days push homes to 1.6–2.4 times their normal day | `figures/slides/weather_association.png` (temperature row only) | Maryam | 0:35 |
| 5 | Hourly data hides a third of every peak | `figures/slides/reduction_comparison.png` | Jawad | 0:30 |
| 6 | What planners should check | Three actions; a small clock marks 01:00 and 03:00–05:00 | Jawad | 0:45 |
| Closing | Plan for the minute, not the hour | — | All | 0:10 |

Slide text: the headline and at most three short labels; the script carries the rest. A number on a slide is one the chart shows or the script says.

## Script

About 520 spoken words: about 5 minutes at a presenting pace, plus slide changes.

### Title (Maryam)

"We looked at one question: when do Pakistan's homes actually use electricity? And we're telling it to the people who plan the supply."

### 1. The dataset (Ahsan)

"This is REWD-P, from the LUMS Energy Institute. Fifty-nine homes in Islamabad, Karachi, Lahore, Multan, Peshawar and Skardu. Each line here is one home, recording its electricity use every minute, from July 2023 to November 2024. That's over 29 million readings. We also have a survey of every home, covering people, rooms and appliances, and hourly weather for each city. Most Skardu homes started and stopped earlier, so we always compare homes month by month."

Sources: [coverage](REWD_P_Preprocessing.md#coverage), [table definitions](REWD_P_Preprocessing.md#table-definitions).

### 2. What the data hid (Ahsan)

"Most of the cleaning was catching the data misleading us. Three times stand out.

Karachi looked like the one city where rain cuts the power: its blank readings started in rainy hours almost five times as often as it rains. All of that came from one house, H018, whose meter export broke for two and a half weeks in the monsoon.

Another house, H039, lived the same twelve days twice. This is May and August drawn on top of each other. They match minute for minute, 17,280 minutes, then split apart.

And Skardu's weather file says January highs averaged almost 16 degrees. The Met Office named Skardu the coolest station in Pakistan that month.

So we store copies and broken hours as missing, not zero, the same as the 427,291 readings that were never taken."

Sources: [zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages), [cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules), [Skardu weather](PROJECT_CONTEXT.md#skardu-weather).

### 3. When homes peak (Maryam)

"This is a typical home's day, from noon to noon. Each home is measured against its own average hour, so big and small homes count the same.

In winter, the peak comes at 9 pm. In summer it moves to 1 am, and night-time use rises in 49 of 52 homes.

On the right is Ramadan. A new bump appears at 4 am: sehri, the meal before the fast. In the first week, 47 of 51 homes used more at 4 am than the week before. The typical home went from two-thirds of an average hour to a full one."

Source: [daily timing analysis](Daily_Timing_Analysis.md).

### 4. Heat (Maryam)

"Then there's heat. On the hottest days, a home uses 1.6 to 2.4 times its normal day, in all five cities we could check. Skardu is left out because of that weather file. Homes also differ about 45-fold, and the number of air conditioners goes with that more closely than anything else we tested."

Sources: [weather association view](Visualization_Handoff.md#weather-association-view), [household comparison](Report_Visualization_and_Ethics.md#22-household-comparison).

### 5. What averages hide (Jawad)

"This is one ordinary day in an Islamabad home. Blue is every minute; orange is the hourly average. Every one of those spikes disappears into its hour. On the right, across all homes: an hourly average keeps only two-thirds of each hour's peak. Fifteen-minute data keeps 86%."

Source: [reduction analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides).

### 6. What planners should check (Jawad)

"So what should planners check? In summer, test peak-hour windows and load-shedding schedules against midnight, and in Ramadan against 3 to 5 am. Treat a heat forecast as a demand forecast. And store smart-meter data every 15 minutes or finer, because hourly data hides a third of the peak.

One caveat: these are 59 monitored homes, not a national sample, and the patterns we've shown are associations. They don't prove cause."

### Closing (all)

"Plan for the minute, not the hour. Thank you, we're happy to take questions."

## Questions to give other groups

Hand each group one question, word for word. Each answer takes about 20 seconds and, where marked, opens a backup slide.

| # | Question | Answers | Answer |
|---|---|---|---|
| 1 | "How do you know the Ramadan rise isn't just the season changing?" | Maryam | "We compared the first week of Ramadan with the week right before it, so the season barely moves. 47 of 51 homes rose at 4 am. Over the whole month against the four weeks before, it's 45 of 53." |
| 2 | "Can you actually see load-shedding in the data?" | Ahsan | "In Skardu, yes. Neighbouring homes drop to zero within two minutes of each other, mostly in winter, with February 2024 the worst month. In the other cities a cut most likely switches the meter off, so it shows up as a blank reading, and we can't tell it apart from other gaps." (B2) |
| 3 | "How did you catch the copied days?" | Ahsan | "We compared every complete day of each home with its other days. Only H039 matched: twelve days, all 17,280 minutes identical, while the days after them don't match at all. We can't tell which copy is real, so both are stored as missing." |
| 4 | "Who would use these findings?" | Jawad | "People who plan supply: distribution companies, the regulator, and anyone rolling out smart meters. And anyone reusing this dataset, because now they know its traps." |
| 5 | "Does heat cause the extra use?" | Maryam | "We can't prove that. Each home is compared with its own normal day, which removes home size, but season and holidays move with temperature too, so we call it an association." |
| 6 | "Are 59 homes enough to say anything about Pakistan?" | Jawad | "Not for the whole country. These are monitored homes in six cities. That's why our recommendations say 'check', not 'change'." |
| 7 | "How did you make sure the charts don't mislead?" | Maryam | "Load axes start at zero, and missing data is drawn as a gap, not as zero. We checked the colours for colour blindness, and every series also differs by line style or marker, so nothing depends on colour alone." |

### Backup slides

After the closing slide, for questions only.

| # | Slide | Chart | Supports |
|---|---|---|---|
| B1 | Cleaning before and after | Audit table from [Full v4 audit](REWD_P_Preprocessing.md#full-v4-audit) | Cleaning questions |
| B2 | Supply cuts in Skardu | Flat-zero minutes by month ([zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages)) | Question 2 |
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
- Rehearse to time. If over, cut the 45-fold sentence on slide 4 first, then the survey sentence on slide 1.
