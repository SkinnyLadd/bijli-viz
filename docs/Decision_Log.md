# Decision log

Each row records a choice, the alternative we considered and the evidence behind our decision. Follow the link for the full method.

## Dataset and scope

| Decision | Instead of | Reason | Details |
|---|---|---|---|
| Use REWD-P | Five other candidate datasets | Minute readings let us measure what averaging hides in Pakistani homes. The raw files also needed cleaning. | [Selection report](REWD_P_Dataset_and_Selection_Report.md#4-why-rewd-p-was-selected), [alternatives](REWD_P_Dataset_and_Selection_Report.md#alternatives-considered) |
| Analyse 59 households | The 60 the publisher advertises | Only 59 distinct households exist in both the electricity files and the metadata. | [Selection report](REWD_P_Dataset_and_Selection_Report.md#32-geographic-coverage) |
| Describe associations, not causes | Causal claims about weather or outages | 59 monitored homes and observational data cannot separate weather from season, household, and schedule. | [Project context](PROJECT_CONTEXT.md#scope) |
| Use the PRECON paper (Nadeem and Arshad, 2019) as supporting evidence for meter behaviour and metadata definitions | Treating it as REWD-P documentation, or ignoring it | Same LUMS group, same metadata fields and whole-house column name, but the REWD-P pages do not cite it and REWD-P recruitment is undocumented; claims based on it say "consistent with", not "confirmed". | [Sources, S3](REWD_P_Dataset_and_Selection_Report.md#sources) |

## Reproducibility

| Decision | Instead of | Reason | Details |
|---|---|---|---|
| Pin source files by size and SHA-256 | Downloading whatever the publisher serves | Every build uses the same bytes; a changed release is detected, not silently absorbed. | [Data access](../data/DATA_ACCESS.md) |
| Locked Python 3.14 environment with uv | Unpinned installs | Identical library versions on every machine. | [Preprocessing](REWD_P_Preprocessing.md#build-a-local-release) |
| Check out text files with LF line endings | Platform-dependent line endings | Windows checkouts otherwise change the script checksums recorded in each release manifest. | [.gitattributes](../.gitattributes) |
| Build each release into a new directory | Overwriting the previous release | A failed or repeated build cannot damage a verified release. | [Preprocessing](REWD_P_Preprocessing.md#build-a-local-release) |
| Scripts print every figure the documents quote | Numbers computed once and copied | Any figure can be re-derived from the local release. | [Analysis decisions](PROJECT_CONTEXT.md#analysis-decisions), [reduction](REWD_P_Reduction_Analysis.md#run-it) |

## Cleaning

| Decision | Instead of | Reason | Details |
|---|---|---|---|
| Keep one copy of byte-identical electricity files; stop if two different files claim the same house | Merging all files | Ten exact copies (5,027,469 rows) are removed without guessing; differing copies would need a judgement the data cannot support. | [Cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) |
| Standardize three whole-house column names to `load_kw`, title-case city names, and parse house numbers from metadata | Per-file handling downstream | One consistent schema and household key across all files. | [Cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) |
| Keep the recorded clock with no timezone conversion | Converting to UTC or another zone | No source states a timezone; conversion would invent one. | [Cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) |
| Reject the 9 rows recorded 41 seconds past the minute | Rounding them to a minute | Their intended minute cannot be verified. | [Full v4 audit](REWD_P_Preprocessing.md#full-v4-audit) |
| Merge repeated readings for a minute when they agree; set disagreeing ones (7,771 minutes) to null with a `conflict` flag | Averaging or keeping the first value | There is no basis for choosing between disagreeing readings. | [Cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) |
| Preserve finite readings unless a quality rule invalidates them | Filling missing readings with zero | Missing is not "no demand"; filling would bias averages down. | [Cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) |
| An hour is eligible only when all 60 minutes are valid | Accepting partial hours | Minute and hourly values then describe exactly the same minutes. | [Cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) |
| Publish every hour bin in each household's span, including gaps | Dropping empty hours | Coverage and gaps stay visible to every analysis. | [Table definitions](REWD_P_Preprocessing.md#table-definitions) |
| Release whole-house load, not appliance channels | Adding channels for selected homes | Channels differ across homes (96 labels) and the charts compare whole-house load. | [Table definitions](REWD_P_Preprocessing.md#table-definitions) |
| Release the household metadata as a separate table (`household_metadata.parquet`) | Adding columns to `households.parquet`, or releasing only a few fields | The household comparison can explain differences (air conditioners relate most strongly to mean load); a separate table keeps hourly joins small; the release retains 43 attributes. | [Household metadata](REWD_P_Preprocessing.md#household-metadata) |
| Map each free-text metadata value to a standard label through an explicit table, and stop the build on any unmapped value or changed column | Lower-casing only, or fuzzy matching | Spelling variants (`Cemeted`, `Fall Celling`, `3 Phase`) become one category, and a new value is never silently guessed. | [Household metadata](REWD_P_Preprocessing.md#household-metadata) |
| Keep inconsistent metadata values as published and document them | Correcting household sizes or areas | The workbook gives no basis for choosing the correct value. | [Household metadata](REWD_P_Preprocessing.md#household-metadata) |
| Drop `Room Dimensions` | Parsing it | It lists one or two rooms in mixed formats, with no consistent meaning per household. | [Household metadata](REWD_P_Preprocessing.md#household-metadata) |
| Flag homes with solar panels or a net meter, and treat their `load_kw` as consumption | Treating their load as grid import | Where generation is recorded (H028, H029), the median difference between `Usage` and the circuit sum is within 0.04 kW during generation. The flag lets views show these homes separately. | [What a minute reading measures](PROJECT_CONTEXT.md#what-a-minute-reading-measures) |
| Flag zero-load runs (`zero_minutes`, `zero_run_minutes`) without removing them | Deleting or nulling zero runs | The release records the data; each analysis decides and states its own cutoff. | [Cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) |
| Count readings at or below 0.5 W as zero in zero runs (release v3) | Exact zeros only, or a 1 W or 5 W cutoff | The meter reports whole joules per minute, so spells of 0 kW broken by single 1 J readings were split into short runs (H053 ranked lowest on them). We used an EU standby threshold as a reference. Outside Skardu the number of affected household-days changes from 134 to 142 across 0.25–5 W, while Skardu is more sensitive. The 0.5 W rule keeps uncertain Skardu days at a few watts. | [Long zero-load runs](PROJECT_CONTEXT.md#long-zero-load-runs) |
| Store a whole-house 0 as missing (`no_read`) when every sub-circuit is blank, and record the sub-circuit state in `circuit_state` (release v2) | Keeping every 0 as zero load | A 0 with no sub-circuit readings may be a missing reading: its consumption is unknown. 427,291 minutes, including a 70.96-day run in H050. | [Zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages) |
| Store complete days that exactly repeat another day of the same home as missing (`repeated`), on every copy (release v4) | Keeping both copies, or keeping the May block | H039's 15–26 May and 15–26 August 2024 match in all 17,280 pairs of minutes (34,560 rows); keeping both double-counts 12 days, and nothing in the data shows which date is genuine. | [Cleaning rules](REWD_P_Preprocessing.md#cleaning-and-coverage-rules) |
| Leave hours stamped at minute 00 missing (5,338 hours in H018, H053, H058) | Spreading the readings over the hour in file order | The file order is not evidence of each reading's minute. | [Full v4 audit](REWD_P_Preprocessing.md#full-v4-audit) |
| Remove no readings as outliers | Trimming by a percentile or z-score | All readings are plausible whole-house loads (maximum 18.90 kW, none negative, no home above 6.37× its own 99.9th percentile); short spikes are the subject of the reduction analysis. | [Outliers](REWD_P_Preprocessing.md#outliers) |

## Analysis conventions

| Decision | Instead of | Reason | Details |
|---|---|---|---|
| Exclude hours touching a zero run of 24 hours or more from comparisons | A 1-, 6-, or 12-hour cutoff, or no cutoff | Excludes 3.44% of eligible hours during extended spells of uncertain cause, while keeping shorter runs that may be real supply interruptions. | [Long zero-load runs](PROJECT_CONTEXT.md#long-zero-load-runs) |
| Treat each minute reading as average power over the minute | Treating it as an instantaneous sample | Readings are whole joules per 60 seconds, and AC switch-offs pass through evenly spread partial minutes. Minute peaks are therefore lower bounds on instantaneous peaks. | [What a minute reading measures](PROJECT_CONTEXT.md#what-a-minute-reading-measures) |
| Tag zero and no-read runs with a likely cause only where evidence supports one: shared starts within a city (supply cut or outage) and shared starts across cities (collection gap), but not rain | Calling all zeros power cuts, attributing no cause, or tagging no-reads that start in rain | Pakistan had frequent outages in the period (NEPRA SAIFI 16–181 per consumer); each rule beats a shifted-time chance baseline, and runs without such evidence keep no cause. Rain was dropped: Karachi's apparent link came from one home's hours stamped at minute 00 (H018). | [Zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages) |
| Keep likely supply-cut zeros as zero in comparisons and report each home's likely-cut share | Dropping those hours as "no supply" | Meters recorded zero. The share exceeds 1% only in H055, H053 and H043. Removing tagged hours using `supply_cut_hours.parquet` cannot guarantee that every remaining hour had power. | [Zero readings and outages](PROJECT_CONTEXT.md#zero-readings-and-outages) |
| Treat weather as outdoor, city-level observations | Indoor readings | Wind, precipitation, solar radiation, and UV cannot be indoor measurements. | [Weather source](PROJECT_CONTEXT.md#weather-source) |
| Use °C and Pakistan Standard Time | Leaving units and clock unresolved | Temperature ranges, dew point, solar peaks, and evening load rises all fit °C and local time; UTC would put the solar peak near 07:00. | [Units and clock](PROJECT_CONTEXT.md#weather-units-and-clock-alignment) |
| Compare weather and electricity by day | Joining hour by hour | Weather hour labels most likely mark interval ends; daily averages reduce the impact of an hour’s offset. | [Units and clock](PROJECT_CONTEXT.md#weather-units-and-clock-alignment) |
| A household-day counts with at least 20 of 24 usable hours | Requiring all 24 hours | All 24 would drop three households (H027, H054 and H059) entirely; 20 keeps 87.4% of days and all 59 homes. | [Daily comparison](PROJECT_CONTEXT.md#daily-weather-comparison) |
| Exclude Skardu from the weather view only | Keeping it, or blaming altitude | The file’s January lows disagree with PMD observations and annual rainfall is unusually high; the data cannot show where the values come from, so no cause is claimed. | [Skardu weather](PROJECT_CONTEXT.md#skardu-weather) |
| Share common rules in one module (`scripts/analysis_common.py`) | Each script re-coding the cutoffs and colours | Shared thresholds stay consistent across views. | [Design notes](Report_Visualization_and_Ethics.md#26-shared-rules-and-slide-versions) |
| Keep all households in comparisons, show coverage beside them, match calendar months, and mark H005, H025, H027, H053 as low-coverage | Dropping homes below 50% coverage, or a common Nov 2023–Jun 2024 window | Differing monitoring periods shift city means more (6–22%) than the four low-coverage homes (up to 7%); a common window would drop a third of the days and most of summer. | [Uneven coverage](PROJECT_CONTEXT.md#uneven-coverage) |
| Drop the weekday-versus-weekend fallback view | Keeping it as a substitute | It was only needed if weather units and clock stayed unresolved. | [Team responsibilities](PROJECT_CONTEXT.md#team-responsibilities) |
| Compare hourly timing within each home, relative to its own mean, and test Ramadan against the week before | Pooling absolute load across homes, or comparing with weeks after Eid | Typical loads differ about 45-fold; the week before differs least in season, and all of Ramadan against the four weeks before gives the same 04:00 rise. | [Daily timing](Daily_Timing_Analysis.md#method) |

## Data reduction

| Decision | Instead of | Reason | Details |
|---|---|---|---|
| Aggregate minutes to hours as the main reduction technique | Sampling or PCA alone | It matches how the views summarize the data, and its cost (hidden peaks) can be measured exactly. | [Method](REWD_P_Reduction_Analysis.md#method) |
| Compare 1-, 5-, 15-, 30-, and 60-minute windows | Only minute versus hour | Shows how quickly peaks fade, and that 15 minutes is a usable middle option. | [Results](REWD_P_Reduction_Analysis.md#what-averaging-hides) |
| Clock-aligned blocks | Sliding windows | A block peak is exactly what the hour would show if stored at that resolution. | [Method](REWD_P_Reduction_Analysis.md#method) |
| Compute peak-loss ratios only for hours with a positive peak | Including all-zero hours | An all-zero hour has no peak to lose; 4,119 such hours are counted separately. | [Method](REWD_P_Reduction_Analysis.md#method) |
| Report results with and without the zero-run exclusion | Reporting one version | Shows the exclusion does not drive the result (medians differ by at most 0.21 percentage points, quartiles by at most 0.85). | [Results](REWD_P_Reduction_Analysis.md#what-averaging-hides) |
| Stratified sample of 300 days per city (seed 366) for the household-day scatterplot matrix | Plotting all 18,781 days, or a simple random sample | Prevents overplotting and gives each city equal weight; it is also the second reduction technique. | [Method](REWD_P_Reduction_Analysis.md#method) |
| Skip PCA | PCA on 24-hour profiles | Aggregation and sampling meet the reduction requirement. | — |
| Pick the example day by rule (closest to the median loss) | Choosing a striking day by eye | Avoids cherry-picking; the example is typical by construction. | [Results](REWD_P_Reduction_Analysis.md#what-averaging-hides) |
| Report timings as machine-specific and rely on row and memory ratios | Quoting timings as fixed facts | Timings vary between runs; row and memory counts do not. | [Size and speed](REWD_P_Reduction_Analysis.md#size-and-speed) |

## Visualization design

| Decision | Instead of | Reason | Details |
|---|---|---|---|
| matplotlib and seaborn for static figures, Plotly for interactive ones | One library for everything | These are the course lab libraries; Plotly's static export would need a Chrome install. | [Run it](REWD_P_Reduction_Analysis.md#run-it) |
| Colourblind-validated colours; scatterplot matrices in one hue | Colouring scatter points by six cities | Six city colours cannot be told apart in a scatter plot by readers with colour-vision deficiency; cities are compared by position in the city strip chart. | [General comparison](REWD_P_Reduction_Analysis.md#general-comparison) |
| Logarithmic load axes in the household-day matrix, with near-zero days omitted and counted on the figure | Linear axes | A few near-zero days otherwise flatten the main cloud; the figure states how many it omits. | [General comparison](REWD_P_Reduction_Analysis.md#general-comparison) |
| Coverage as a household-by-day state grid | A bar of coverage percentages per household | Shows when data is missing, not only how much, so differing monitoring periods and long gaps are visible. | [Coverage](REWD_P_Preprocessing.md#coverage) |
| Coverage day states ranked usable, long zero-load run, partial, gap | Showing raw eligible-hour counts | Each state maps to a rule the analyses apply, so the chart shows exactly which days enter comparisons. | [Coverage](REWD_P_Preprocessing.md#coverage) |
| Fix random seeds for sampling and plot jitter | Unseeded randomness | Re-running a script reproduces the same figure file. | [Reduction method](REWD_P_Reduction_Analysis.md#method) |
| Every figure footnotes its sample, exclusions, and source | Unlabelled filtering | Readers can see what each figure covers. | [Figures](../figures/) |
| Household comparison summarizes each home by its median daily mean load per calendar month, then the median of those monthly medians | One mean over all of a home's days | Homes were monitored over different periods; taking each month first keeps a home monitored mostly in summer from outranking one monitored in winter. | [Design notes](Report_Visualization_and_Ethics.md#22-household-comparison) |
| A single-month comparison includes homes with at least 7 usable days in that month | Any home with one day in the month | A median of one or two days is too noisy to rank; 7 days keeps 50 to 56 of 59 homes in every month, and the view states how many. | [Design notes](Report_Visualization_and_Ethics.md#22-household-comparison) |
| Dot-and-range rows grouped by city, with coverage beside them | A boxplot per home | 59 boxplots are hard to read; a median dot and one bar per home stay legible, and city colours sit on adjacent rows where they can be told apart. | [Design notes](Report_Visualization_and_Ethics.md#22-household-comparison) |
| Weather view shows load relative to each home's median day by default, with kW as an option | Absolute kW only | Typical loads vary about 45-fold. Dividing by each home's median puts days on a common scale. | [Design notes](Report_Visualization_and_Ethics.md#23-weather-association) |
| Bin days into 2 °C bins per city and leave bins with under 30 days as gaps | A scatter of all 16,357 days, or a fitted curve | Medians and middle-50% bands stay readable; the gap rule keeps a handful of days from looking like a trend, and hover gives each bin's days and homes. | [Design notes](Report_Visualization_and_Ethics.md#23-weather-association) |
| Include dew point beside temperature, in °C | Temperature only | Dew point measures humidity on the same inferred °C scale as temperature, whose units are resolved; the other weather fields remain unresolved. | [Units and clock](PROJECT_CONTEXT.md#weather-units-and-clock-alignment) |
| Portfolio page in walk-through order (coverage, daily profile, peak loss, peak timing, household comparison, weather), with `figures/` as the site root | A list of figure files, or a build tool | The order moves from what data exists to how demand varies. Relative links keep the portfolio usable when served from the extracted folder. | [Design notes](Report_Visualization_and_Ethics.md#25-portfolio-page) |
| Interactive chart: legend toggles cities, hover shows the value and number of hours | Decorative interactivity | Each control answers a question (how does a city compare, how much data is behind it). | [Results](REWD_P_Reduction_Analysis.md#what-averaging-hides) |
| Daily load profile as a static page (Plotly.js and pre-computed JSON) | A Dash app reading the minute table on demand | Static files can be hosted without a Python server, and the view does not need the 260 MB minute table at run time. | [Design notes](Report_Visualization_and_Ethics.md#21-daily-load-profile-with-peak-drill-down) |
| Ship minute detail only for two rule-picked days per household-month (typical: daily mean closest to the month's median; peak: holds the month's highest minute) | Every monitored day, or days chosen by eye | Detailed traces expose household routines, so the page shows only what the question needs; picking by rule avoids cherry-picking. | [Design notes](Report_Visualization_and_Ethics.md#21-daily-load-profile-with-peak-drill-down) |
| Publish the site, crediting REWD-P on every chart and linking to the publisher's download page | Keeping it private until a licence is confirmed | The publisher and the FAIR Forward listing describe the data as open-source but name no licence. The site re-hosts no original files, and the publisher already makes the full minute data public. | [Design and ethics, §5](Report_Visualization_and_Ethics.md#5-ethical-considerations) |
| Public website in `site/` as plain HTML, CSS and JavaScript, hosted on Cloudflare Pages | Publishing the `figures/` portfolio as it is, or a framework with Plotly | One finding per screen reads well on a phone, and the pages load nothing from other sites. The portfolio stays as the full set of views. | [Website](../README.md#website) |
| Typical profiles by calendar month, pooling July 2023 to November 2024 | Separate profiles per year-month | Most households have one year of each month; pooling keeps one profile per month for every household, and the page states that July to November combine two years. | [Design notes](Report_Visualization_and_Ethics.md#21-daily-load-profile-with-peak-drill-down) |

## Open decisions

| Question | Options | Where raised |
|---|---|---|
| The meter model and the timestamp convention; which zeros are confirmed outages | Not stated by the publisher; the earlier PRECON dataset (S3) used eGauge meters. Outages may appear as both no-reads and flat zeros, and the zero-run tags give likely causes only | [Unresolved definitions](PROJECT_CONTEXT.md#unresolved-measurement-definitions) |
