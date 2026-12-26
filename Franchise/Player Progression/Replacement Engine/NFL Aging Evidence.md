# NFL aging and peak career evidence (research only)

Date: 2026-12-22. Applicable audit IDs PRG-02/03b, RAT-01 through RAT-07.
No gameplay changes, no new approved audit thresholds. Distinguish athletic
capacity (unobserved directly in these data), performance per opportunity,
playing opportunity and career survival. Retirement and snap attribution
must not be mistaken for physical decline.

## Inputs and method

Reusable calculation: python -B nfl_aging.py in this folder. Reads the
existing nflverse data in Rosters/Working Data/CareerStats, not the game.
Regular-season 2013-2025 snap counts linked by PFR ID to birth date and
rookie season; age as of September 1. Dominant observed positional role,
normalize per-season snap workload to 16 games; offensive/defensive snaps
or special teams for K/P. Rookie cohorts 2013-2017 with at least one recorded
snap season (exclude 2012 because local snap source is empty); require first
snap season within one year of listed rookie season. Career seasons count
observed seasons with any snaps, not guaranteed roster/service years.
Established subset: peak normalized primary workload >=400 snaps, or >=100
special-team snaps for K/P. Career lengths are observed through 2025 only;
many long-career players remain right-censored, especially QBs and K/P.
Peak opportunity window is within 80% of individual max annual main snaps,
not a direct grade of player skill or a requirement for consecutive seasons.

## Results

| Position | All rookie-cohort players | Median observed seasons | Established median seasons | Median snap peak age | Median near-peak seasons | Share of 2013-25 snaps age 30+ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| QB | 47 | 6 | 8.5 | 25 | 2 | 35.6% |
| HB | 168 | 4 | 8 | 24 | 2 | 6.9% |
| WR | 256 | 3 | 7 | 24 | 2 | 11.5% |
| TE | 141 | 4 | 8 | 25 | 2 | 17.1% |
| OT | 111 | 6 | 7 | 25 | 3 | 19.8% |
| OG | 107 | 5 | 7 | 26 | 2 | 17.4% |
| C | 57 | 5 | 6 | 25 | 2 | 21.4% |
| EDGE | 139 | 5 | 8 | 25 | 2 | 18.5% |
| DT | 144 | 5 | 8 | 25 | 2.5 | 17.1% |
| LB | 306 | 4 | 7 | 25 | 2 | 14.2% |
| CB | 232 | 4 | 7 | 25 | 2 | 12.0% |
| S | 160 | 5 | 7 | 25 | 2 | 13.9% |
| K | 27 | 5 | 8 | 24 | 2 | 36.7% |
| P | 19 | 5 | 5 | 25 | 4 | 30.0% |

Small specialist cohorts are noisy. 57.7% of established cohort QBs, 47.6%
of K and 36.8% of P still recorded snaps in 2025, so median observed career
length is not a completed-career estimate. HB age 35+ snap share is 0.4%
versus 13.5% QB, 11.4% K and 9.2% P. Position labels cannot reliably split
MLB versus OLB, FS versus SS or left versus right OL; use grouped priors.

Skill performance: season-level stats, 2013-2025, min 200 QB dropbacks,
100 HB carries or 50 WR/TE targets. Calculate standard QB adjusted net
yards per attempt, RB yards per carry, WR/TE yards per target, and subtract
each season's qualifying position mean. Pair players qualifying in
consecutive seasons, by their earlier age. No inference of athletic
ratings from efficiency alone (team contribution, role and survivor
selection matter).

| Position | Age 24-26 raw | Age 27-29 raw | Age 30-32 raw | Age 36-38 raw | Paired change at 24-26 | Paired change at 27-29 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| QB ANY/A | 6.96 | 7.11 | 7.18 | 7.33 | -0.18 (78 pairs) | +0.11 (55) |
| RB YPC | 4.33 | 4.15 | 4.05 | 3.55 (2 seasons) | -0.18 (133) | -0.14 (64) |
| WR YPT | 8.20 | 7.89 | 7.68 | 7.54 (4 seasons) | -0.16 (256) | -0.44 (144) |
| TE YPT | 7.49 | 7.34 | 7.57 | 6.41 (5 seasons) | -0.07 (74) | -0.39 (57) |

Independent primary analysis: PFF, Timo Riske, Investigating positional
aging curves with PFF WAR (2021):
https://www.pff.com/news/nfl-investigating-positional-aging-curves-with-pff-war
PFF's Ben Linsey, 2021 cross-position WAR shares:
https://www.pff.com/news/nfl-top-5-offensive-linemen-break-out-2021
Only 8% of RB WAR came from players age 30 or older versus 29% OT and
27% interior OL; WR 18%, TE 19%, LB 18%, CB 16%, S 19%, edge/DI 22%.
The underlying studies explicitly warn about survivorship selection.
NFLverse primary snap and player data:
https://nflreadr.nflverse.com/reference/load_snap_counts.html
https://nflreadr.nflverse.com/articles/dictionary_players.html

## Implemented test candidate (runtimeAge)

The model uses years after onset; age equal to onset loses zero. Current
HB onset 25 means first possible physical loss at 26, not an instant
rating drop at 25. Current wear average multiplier 1.15, slope 0.32
and individual stochastic wear. At neutral wear by age 30 the expected
HB cumulative drop in each athletic trait is 1.15*0.32*(1+2+3+4+5)=5.52.
A proposed HB onset 26 and slope 0.42 would yield 4.83 by age 30 and
10.14 by age 32 (current 10.30), preserving young athletic traits and
similar decline by the early 30s. This is preferable to simply delaying
the curve by several years and inflating older RBs.

| Role | Current speed/AGI/ACC/JMP onset | Proposed onset to test |
| --- | ---: | ---: |
| QB | 29 | 30 |
| HB | 25 | 26, slope 0.42 |
| WR | 27 | 27 |
| TE | 27 | 29 |
| LT/RT | 29 | 30 |
| LG/RG/C | 29 | 31 |
| LE/RE | 27 | 28 |
| DT | 27 | 29 |
| MLB/OLB | 27 | 28 |
| CB | 27 | 27 |
| FS/SS | 27 | 28 |
| K/P | 29 | 32 (mobility not important) |

Also test QB throw-power onset 32 -> 34 and specialist kick-power onset
34 -> 35 (do not treat 38-year-old productive QBs as equally athletic
as at 25). Keep AWR/technique, conditioning, retirement logic and draft
supply fixed initially. These are calibration hypotheses, not directly
observed athletic age curves. Compare a separate case against runtimeControl
using identical shared-model seeds and historical donor environments;
evaluate peak age, career length, attr trajectories, late-career starters,
all OVR bands, QB/CB/HB distributions and salary/cap side effects before
a live test. Do not adopt a new global onset or change audit targets blindly.

Four matched paths now show late 90+/95+ 129.38/29.47 versus 120.46/26.65 control; early inflation remains unresolved. Installed for live validation only, not staged.
