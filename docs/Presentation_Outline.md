# Presentation outline

A slide-by-slide plan for the 12–15 minute final presentation, with speakers, timing, the visual for each slide, talking points, a live-demo script, and fallbacks. Every number is taken from the document cited beside it. The key insights and overall message in slides 10 and 12 are **proposals for the team to confirm**; the team writes the narrative together.

## Requirements covered

| Requirement ([project statement](../references/Project_Statement.pdf)) | Slides |
|---|---|
| Introduction of the dataset | 1–2 |
| Before/after cleaning | 3–4 |
| Walk through the exploratory analysis | 5–9 |
| 2–3 key insights supported by visuals | 10 |
| Overall message and narrative | 12 |
| Ethics and design awareness | 11 |
| All members contribute | Ahsan 3 min, Jawad 2.5 min, Maryam 6 min, shared 2 min |

Planned length: 13.5 minutes, which leaves a buffer inside the 12–15 minute window.

## Slides

| # | Slide | Speaker | Min | Visual |
|---|---|---|---|---|
| 1 | Title and question | Maryam | 0.5 | Portfolio header |
| 2 | The dataset | Maryam | 1 | Dataset summary table |
| 3 | Cleaning before and after | Ahsan | 2 | Audit table |
| 4 | Coverage | Ahsan | 1 | `figures/coverage/coverage.png` |
| 5 | What hourly averaging hides | Jawad | 1.5 | `figures/reduction/reduction_comparison.png` |
| 6 | When peaks are hidden | Jawad | 1 | `figures/reduction/peak_loss_heatmap.png` |
| 7 | Demo: daily profile drill-down | Maryam | 1.5 | `figures/daily_profile/index.html` |
| 8 | Demo: household comparison | Maryam | 1 | `figures/household_comparison/household_comparison_interactive.html` |
| 9 | Demo: weather association | Maryam | 1 | `figures/weather_association/weather_association_interactive.html` |
| 10 | Key insights (proposal) | All | 1.5 | Three findings with small figures |
| 11 | Ethics, accessibility, limits | Maryam | 1 | Text slide |
| 12 | Overall message (proposal) and questions | All | 0.5 | One sentence |

### 1. Title and question (Maryam, 0.5 min)

- bijli-viz: electricity demand in 59 monitored Pakistani homes.
- The question: what shapes household electricity demand, and what do summaries of it hide?

### 2. The dataset (Maryam, 1 min)

