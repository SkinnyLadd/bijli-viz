# Daily timing analysis

## Question

When in the day do homes use electricity, and how does that change in Ramadan and in summer? Supply and load shedding are scheduled by the hour, so a shift in timing matters as much as a change in level.

## Run it

Build the [v4 release](REWD_P_Preprocessing.md#build-a-local-release), then run:

```sh
uv run --locked python -m scripts.analyze_daily_timing
```

The [script](../scripts/analyze_daily_timing.py) prints every figure below. `uv run --locked python -m scripts.plot_daily_timing` draws the chart.

![Typical home's day: winter against summer, and the week before Ramadan against its first week](../figures/daily_timing/daily_timing.png)

## Method

- Days are usable household-days, as in every other view: at least 20 usable hours ([analysis decisions](PROJECT_CONTEXT.md#analysis-decisions)).
- A home's profile is its mean load at each clock hour over the chosen days, divided by its mean daily load over the same days. A value of 1.25 at 04:00 means that hour ran 25% above the home's average hour.
- Each home is compared with itself, so homes with high baseline use do not dominate. A change of 10 points means the hour moved by 10% of the home's daily mean.
- The typical home's profile is the median across homes at each hour.

## Ramadan

In Pakistan, the first fast of Ramadan 2024 was on 12 March ([Daily Pakistan](https://en.dailypakistan.com.pk/19-Mar-2024/met-office-reveals-possible-date-for-eidul-fitr-2024-in-pakistan)) and Eid al-Fitr began on 10 April ([Geo News](https://www.geo.tv/latest/537788-eid-ul-fitr-2024-govt-announces-4-day-holiday)). The main comparison is the first week of fasting (12–18 March) against the week before (5–11 March), for the 51 homes with at least 4 usable days in each. A week apart, the two differ little in season. The check compares all of Ramadan (12 March to 9 April) with the four weeks before, for 53 homes with at least 8 usable days in each.

| Hour | First week: homes higher | Median change (points) | Whole month: homes higher | Median change (points) |
|---|---:|---:|---:|---:|
| 03:00 | 42 of 51 | +11.4 | 42 of 53 | +23.6 |
| 04:00 | 47 of 51 | +34.8 | 45 of 53 | +36.1 |
| 05:00 | 38 of 51 | +16.9 | 44 of 53 | +21.1 |
| 06:00 | 22 of 51 | −5.6 | 24 of 53 | −1.1 |
| 19:00 | 19 of 51 | −13.4 | 19 of 53 | −7.1 |

At 04:00, relative load rose in 47 of 51 homes. The median change across all 51 was 34.8 percentage points of the daily mean. This fits sehri, the meal eaten before the fast begins at dawn. Evening hours change less consistently: 18:00 rises in the first week (31 of 51 homes) but falls over the whole month (22 of 53), so the analysis claims no effect around iftar, the meal at sunset.

The rise sits at 03:00–05:00 on the recorded clock. On a UTC clock the same meal would appear around 22:00–00:00, so this supports reading the electricity timestamps as Pakistan time ([units and clock](PROJECT_CONTEXT.md#weather-units-and-clock-alignment)).

## Summer nights

52 homes have at least 30 usable days in both winter (December to February) and summer (June to August).

- From 00:00 to 04:59, the median home runs at 0.73 of its daily mean in winter and 1.14 in summer. Relative night load is higher in summer in 49 of 52 homes, by a median of 43.9 points.
- The typical home's highest hour moves from 21:00 in winter (1.22 times its daily mean) to 01:00 in summer (1.20).

| Group | Homes | Winter peak hour | Height | Summer peak hour | Height |
|---|---:|---:|---:|---:|---:|
| All | 52 | 21:00 | 1.22 | 01:00 | 1.20 |
| Islamabad | 9 | 14:00 | 1.35 | 23:00 | 1.17 |
| Karachi | 10 | 21:00 | 1.15 | 01:00 | 1.41 |
| Lahore | 8 | 19:00 | 1.36 | 22:00 | 1.25 |
| Multan | 10 | 14:00 | 1.32 | 00:00 | 1.20 |
| Peshawar | 9 | 20:00 | 1.56 | 22:00 | 1.28 |
| Skardu | 6 | 21:00 | 1.36 | 04:00 | 1.20 |

In summer, every city except Skardu peaks between 22:00 and 01:00. Night-time cooling is a plausible reason, which the data do not test.

## Limitations

- These are associations. Season, school terms, and holidays change with the calendar, and the comparisons do not control for weather.
- Profiles use hourly means, which hide short peaks ([reduction analysis](REWD_P_Reduction_Analysis.md#what-averaging-hides)); these profiles identify an hour, while its highest minute can be larger.
- Skardu's profiles rest on 6 homes and on frequent [likely supply cuts](PROJECT_CONTEXT.md#zero-readings-and-outages), so its peak hours describe when power and demand met, not demand alone.
- The 59 homes are monitored households, not a national sample.
