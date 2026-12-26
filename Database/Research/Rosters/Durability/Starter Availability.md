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


## Quick-sim allocation trial availability

Run the same comparator directly on a Week 1 and one or more completed regular-season Wild Card-entry saves, without producing any files. From the mod repository root:

```powershell
python -B "Database/Research/Rosters/Durability/starter_games_comparison.py" --opening "F:/Madden 05/MaddenNext27/Saves/Saved/2_PlayerRB.fra" --end "F:/Madden 05/MaddenNext27/Saves/Saved/2_PlayerEndA.fra" "F:/Madden 05/MaddenNext27/Saves/Saved/2_PlayerEndB.fra"
```

| Healthy Week 1 starters | NFL 2022-24 | Allocation A | Allocation B |
|---|---:|---:|---:|
| Matched players | 1833 | 624 | 624 |
| Games played of 17 | 14.66 | 15.96 | 15.97 |
| Played all 17 (%) | 45.1 | 76.9 | 77.4 |
| QB games played | 13.66 | 14.84 | 14.91 |
| RB games played | 14.54 | 15.79 | 14.29 |
| CB games played | 13.73 | 16.74 | 15.94 |
| TE games played | 15.04 | 16.75 | 16.16 |
| Injuries at Wild Card entry (all roster players) | n/a | 85 | 83 |
| Initially healthy starters still injured | n/a | 52 | 47 |