- REWD-P from the LUMS Energy Institute: whole-house load every minute in 59 homes across Islamabad, Karachi, Lahore, Multan, Peshawar and Skardu, from July 2023 to November 2024, with household details and city weather ([dataset report](REWD_P_Dataset_and_Selection_Report.md)).
- The publisher advertises 60 homes; 59 appear in both the electricity files and the metadata ([decision log](Decision_Log.md#dataset-and-scope)).
- Variable types: quantitative (load, temperature), categorical (city, household attributes), and temporal (minute to month).

### 3. Cleaning before and after (Ahsan, 2 min)

From the [full v2 audit](REWD_P_Preprocessing.md#full-v2-audit):

| Stage | Rows |
|---|---:|
| Rows across 69 original electricity files | 35,734,531 |
| After removing 10 byte-identical copies | 30,707,062 |
| Published household-minute rows | 30,376,153 |

- 9 rows recorded 41 seconds past the minute are rejected, because their minute cannot be verified.
- 7,771 minutes with disagreeing readings are set to missing with a `conflict` flag rather than averaged.
- 427,291 zero readings with every sub-circuit blank are stored as missing (`no_read`): the reading was never taken.
- Three whole-house column names become one; free-text metadata values such as `Cemeted` and `Fall Celling` map to standard labels.
- No readings are removed as outliers: the highest is 18.90 kW, and short spikes are what the reduction analysis measures ([outliers](REWD_P_Preprocessing.md#outliers)).

### 4. Coverage (Ahsan, 1 min)

- 19,397 household-days have at least 20 usable hours ([coverage](REWD_P_Preprocessing.md#coverage)).
- Most homes are monitored from November 2023 to October 2024, and most Skardu homes from July 2023 to July 2024, so comparisons match calendar months.
- H005, H025 and H027 have under half their days usable; they are marked, not dropped.

### 5. What hourly averaging hides (Jawad, 1.5 min)

From the [reduction analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides):

- Aggregating minutes to hours makes the data 59 times smaller in rows.
- In the median hour, the hourly mean is 33.3% below the minute peak; daily maxima lose 43.4%.
- A 15-minute window keeps a median 85.4% of the peak.
- Optional: open `figures/reduction/peak_retention_interactive.html` and toggle a city.

### 6. When peaks are hidden (Jawad, 1 min)

- Peak loss is highest on winter daytime hours (about 49%, December to February, 09:00 to 16:00) and lowest on summer nights (about 19%, May to September, 00:00 to 04:00) ([where and when](REWD_P_Reduction_Analysis.md#where-and-when)).
- The second reduction technique: a stratified sample of 300 days per city for the scatterplot matrix ([method](REWD_P_Reduction_Analysis.md#method)).

### 7. Demo: daily profile drill-down (Maryam, 1.5 min)

See the [demo script](#demo-script). Message: the drill-down shows, on real days, the spikes that the hourly view averages away.

### 8. Demo: household comparison (Maryam, 1 min)

Message: typical daily load differs about a hundredfold between homes, from 0.02 kW (H053) to 2.09 kW (H012), and homes are compared month by month because they were monitored over different periods ([visualization handoff](Visualization_Handoff.md#household-comparison)).

### 9. Demo: weather association (Maryam, 1 min)

Message: relative to their own typical day, homes use more on hotter days in every city (Spearman 0.51 to 0.83), and 1.5 to 2.4 times their typical day in the hottest bins ([visualization handoff](Visualization_Handoff.md#weather-association-view)).

### 10. Key insights — proposal, team to confirm (all, 1.5 min)

1. **Hourly summaries understate peaks.** A median third of each hour's peak (33.3%) disappears in the hourly mean, about half on winter daytime hours. *Jawad.*
2. **The same home uses more on hot days.** In the hottest bins, the median home uses 1.5 to 2.4 times its typical day. *Maryam.*
3. **Homes differ about a hundredfold, and appliances go with it.** Typical daily load runs from 0.02 to 2.09 kW; air conditioners have the strongest rank correlation with load (0.62). Coverage and supply cuts are shown beside every home. *Ahsan and Maryam.*

### 11. Ethics, accessibility, limits (Maryam, 1 min)

From the [design and ethics draft](Report_Visualization_and_Ethics.md):

- **Honest encoding:** zero baselines, missing data as gaps, thin data hidden and counted, days picked by rule.
- **Accessibility:** colour-vision-checked palette with shape and line cues, and alt text on the portfolio.
- **Privacy:** anonymous IDs; minute detail only for rule-picked days; no public hosting until reuse terms are confirmed.
- **Limits:** 59 homes, not a national sample; associations, not causes.

### 12. Overall message — proposal, team to confirm (all, 0.5 min)

"In these 59 homes, averages hide what matters for the grid: how unequal homes are and how sharply demand rises on hot days and within each hour. Minute-level, per-home detail changes the picture." Then questions.

## Demo script

Before the talk, run `python -m http.server -d figures 8000` from the repository root and open these tabs. The daily profile needs the server to load its data.

**Daily profile** — http://localhost:8000/daily_profile/index.html

1. Choose household **H002** (Islamabad); the month stays on **June** and the day type on **Typical day**.
2. Panel A: "The orange dashed line is the mean of each hour's highest minute; the shaded gap is what the hourly view hides."
3. Panel B shows Saturday 22 June 2024, and panel C opens on 09:00, the hour with the day's highest minute. Read the caption: the hourly view hides 63% of that hour's peak.
4. Click **20:00** in panel B: the caption shows 55% hidden.
5. Switch to **Peak day** (16 June 2024) to show the month's highest minute.

**Household comparison** — http://localhost:8000/household_comparison/household_comparison_interactive.html

1. In **All months**, point to the city grouping, a solar diamond (H026), a hollow low-coverage marker (H027), and the coverage strip.
2. Hover **H012**: 2.09 kW median, 365 usable days, 100% coverage.
3. Switch the month to **June**: the rows re-sort and 53 homes remain, because a home needs 7 usable days in the month.

**Weather association** — http://localhost:8000/weather_association/weather_association_interactive.html

1. In **Temperature: relative load**, point to the dashed line at 1 (the home's typical day) and Peshawar's rise to about 2.4.
2. Switch to **Temperature: load in kW**: the city lines separate by home size, which is why the relative scale is the default.
3. Point to the gap in Peshawar near 8 °C: bins with under 30 days are not drawn, so thin data never looks like a trend.

## Fallbacks and logistics

- The interactive views load Plotly from the internet. Check the room's network beforehand; without it, show the report PNGs in `figures/`, which carry the same content.
- Keep the server running and the three tabs open before the talk starts.
- Rehearse to time. If over, shorten slide 6 and then slide 11.

## Likely questions

| Question | Short answer | Source |
|---|---|---|
| Why is Skardu left out of the weather view? | Its weather file is far warmer and wetter than recorded for Skardu; its electricity stays in every other view. | [Skardu weather](PROJECT_CONTEXT.md#skardu-weather) |
| Why medians, not means? | Daily load is skewed; a few heavy days would pull a mean up. | [Design and ethics, §3](Report_Visualization_and_Ethics.md#3-avoiding-misleading-representations) |
| Does heat cause the extra demand? | The data shows an association: season, holidays and day length move with temperature. | [Weather view](Visualization_Handoff.md#weather-association-view) |
| How were the example days chosen? | By rule: the day closest to the month's median and the day with the month's highest minute. | [Decision log](Decision_Log.md#visualization-design) |
| Why 20 usable hours for a day? | Requiring 24 would drop two households; 20 keeps 90.2% of days and all 59 homes. | [Daily comparison](PROJECT_CONTEXT.md#daily-weather-comparison) |
| What about solar homes? | Their load is total consumption, not grid import; they are marked as diamonds. | [Decision log](Decision_Log.md#cleaning) |
| Why 59 homes, not 60? | Only 59 appear in both the electricity files and the metadata. | [Decision log](Decision_Log.md#dataset-and-scope) |
| Are zeros power cuts? | Some: flat zero runs shared by neighbouring homes are tagged as likely supply cuts, and they count as zero use. | [Zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages) |
