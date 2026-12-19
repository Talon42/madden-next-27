# Starter availability calibration — 2026-12-19

**Result:** data from both historical 30-season runs support a provisional INJ/STA dose-response estimate, but not a defensible ratings-only solution to the broader injury-volume gap. No live edits or simulations in this pass.

## Comparison

Run `python -B starter_games_comparison.py` from this folder using the already extracted Reg/Post observations and cached NFL weekly roster, injury report, schedule and participation inputs. The output [starter_games_comparison.csv](starter_games_comparison.csv) gives each run and NFL season/pool separately. Madden sample: healthy opening first-depth-slot players, matched identity and same club/position at Post, known PSNG games played; all counted values are 0–17, consistent with regular-season totals, although the Post capture itself follows postseason and semantic verification of every PSNG path remains open. This excludes 60 matched first-slot players lacking PSNG games; no assumed zero. NFL proxy: highest Week-1 primary snap count by position/team, selected among opening active/inactive roster and retained on same club at end (active/inactive or recognized IR); group sides where necessary (2 OT, 2 OG, 2 DE, 3 LB, 2 S, otherwise 1), use actual positive game snaps, normalize 2022 canceled game with each team's schedule denominator. No-snap without IR/physical Out/Doubtful is not called injury. Separate supported absences use weekly IR and physical Out/Doubtful without recorded snaps. Refer to [NFL Availability](NFL%20Availability.md) for source definitions. Week-1 snap leaders are not guaranteed depth-chart starters; position pools, injured reserve, role retention, schedule and sim stat semantics differ. Treat as comparison not a randomized test.

| Position | NFL games played | Old run | Wide-finance run | NFL injury-supported missed games |
|---|---:|---:|---:|---:|
| All | 14.66 | 15.91 | 15.89 | 1.87 |
| QB | 13.66 | 15.35 | 15.42 | 1.98 |
| RB | 14.54 | 15.24 | 15.29 | 2.00 |
| WR | 14.54 | 15.69 | 15.68 | see CSV |
| TE | 15.04 | 16.68 | 16.69 | 1.45 |
| CB | 13.73 | 16.38 | 16.30 | 2.69 |
| C | 14.44 | 14.49 | 14.78 | 2.07 |
| P | 16.50 | 16.66 | 16.55 | 0.48 |

Sample sizes: 17,998 and 18,057 Madden player-seasons; 1,833 NFL player-seasons (2022–24). 76.1%/76.2% of eligible Madden starters played all 17 vs 45.1% in NFL proxy. NFL average no-appearance gap is 2.34, of which 1.87 injury-supported. Madden tracked absence for any cause is only 1.09–1.11. This suggests a substantial shortfall in availability loss (particularly TE/CB) but cannot assign all gaps to INJ, because backup promotion, injuries, position use and statistics differ.

## Dose response from historical starters

Source: [starter_sensitivity.csv](starter_sensitivity.csv) (within season/position fixed effects, control starting age, experience, overall, importance, other durability and physical attributes, identity-clustered uncertainty). Coefficients multiplied by ten:

| +10 points | Extra games, narrow run (95% interval) | Extra games, wide run (95% interval) |
|---|---:|---:|
| INJ | +0.104 (0.068–0.140) | +0.073 (0.037–0.109) |
| STA | +0.080 (0.046–0.114) | +0.057 (0.021–0.092) |
| TGH | -0.012 (-0.055–0.031) | -0.035 (-0.076–0.006) |
| OVR | +0.365 (0.198–0.533) | +0.379 (0.206–0.552) |

In both careers, INJ below 60 averaged about 15.59 games (2,724/2,672 starters), vs 16.08/16.01 at INJ 80–89 (4,824/4,662). Actual injuries remaining at Post were ~8.0%/7.7% versus 4.8%/4.3% for those ratings. OVR is a stronger predictor of appearances than either durability rating, which demonstrates why this cannot be interpreted as a clean injury causal model.

Original 30-career starter means INJ 72.32/72.00, STA 69.92/69.71, OVR 84.15/84.25. Both 2026 opening cohorts INJ 79.45/79.44 and STA 85.36/85.37. Current opening roster depth-zero snapshot (643 club players) INJ 89.14, STA 87.73, OVR 83.83. Raising current ratings relative to historical 2026 likely decreases injuries but current roster/engine has not been simulated against this target. Mean cross-run local slope approximately 0.00884 games/INJ point and 0.00683 games/STA point. For illustration, lowering all INJ 10 points predicts only 0.088 fewer appearances per season at fixed other measured traits. Even 20 INJ + 10 STA reduction moves ~0.25 games. Trying to close 0.77 games (NFL supported injury absence alone minus historical Madden all-cause absence) with INJ alone would require ~87 points under that linear extrapolation, outside credible data support and physically unreasonable for the historical rating range. Do not actually extrapolate this fit to the boundary.

**Practical next step:** preserve STA as a separate workload/fatigue metric. A preliminary INJ normalization can center starters near the previous 2026 scale (~79–80 rather than current 89), preserving within-position durability rankings; further individual mapping can use exposure-adjusted historical injury spells and shrinkage toward a group mean. The estimated change is modest; not proof that it closes the injury-volume gap. Calibrate against position-specific new injury counts and duration/availability in a matched run later, and investigate the sim event-trigger frequencies/severity distributions if healthy starters still play too many games. Do not indiscriminately lower both STA and INJ or lower TGH to fix missed games. No rating changes authorized here.