NFL injury-supported absences alone average 1.87 games, whereas Madden all-cause absences average only 1.03-1.04. This is a useful availability mismatch, not direct proof of injury frequency. 68 players in each sim no longer occupy the opening depth-zero role. Do not label those as injuries from Games Played alone. INJY is the currently listed injury state: INJL<24 short-duration, 24-253 ordinary week codes ((INJL-24)//20+1), 254-255 terminal; INIR is the reserve flag. At the two endpoints 37/26 terminal codes were present and INIR was zero. IGAM is empty at checked endpoints. Injury changes between weekly saves are necessary to distinguish new cases versus recovery and attribution. Use a dedicated season of weekly saves aligned to real scheduled games (exclude bye); compare pre/post PSNG.sgmp increments to pre-game INJY INIR or INJL>=24, retaining conflicting or unknown cases separately. Newly injured after participating is a new case, not a missed appearance. Do not use broad NFL 15.538% all-roster injury-supported absence as an identical starter denominator.

No INJ/STA/TGH or injury-engine change is part of the individual-allocation experiments. Continue this matched endpoint screen on each pair; after allocation is stable, use weekly injury snapshots for causal calibration.

Second allocation trial (3_PlayerEndA/B, same 624 healthy opening starters): 15.990/15.877 games played, 76.76%/75.64% all 17, 74/80 endpoint injury rows (25/22 terminal), 42/52 matched starters still injured, 62/67 opening players no longer depth zero. Pooled 15.93 vs first trial 15.96 and NFL 14.66; stable all-cause availability shortfall. No causal injury incidence inferred.

Third allocation trial (4_PlayerEndA/B): 624/622 retained matched healthy opening starters, 16.075/16.084 games played, 77.89%/74.44% played all 17; 69/86 endpoint injuries (26/28 terminal), 43/53 still-injured matched starters. QB 15.56/15.59 vs NFL 13.66; HB 14.68/14.75 vs 14.54; CB 16.61/16.48 vs 13.73; TE 15.84/16.56 vs 15.04. The broad availability gap persists despite revised on-field stat opportunities. No injury fields or trigger changes in this trial.


### Pooled positional availability: six allocation trial seasons

All six 2/3/4_PlayerEndA/B seasons use the same 2_PlayerRB opening seed, with player identity, club, position and valid PSNG matched. Repeated appearances are not independent player identities. This is availability, not direct injury incidence.

Position | N | Madden all-cause missed | NFL all-cause missed | NFL injury-supported missed | Madden end injury % | Madden end terminal %
C   | 174 | 2.34 | 2.56 | 2.07 | 14.4 | 6.3
RB  | 168 | 2.05 | 2.46 | 2.00 | 23.2 | 10.7
QB  | 192 | 1.66 | 3.34 | 1.98 | 16.7 | 4.7
OG  | 347 | 1.65 | 2.16 | 1.73 | 12.1 | 2.6
K   | 192 | 1.35 | 1.22 | 0.97 | 0.5  | 0.0
LB  | 522 | 0.97 | 2.73 | 2.43 | 8.0  | 3.1
OT  | 372 | 0.91 | 2.78 | 2.22 | 7.8  | 1.9
CB  | 186 | 0.77 | 3.27 | 2.69 | 4.3  | 1.1
TE  | 192 | 0.75 | 1.96 | 1.45 | 6.2  | 2.6
WR  | 192 | 0.69 | 2.46 | 2.00 | 7.3  | 0.5
DT  | 192 | 0.59 | 1.84 | 1.51 | 5.2  | 1.6
DE  | 348 | 0.55 | 2.20 | 1.74 | 4.3  | 2.3
S   | 383 | 0.48 | 2.52 | 1.96 | 3.9  | 1.6
P   | 192 | 0.43 | 0.50 | 0.48 | 1.0  | 0.5
FB  | 90  | 0.39 | 1.30 | 0.79 | 3.3  | 1.1
All | 3742| 1.01 | 2.34 | 1.87 | 7.7  | 2.6

Madden QB starter all-17 rate 70.8% vs NFL 35.5%; RB 55.4% vs 29.2%; CB 84.4% vs 30.8%; S 89.6% vs 37.6%. K special-teams game credit differs and illustrates why appearances cannot be read as injuries. The largest availability gaps occur at defensive backs, OT, LB and WR; QB is also under the NFL injury-supported absence benchmark, while RB and C are close. Position-specific incidence and severity need verification rather than blanket multipliers.

### Trial44 injury-severity follow-up

SIM-023 late Y11-15 held-out audit, 2,793 healthy natural-position matched
starter-seasons (same club and identity, includes WR2/CB2, excludes opening
week-duration or terminal injury): actual 15.694 GP and 61.762% all 17, versus
audit 14.0-15.3 and 35-55%. Earlier comparable results were 15.83/75.8%. The
new draft INJ/STA/TGH distributions match opening-roster position-specific
ranges; do not rerate them to compensate for native injury behavior.

The 9,296 accepted/type-drawn regular-season candidates were linked by
season and PGID (the trace team value is 0/1 game side, not franchise team).
Estimated baseline missed-calendar weeks from duration codes apply to the
following scheduled game(s), with overlap deduplicated and byes excluded;
they predict 15.469 GP/53.921% all17 against the observed 15.694/61.762%,
so fixed-outcome estimates overstate the likely marginal effect. They do
not prove realized injury incidence or duration after native recovery.
Across 25 common-random imputation seeds, compared three promotion changes
with the same half of original promoted ordinary-duration draws extended
by one week (TE/DL/DB only). Fixed-event upper-bound screens:

| Variant | TE/DL delta | OT/LB/CB/S delta | GP | All 17 |
| --- | ---: | ---: | ---: | ---: |
| Baseline actual | 0 | 0 | 15.694 | 61.762% |
| Conservative | +10pp | 0 | 15.579 | 58.485% |
| Intermediate selected | +15pp | +5pp | 15.526 | 56.534% |
| Strong | +20pp | +10pp | 15.473 | 55.005% |

Selected intermediate retains QB/HB/WR/OG/C and specialist rates, alters
only existing conditional short-injury promotion (base TE45, DE57, DT50,
OT30, LB40, CB70, S55), preserves injury-rating ordering and cap80% as
before. Selected scenarios' TE/DE/DT/CB/S GP15.914/15.959/15.917/15.460/
15.775 still exceed NFL starter proxy; no position undershoots its proxy.
The raw native ordinary class range24-103 retains a 1-3-week support for
promoted TE/DL/CB/S: lower half unchanged; upper half +20 from prior
modulo mapping. Uniform-code counts20/40/20 for weeks1/2/3, versus40/40/0.
No change to unpromoted native injuries, original serious and terminal
outcomes, facility downgrade, native RNG, or draft ratings.

Sim Stats/Source/InjuryCalibration.h is the retained standalone arithmetic
interface used by InjuryTrace.inl. The associated Tests/InjuryCalibrationTests.cpp
was compiled x86 /std:c++17 /W4 /WX /O2 /MT; all 22,000,000 draw/role/INJ cases,
monotonic protection, unchanged unaffected roles and exact duration bins
passed. Full native runtime build and live validation remain separate.
Record weekly pre/post PSNG and INJY aligned to schedule; season GP is
all-cause, candidate duration is not a persisted injury. A live retest is
needed before claiming the target passes. No new installed loose file.
