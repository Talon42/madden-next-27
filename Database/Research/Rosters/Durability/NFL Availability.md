# Modern NFL availability, 2022–24

**Use this to compare injury unavailability, not to set INJ ratings directly.** This benchmark measures reported injury and supported absence against observed NFL roster opportunities. It does not measure every medically diagnosed injury, the in-game incidence rate, chance of injury per snap, or absence for other reasons.

## Sources and reproducibility

Run `python -B "Database/Research/Rosters/Durability/nfl_availability.py"` from the Madden Mods root. Add `--download` to fetch the published datasets into the ignored `Research Data` folder and write their URLs, sizes and SHA-256 values. Without download the script uses cached files; the three PFR snap files can also come from the existing career-stat cache. Outputs are [NFL Availability 2022-24.csv](NFL%20Availability%202022-24.csv) and [NFL Availability Spells 2022-24.csv](NFL%20Availability%20Spells%202022-24.csv). Sources: [nflverse injury reports](https://nflreadr.nflverse.com/reference/load_injuries.html), [weekly rosters](https://nflreadr.nflverse.com/reference/load_rosters_weekly.html), [played schedule](https://nflreadr.nflverse.com/reference/load_schedules.html), and [PFR snap counts via nflverse](https://nflreadr.nflverse.com/reference/load_snap_counts.html). The [published NGS status examples](https://github.com/nflverse/nflreadr/issues/232) distinguish R01 (injured reserve) and R48 (injured reserve/designated for return) from retirement, injury/illness outside football, practice squad reserve, PUP and suspensions. As an independent methodology comparison, [The Injury Report](https://lucasseehafer.github.io/the-injury-report/nfl/) uses official gamebooks and consecutive body-region listings; its defined episodes are not identical to this study's observed absences.

## What is counted

1. Join 2022, 2023 and 2024 completed **regular-season** games and weekly roster snapshots by season/week/team. Of 816 expected games, 815 were played: 2022 BUF–CIN was canceled. A team bye is not a player-game opportunity. Join reports by GSIS player ID and game participation by PFR player ID, with unique eligible club per player/league week. Opening preseason, playoffs, practice squad, cut/free-agent, retired, exempt, suspended, PUP and NFI rows are outside this exact panel definition; players may enter, exit, or change club.
2. **Denominator:** active/inactive weekly NFL roster rows (`ACT/INA`, active/inactive roster subcodes only) **plus injured-reserve rows** (`RES:R01/R48`) on a played game, with both player IDs. An IR row with a recorded snap is excluded as contradictory (none in this extraction). Do not include active/designated-return R48 as IR. Position is the depth-chart position (OT/LT/RT pooled as OT, OG variants as OG, DE distinct from DT/NT, LB variants pooled, FS/SS pooled); DB is a small nonspecific bucket. Report rows tied to 170 excluded opportunities are not forced into the panel.
3. **Report** counts unique roster player-games on the game status report with a physical reason. Keep latest dated row for duplicate reports. **Practice only** counts physical practice-report reason without a physical game-status reason, even if the final practice participation was full. Both are listings, which can include the same ongoing injury in different weeks. Explicit illness, resting/not-injury-related, personal, and suspension text is excluded; mixed or nonspecific report reason remains limited by original data quality.
4. **Supported absence** is the union of explicit IR and a physical game-status **Out/Doubtful** plus no recorded offensive, defensive or special-teams snap. Absence alone does not imply injury. Questionable players without a snap and unlisted no-snap games are not called injury absences. This proxy is conservative for supported unavailability and does not identify the injury's initiation or prove every clinical cause. A snap verifies participation; it does not show full health.

## Useable league targets

Pooled 101,191 opportunities, 7,092 player-seasons. Reported physical game-status reason **7.405%**, practice-only **6.509%**. Supported absence **15.538%** (15,723 unique opportunities); **12.776%** explicit IR (12,928), **3.345%** physical Out/Doubtful + no snap (3,385), overlap **590**. Do not add the two percentages without removing overlap. The complementary 84.462% means **no supported absence observed**, not necessarily healthy or played. 37.507% of observed player-seasons had at least one supported absence, but player-seasons can be partial due to cuts, call-ups, injuries and trades. The pooled number is the rate on a league-wide contracted roster+IR basis, not per-53 active roster. Annual pooled rates were **15.840% in 2022, 14.623% in 2023, 16.140% in 2024**. Compare with identically defined Madden team-game opportunities, preserving injured-reserve players in the denominator if the game makes it possible.

| Position | Opportunities | Physical report | Practice only | IR | Supported absence |
|---|---:|---:|---:|---:|---:|
| QB | 4,397 | 5.03% | 7.05% | 6.62% | 8.78% |
| RB | 6,744 | 7.70% | 6.50% | 13.46% | 16.00% |
| FB | 635 | 6.93% | 5.83% | 6.77% | 8.98% |
| WR | 11,178 | 9.55% | 7.57% | 14.42% | 17.89% |
| TE | 6,511 | 7.11% | 6.47% | 12.63% | 15.54% |
| C | 3,339 | 6.29% | 6.29% | 15.03% | 17.55% |
| OG | 6,720 | 5.98% | 6.95% | 13.54% | 15.54% |
| OT | 7,780 | 9.23% | 7.53% | 16.98% | 20.30% |
| DE | 7,160 | 6.08% | 6.62% | 13.14% | 15.28% |
| DT | 7,712 | 6.98% | 6.48% | 11.46% | 13.86% |
| LB | 14,259 | 6.94% | 6.29% | 13.34% | 15.92% |
| CB | 10,719 | 10.01% | 6.97% | 13.62% | 17.76% |
| S | 8,110 | 8.45% | 6.62% | 10.86% | 14.11% |
| DB (unspecified) | 636 | 5.98% | 2.83% | 17.93% | 20.91% |
| K | 1,783 | 3.25% | 2.47% | 6.79% | 8.02% |
| P | 1,734 | 1.04% | 1.56% | 3.98% | 4.33% |
| LS | 1,774 | 0.79% | 1.58% | 8.29% | 8.34% |

Treat these as starting descriptive targets, not a causal ranking: starter/backup exposure, snapshot coverage and positional composition differ. Report league results in both **per 100 eligible player-games** and **per team game** (9.65 observed supported absences, 7.93 IR). Do not translate the panel to a per-snap injury probability. For specialists, FB and unspecified DB, include opportunity counts and pool years rather than fitting finely separated adjustments. NFL injury presentation and Madden's internally tracked injury state need not coincide.

## Severity and censoring

Count a **supported-absence spell** as consecutive team-game opportunities with supported absence for the same player, club and season, not days and not distinct medical injuries. Byes are skipped. Start at the first observed supported absence; mark left-censored if not immediately preceded by a same-team played snap; right-censored if not immediately followed by same-team played snap. Trades, cut/call-up, observation gaps and regular-season end may censor. Different concurrent injuries are not separable with these observations. Multiple unobservable spans can split one underlying injury. Both sides can be censored.

3,152 spells were observed (874 left-censored, 1,765 right-censored, with overlap). At least 822 already have 7 or more observed missed team games; this is not a point estimate of full-duration severity. The 1,129 completely bracketed spells break down as 521 one game (46.1%), 344 two to three (30.5%), 203 four to six (18.0%), and 61 seven or more (5.4%). **Do not use these complete-case shares as the full duration model**: lengthy/severe injuries are much more likely to be censored. Compare observed 1/2–3/4–6/7+ buckets and censor flags on identically sampled Madden data, or use a verified medical EHR severity cohort. Never replace a missing follow-up with a presumed return or treat a snapshot as an incident.
