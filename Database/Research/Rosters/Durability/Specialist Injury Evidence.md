# Specialist injury evidence — SIM054 and SIM053

Research only, 2026-12-27. Question: are injuries causing excess P roster additions, and should K/P injury rates be lowered? No game, build, source, save or staging edits. Relevant audit INJ-01a/b, INJ-02, ROS-01/02 and CAP-03/05.

## Native regular-season evidence

Read completed SIM054 and SIM053 native final logs, each 30 seasons, all540 distinct phase25 Week0–17 markers and stage3 season closure. Count only accepted=1/type_draw=1 candidates while regular-season phase active. This is trace-level candidate count before recurrence, not confirmed distinct medical injury episodes or actual absence. Each specialist event uniquely joined season/PGID to existing archived Reg/Post progression player rows: role19 maps actual natural K (all32/32), role20 maps natural P (all73/73).

| Run / position | Total | Temporary <23 | Out-game23 | 1–2 listed wk | 3–4 | 5–12 | Season254 | Career255 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SIM054 K | 16 | 10 | 3 | 0 | 2 | 0 | 1 | 0 |
| SIM054 P | 41 | 30 | 8 | 2 | 0 | 0 | 1 | 0 |
| SIM053 K | 16 | 11 | 2 | 1 | 1 | 1 | 0 | 0 |
| SIM053 P | 32 | 20 | 7 | 0 | 1 | 3 | 1 | 0 |

Thus SIM054 has only3 K and3 P week-plus/terminal candidates in all30 years; SIM0533 K and5 P. SIM054 role19 15 distinct season-PGID pairs for16 events, role20 41/41; SIM053 role19 16/16, role20 31/32. All accepted role candidates, including brief ones, average0.53 K and1.37 P per league-year in SIM054 versus0.53 and1.07 in SIM053. Compare native role QB3,811, HB6,762, WR4,412 in SIM054; different role opportunity, not per eligible contact rates. K/P are already rare, not remotely near a five-player injury-triggered shortage in aggregate. The five Miami punters at the SIM055 warning were all healthy per operator evidence; other31 clubs had one each.

Exact SIM054 week-plus witnesses (GP is recorded full-season PSNG games, not count of injury-attributed absences):

| Player | Position | Year / native week index | Duration code | Recorded GP |
|---|---|---|---:|---:|
| Spencer Shrader | K | 2032/1 | 85 | 12 |
| Tommy Townsend | P | 2036/5 | 56 | 16 |
| Donovan Roberson | P | 2037/8 | 254 | 7 |
| Youdlain Dillon | K | 2039/11 | 254 | 9 |
| Kenderick Williams | K | 2046/1 | 99 | 14 |
| Michael Thomas Jr | P | 2052/0 | 42 | 16 |

SIM053 P witnesses Bryan Anger2026/11 code88 GP15; James Render2036/10 code140 GP12; Jeremy Crawshaw2041/13 code159 GP13; B.J. Dunbar2047/5 code254 GP4; Latrell Ingram2048/16 code205 GP14. K Keanu Stewart2036/17 code248 GP17, Tommy Siaki2037/15 code24 GP15, T.J. Sharmoug2046/6 code67 GP13. Positive GP can overlap nominal duration windows; no inference that every missed GP is injury or that every accepted candidate persisted.

## Recorded player games and NFL comparator

Existing exact hash-verified Reg/Post native Development.csv cohort is matched club player/season, not necessarily a continuously rostered healthy Week1 designated starter. PSNG.sgmp recorded seasonal games, not snap count or medical eligibility. Zero GP and roster changes retained; game-stat attribution, lineup, transfers and recorded GP definitions can differ. NFL is healthy Week1 opening specialist starter sample from the independent prior 2022–24 panel.

| Cohort | K n / mean GP / all17 | P n / mean GP / all17 |
|---|---|---|
| SIM054 full30 native matched | 977 / 15.397 / 28.15% | 965 / 16.585 / 74.51% |
| SIM053 full30 native matched | 975 / 15.379 / 28.00% | 974 / 16.419 / 72.69% |
| SIM048 full30 native matched | 973 / 15.343 / 23.12% | 976 / 16.343 / 71.62% |
| NFL healthy Week1 2022–24 | 89 / 15.775 / 74.16% | 90 / 16.500 / 90.00% |

NFL starter injury-supported absence means K0.966, P0.478 per17 games. Roster + IR player-game eligible opportunities NFL: K1,783, 8.02% supported loss; P1,734,4.33%; all players15.54%. These actual game absences are not an accepted-injury incidence rate; compare only with a similarly sampled native absence ledger. Older completed NFL medical EHR 2015–18 lower-extremity study pooled K/P 8.2 (95% CI6.3–10.5) per10,000 player-plays, 16.2% players with any lower-body time-loss injury over full football year, compared QB18.2%, RB49.4%, WR49.7%. Low workload explains low per-season incidence; per-contact risk is not necessarily negligible. [NFL EHR study](https://pubmed.ncbi.nlm.nih.gov/32485114/), [NFL panel details](NFL%20Availability.md), [starter cohort and sources](Starter%20Availability.md), [raw starter CSV](starter_games_comparison.csv).

The much lower sim K17 count despite reasonably close mean GP is a recording/roster/opportunity question. Three K carryover events over30 years cannot explain a league-wide persistent 1.6 recorded GP shortfall per sampled K-season. Do not interpret all missing GP as injury, nor use K GP alone to reduce injury propensity.

## Native mechanics and decision

Current Sim Stats/Source/InjuryCalibration.h exact BasePercent[19]=0 and [20]=0, so K/P do not receive role-specific short-to-week severity promotions. The logged specialist native kick/punt event threshold32 is conditional on rare native event opportunities, not 32% chance each game. Working INJ:STA resistance uses 3:1 weighting and subsequent facility/handler/eligibility gates. Played-game path separately uses K/P2.5 position coefficient per eligible contact; no justification to alter this or individual durability from sparse Quick Sim trace. TGH participates in short-injury return, not an independent long-duration chance. Preserve these mechanisms. See [native durability](README.md), [injury mix and trace definitions](Franchise%20Injury%20Mix.md).

**Recommendation: no injury change.** Specialist injuries are already exceptionally rare in native regular-season traces, while NFL supported injury absences are nonzero. Both completed controls and current SIM054 show comparable P actual recorded GP to NFL starters. The all-healthy SIM055 five-P situation points to acquisition, retention and roster-management rules, not injury scarcity. If an actual injury-driven depth issue is later reproduced, inspect individual sign/replacement and healthy slot eligibility at the same phase, distinguish IR/carryover and verify native event occurrence/actual return before proposing a bounded specialist-only experiment. Do not confound the running all-priority SIM055 or modify specialist durability to fix a roster accumulation symptom.

Evidence: completed logs SIM054 Release129 Native30/SIM054 Native MaddenMods.log and SIM053 Moderate A Miami Native30/FinalNativeGame.log under Franchise/Simulator/Build Output; prior exact archive audit cohorts under Franchise/Player Progression/Build Output/SIM054 Release129 Progression and Career Audit (SIM054 Final30, SIM053/048 Independent Control). Read-only streaming log analysis and existing extracted cohorts; no new executable, code or native files.
