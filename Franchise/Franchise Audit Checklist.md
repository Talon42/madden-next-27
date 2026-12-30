# Franchise Audit Checklist

Madden NEXT 27 - PC Edition | Standard v2.8.4

Acceptance standard: Use the metric IDs and targets here. A miss calls for diagnosis, not a new target. A test result or conversation does not replace the standard. Record the explicit decision and reason, then update the version, before changing a target. See Franchise/Franchise Audit Technical Guide.md for measurement and reporting. Use Franchise/Franchise Experiment History.md to log changes and their effects without changing this standard.

| Tuning | Final validation |
| --- | --- |
| 15- and 30-year offline audits, then live 15-year stability run | Live 30-year simulation + manual checks |

| Category | What it means | Checks |
| --- | --- | --- |
| HARD | Must pass when applicable | 26 |
| TARGET | Current range; revisit after more runs | 39 |
| MONITOR | Track; not a pass/fail limit | 16 |
| PENDING | Range not yet set | 13 |
| Total | Standard coverage, not a run score | 94 |

| Period | What to look for |
| --- | --- |
| Year 1 | Opening roster |
| Years 2-5 | Contract renewals |
| Years 6-10 | League development |
| Years 11-15 | Generated players take over |
| Years 16-25 | Long-term stability |
| Years 26-30 | Late-career stability |

v2.8.2 reporting decision (2026-12-23): Jacob requested a whole-run average and explicit drift alongside the existing period averages. For recurring seasonal measures, report the equal-season mean over the complete 15-year or 30-year run, including Year 1, alongside the original audit range, period means, annual min/max and trend. Apply existing population normalization before averaging. For a period-specific rule (e.g., CAP-05 rolling three-year or PRG-04 five-year), preserve that rule and show the full-run mean as supplementary context. A single annual target miss is a review flag, not by itself a reason to retune; confirmed hard failures and documented severe exceptions remain unchanged. A full-run pass must not hide sustained out-of-band periods or drift toward/outside the boundary. No numerical target changed.

v2.8.3 offline validation decision (2026-12-23): Before the next live 15-year progression tuning run, screen each candidate with matched 15-year and 30-year offline audits. Report both whole-run and mature-period results, five-year drift and uncertainty across credible draft/market scenarios. The 30-year offline result must clear the applicable modeled progression targets without unresolved sustained drift or important pool/slot failures; an isolated annual outlier is not a failure. Diagnose and refine a weak candidate before installing it. Forecasts are conditional estimates, not proof of native salaries, on-field stats, roster decisions, UI or 30-year release stability. Those require live checks; the 15-year live stability run follows an accepted offline screen, and final release validation remains a live 30-year run and manual checks. No numerical target changed.

## 01 Simulation integrity and scheduling

### Mandatory

| ID | Requirement | Required result |
| --- | --- | --- |
| RUN-01 | Pinned build, seed and run options; valid year/phase at every required checkpoint | No mixed builds, corrupt/mislabeled saves, freezes or lost checkpoints |
| RUN-02 | Madden NEXT regular season: 32 clubs, 17 games each, 272 games / 544 team-games | Exact for this schedule; no duplicate games; score and event totals reconcile |
| RUN-03 | Schedule, playoffs, Pro Bowl, rollover and reload | Documented rules and round order; no skipped phases or unexpected final offseason |

## 02 League and team statistics

NFL reference: 2022-25 regular seasons. Displayed ranges are rounded; use the original tolerance at full precision.

### Offense

| ID | Metric | Target | Acceptable range |
| --- | --- | --- | --- |
| SIM-01 | Plays per team-game | 62.38 | 60.51 to 64.25 (+/-3% relative) |
| SIM-02a | Pass plays per team-game, including sacks | 35.39 | 34.33 to 36.45 (+/-3% relative) |
| SIM-02b | Rush attempts per team-game | 26.98 | 26.17 to 27.79 (+/-3% relative) |
| SIM-03a | Pass-play share | 56.73% | 54.73% to 58.73% (+/-2 points) |
| SIM-03b | Completion rate | 64.58% | 62.58% to 66.58% (+/-2 points) |
| SIM-04a | Pass yards per attempt | 7.05 | 6.84 to 7.26 (+/-3% relative) |
| SIM-04b | Rush yards per attempt | 4.36 | 4.23 to 4.49 (+/-3% relative) |
| SIM-06 | Points per team-game | 22.39 | 21.27 to 23.51 (+/-5% relative) |

### Turnovers and downs

| ID | Metric | Target | Acceptable range |
| --- | --- | --- | --- |
| SIM-05a | Interceptions per pass attempt | 2.25% | 2.03% to 2.48% (+/-10% relative) |
| SIM-05b | Sacks per dropback | 6.90% | 6.56% to 7.25% (+/-5% relative) |
| SIM-07a | Third-down conversion | 39.33% | 37.33% to 41.33% (+/-2 points) |
| SIM-07b | Fourth-down conversion | 53.62% | 50.62% to 56.62% (+/-3 points) |
| SIM-08 | Fourth-down tries per team-game | 1.47 | 1.32 to 1.62 (+/-10% relative) |

### Kicking and punting

| ID | Metric | Target | Acceptable range |
| --- | --- | --- | --- |
| SIM-09a | Field goals made | 85.15% | 82.15% to 88.15% (+/-3 points) |
| SIM-09b | Gross punt yards per attempt | 47.29 | 44.93 to 49.65 (+/-5% relative) |
| SIM-09c | Net punt yards per attempt | 41.65 | 39.57 to 43.73 (+/-5% relative) |

### Monitoring

| ID | Metric | Reference |
| --- | --- | --- |
| SIM-10a | 50+ yard field-goal share | 23.10% of attempts |
| SIM-10b | Field-goal accuracy by distance | Compare equivalent distance bins |
| SIM-10c | Punt returns and touchbacks | Compare rates per punt |
| SIM-10d | Red-zone and touchdown mix | Compare scoring by type |
| SIM-10e | Penalties and possession time | Match event definitions |

### Team defense and turnovers

| ID | Type | Metric | Audit check |
| --- | --- | --- | --- |
| DEF-01 | HARD | Points, yards, sacks and interceptions | Match team defense to opponent offense; use existing league rate bands without double counting. |
| DEF-02 | MONITOR | Defensive strength by team | Compare points and yards allowed, sacks, takeaways, third downs and red-zone stops. Report team spread, not just the league mean. |
| DEF-03 | MONITOR | Defensive tackles, tackles for loss and passes defended | Compare team/position distributions with like definitions. |
| SIM-12 | PENDING | Fumbles, fumbles lost and recoveries | Separate total fumbles from lost balls and forced fumbles. Establish like-for-like reference rates. |

## 03 Individual player statistics

### Offense and special teams

| ID | Type | Metric | NFL reference | Initial range |
| --- | --- | --- | ---: | ---: |
| PLY-01a | TARGET | QBs with 4,000+ pass yards | 7.75 | 5.81 to 9.69 |
| PLY-01b | TARGET | QBs with 30+ pass TDs | 4.25 | 2.75 to 5.75 |
| PLY-02a | TARGET | RBs with 1,000+ rush yards | 15 | 11.25 to 18.75 |
| PLY-02b | TARGET | WRs with 100+ catches | 7.75 | 5.81 to 9.69 |
| PLY-02c | TARGET | WRs with 1,000+ receiving yards | 22 | 16.5 to 27.5 |
| PLY-02d | TARGET | WRs with 1,500+ receiving yards | 2.5 | 1 to 4 |
| PLY-02e | TARGET | TEs with 1,000+ receiving yards | 1.5 | 0 to 3 |
| PLY-03c | PENDING | Individual kicking and returns | Match distance and kickoff-rule era | Not set |
| PLY-06 | MONITOR | Offensive player fumbles | Recorded in game; report count and rate by position | Separate a recorded fumble from a lost fumble |

### Individual defense

| ID | Type | Metric | NFL reference per season | Initial range or review |
| --- | --- | --- | ---: | --- |
| PLY-03a | TARGET | Players with 100+ tackles | 42 | 31.5 to 52.5 |
| PLY-03b | TARGET | Players with 10+ sacks | 19.25 | 14.44 to 24.06 |
| PLY-03d | TARGET | Players with 5+ interceptions | 8 | 6 to 10 |
| PLY-03e | TARGET | Players with 15+ passes defended | 9.75 | 7.31 to 12.19 |
| PLY-03f | MONITOR | Forced fumbles, recoveries and tackles for loss | By position and playing time | Check totals, rates and leaders; no new pass band |

### Monitoring

| ID | Metric | Reference |
| --- | --- | --- |
| PLY-04 | Rare breakout seasons | 2,000+ rush yd, 1,800+ rec yd, 120+ catches; no quotas |
| PLY-05 | Depth usage and workload | Position shares and per-opportunity production; separate injuries and strategy |

## 04 Injuries and availability

### Pending and monitoring

| ID | Type | Metric | NFL reference | Initial range |
| --- | --- | --- | --- | --- |
| INJ-01a | TARGET | Games played by healthy Week 1 starters | 14.66 of 17 | 14.0 to 15.3 |
| INJ-01b | TARGET | Healthy Week 1 starters playing all 17 | About 45% | 35% to 55% |
| INJ-02 | MONITOR | Injury incidence, duration and injured reserve | Weekly data by position | Separate injury from all-cause absence |

## 05 Player ratings and attributes

Two reference populations: 1,759 club players in the design target, and 1,760 in the measured 2026 opener. Both include injured club players and exclude free agents and prospects. For RAT-02/03/04, separate natural position players (PPOS 0-18; 1,695 design players), kickers (PPOS 19; 32 design players) and punters (PPOS 20; 32 design players). Scale each group to its own design population; use the measured opener for band drift. The acceptance gates apply only to position players. K/P ranges are independent descriptive review references, not positional acceptance gates or automatic tuning instructions. Combined league figures remain historical context.

### Approved targets

| ID | Metric | Target | Acceptable range |
| --- | --- | --- | --- |
| RAT-02 | Position players 90+ | 106 (K 6; P 4, monitor only) | 86-126 scaled to 1,695; K 4-8 and P 2-6 review only |
| RAT-03 | Position players 95+ | 30 (K 2; P 1, monitor only) | 26-34 scaled to 1,695; K 1-3 and P 0-2 review only |
| RAT-04 | Position players 99 OVR | Prefer 3-5 (K 0; P 0, monitor only) | 3-7 scaled to 1,695; K/P 0-1 each review only |
| RAT-05 | Quarterbacks rated 90+ | 5 | 4-7, not scaled |

v2.6.0 decision (2026-12-22): Jacob requested independent position-player and specialist distribution checks. Existing design centers in Database/Research/Rosters/Distribution/ratings.csv sum to 106/30/3 position players, 6/2/0 K, 4/1/0 P. Position-player tolerances retain the former combined +/-20, +/-4 and +/-2 around the position-only centers; K/P use the existing position-specific CSV minimum/maximum. No quota by team. Combined totals retain historical reference values so earlier runs stay interpretable. For PRG-03 the position-only 2026 pro-year 4-7 cohort is 539 players; 264/142/60/14 meet the four thresholds. Carry forward the prior percentage-point tolerances. K/P mature sample sizes are small (7/10); report separately and use their position-specific distributions rather than prescribing new cohort quotas.

v2.6.1 clarification (2026-12-22): Jacob confirmed the elite distribution acceptance gates are for position players only. K/P distributions remain independent monitoring references. Do not call their distributions wrong based on counts alone or tune them if specialist performance, career and availability are realistic.

v2.7.1 decision (2026-12-22): Jacob requested more rare 99 OVR position players. RAT-04 changes from 1-5 to 3-7 per season at the 1,695-player reference scale, preferably 3-5; 6-7 is acceptable variation, not an instruction to produce extra elites. The historical design count of 3 remains a reference. Apply the existing period-based audit method and inspect annual exceptions; no per-team quota, no change to 90+/95+ or K/P targets.

v2.8.0 decision (2026-12-22): For positional talent distribution and progression tuning, treat LT/RT (OT), LG/RG (OG), LE/RE (DE) and LOLB/ROLB (OLB) as combined position groups. Sum their existing rating-distribution reference counts and minimum/maximum envelopes; normalize each combined group to the sum of its two reference populations. Group the full OVR bands, 90+/95+/99 and mature development comparisons when judging talent balance; retain the natural-side breakdown as a diagnostic, not a separate pass/fail requirement. The 90+ review references are:

| Paired position group | Combined reference population | 90+ center | 90+ range |
| --- | ---: | ---: | ---: |
| OT (LT/RT) | 128 | 10 | 6-14 |
| OG (LG/RG) | 130 | 8 | 4-12 |
| DE (LE/RE) | 157 | 12 | 8-16 |
| OLB (LOLB/ROLB) | 130 | 8 | 4-12 |

Use equal draft generation weights, entry recipes, progression gain/loss, skill allocations and aging controls for both sides of each pair. Do not tune one side independently merely to balance random talent counts. Investigate sustained left/right differences via the full pre-pick pool (DRF-03), selection/retention, depth and opportunities, comparable entry ratings, age and progression at like experience and OVR. If only post-draft evidence exists, label it as selected/observed rookies, not the full class. The global RAT-02/03/04 and QB RAT-05 gates, position-player/specialist separation, natural-position roster minimums, legitimate position/role usage, and age targets are unchanged.

### Mandatory

| ID | Requirement | Required result |
| --- | --- | --- |
| RAT-06a | Invalid active player IDs | 0 |
| RAT-06b | Duplicate active player IDs | 0 |

### Pending

| ID | Metric | Reference |
| --- | --- | --- |
| RAT-01 | Mean overall | 76.41 |
| RAT-08a | Individual rating distributions by position | All bands plus p10/median/p90; no universal attribute curve |
| RAT-08b | Positional matchups and attribute balance | Pinned 2026 opening roster |

### RAT-07 | Full overall distribution (Monitor)

| Overall | 2026 opening count | Opening share | Design reference count |
| --- | ---: | ---: | ---: |
| Below 40 | 0 | 0.00% | 0 |
| 40-49 | 0 | 0.00% | 0 |
| 50-59 | 25 | 1.42% | 32 |
| 60-64 | 87 | 4.94% | 122 |
| 65-69 | 302 | 17.16% | 271 |
| 70-74 | 337 | 19.15% | 327 |
| 75-79 | 323 | 18.35% | 330 |
| 80-84 | 363 | 20.63% | 342 |
| 85-89 | 210 | 11.93% | 219 |
| 90-94 | 83 | 4.72% | 83 |
| 95-98 | 25 | 1.42% | 30 |
| 99 | 5 | 0.28% | 3 |

Compare each 50-89 band to the measured opener. Review a shift larger than 2 percentage points or 15% of opening share, whichever is larger. For a nonzero opening band below 5% of the roster, also review growth of at least 50% and 10 equivalent players in two consecutive comparable periods. Keep under-50 counts visible even when the opener has zero. These are review triggers. Report every band by position and role; always display position players, K and P separately with their own denominators and reference distributions. Keep club players, free agents and prospects separate. A passing combined count cannot mask a failing position-player gate. K/P count anomalies are investigated with specialist performance, career longevity and roster availability; a high-rated specialist alone is not evidence of a problem. Never reduce position-player talent to offset specialists.

## 06 Team ratings and competitive balance

### Starting targets and open questions

| ID | Type | Metric | 2026 opening | Initial range or rule |
| --- | --- | --- | --- | --- |
| TEAM-01 | TARGET | Team overall median and spread | Median 85; standard deviation 2.30 | Median 83-87; spread 1.73-3.11 |
| SIM-11 | PENDING | Wins, playoff turnover and repeated success or failure | Matched era and schedule | Establish normal ranges |

## 07 Roster management

### Mandatory

| ID | Requirement | Required result |
| --- | --- | --- |
| ROS-01 | Legal active roster and eligible unique assignments at required checkpoints | Zero illegal roster/lineup issues; apply the enabled minima and max, not an always-53 rule |

### Pending

| ID | Metric | Reference |
| --- | --- | --- |
| ROS-02 | CPU depth, FA pool quality, replacement rate and cap-compliance cuts | Set season/phase thresholds; isolate injury, role and market effects |

## 08 Draft classes

### Mandatory

| ID | Requirement | Required result |
| --- | --- | --- |
| DRF-01a | Prospects in a fresh generated class | 257; count full pre-pick pool |
| DRF-01b | Natural fullback prospects | 0 |
| DRF-01c | Pick and prospect identity consistency | No invalid or duplicate picks; match pool to picks |

### Pending and monitoring

| ID | Type | Metric | Reference or rule |
| --- | --- | --- | --- |
| DRF-02 | PENDING | Entry OVR by position and actual pick/round; early picks generally near 80 | Establish tolerances from generated classes; track scouting misses and late gems |
| DRF-03 | MONITOR | Position mix, archetypes, unsigned attrition and rookie utilization | Track 7-round / 224-slot baseline and actual picks; no-FB reallocation is approximate by position |

## 09 Progression and regression

### Mandatory

| ID | Requirement | Required result |
| --- | --- | --- |
| PRG-01 | Player development events, not MVP or season honors | Pre W3; Reg W5/W11/W18; documented playoff windows No extra W17 events, duplicate awards or stale overall |

### Starting targets and open questions

| ID | Type | Metric | Initial range or rule |
| --- | --- | --- | --- |
| PRG-02 | PENDING | Annual attribute change, peak age and decline | Define by position and career stage |
| PRG-03 | TARGET | Mature generated players rated 80+ / 85+ / 90+ / 95+ | Position players only, per 100 rostered players in pro years 4-7: 44.0-54.0 / 21.4-31.4 / 8.1-14.1 / 0.6-4.6 (display rounded; exact baseline +/- 5/5/3/2 points). Pool at least three classes. Report K and P separately against their positional reference distributions; do not use specialist inflation to compensate for position-player shortages. Historical combined references 44.6-54.6 / 22.0-32.0 / 8.2-14.2 / 0.7-4.7 remain comparison context only. |
| PRG-03b | PENDING | Career length, retirement and share of original entrants who reach each tier | Follow everyone from entry; don't count still-active careers as retirement |

### PRG-04 | League and positional participant age (Target)

NFL 2021-25 regular-season snap participants, age on September 1, equal weight per season. Use the same role groups and one observation per player-season in Madden (regular-season games played >0, age at Week 1). Audit each complete five-season period; for shorter windows report the annual means and mark the target Not tested. Single-season misses are review flags, not automatic failures. K and P have wider tolerances for small rooms and are assessed separately. No individual age limit or forced retirement.

| Position group | NFL mean age | Observed NFL annual range | Audit goal (years) |
| --- | ---: | ---: | ---: |
| All position players | 25.98 | 25.82-26.17 | 25.48-26.48 (+/-0.5) |
| QB | 27.92 | 27.76-28.24 | 27.32-28.52 (+/-0.6) |
| HB | 25.13 | 25.08-25.21 | 24.63-25.63 (+/-0.5) |
| WR | 25.57 | 25.32-25.77 | 25.07-26.07 (+/-0.5) |
| TE | 26.10 | 25.86-26.37 | 25.60-26.60 (+/-0.5) |
| OT (LT/RT) | 26.40 | 26.18-26.56 | 25.90-26.90 (+/-0.5) |
| OG (LG/RG) | 26.10 | 25.99-26.30 | 25.60-26.60 (+/-0.5) |
| C | 26.71 | 26.44-27.03 | 26.11-27.31 (+/-0.6) |
| DE (LE/RE) | 26.32 | 25.89-26.74 | 25.62-27.02 (+/-0.7) |
| DT | 26.42 | 26.04-26.79 | 25.82-27.02 (+/-0.6) |
| LB (LOLB/MLB/ROLB) | 25.79 | 25.64-26.08 | 25.29-26.29 (+/-0.5) |
| CB | 25.40 | 25.27-25.70 | 24.90-25.90 (+/-0.5) |
| S (FS/SS) | 25.93 | 25.85-26.02 | 25.43-26.43 (+/-0.5) |
| K | 28.46 | 27.74-28.97 | 27.46-29.46 (+/-1.0) |
| P | 28.23 | 27.54-29.17 | 27.03-29.43 (+/-1.2) |

v2.7.0 decision (2026-12-22): Jacob requested real-NFL age tolerances to diagnose excessive veteran longevity and poor prime-age retention. The range is the NFL five-season mean rounded to two decimals, plus/minus the larger of 0.5 years (1.0 for K/P) or the maximum annual deviation rounded up to 0.1 years plus 0.2. Report each natural position within merged groups diagnostically, as well as age 30+/33+, 8+ pro-year share, first-renewal survival and career exits. Those measures remain diagnostic under PRG-03b; no forced retirement or quota. A passing league average cannot mask a failing positional group. See Franchise/Franchise Audit Technical Guide.md for cohort and position mapping.

### PRG-05 | Age of elite and top-rated players by position (Monitor)

For every position, track Week 1 age independently for all club-rostered players, the 90+ OVR band, the 95+ OVR subset and the top 10 by OVR. Show counts, mean/median age, under-25, under-28, 30+ and 33+ shares, and age/service at first reaching 90+. Compare against the opening roster and comparable NFL elite-performance cohorts over at least five seasons; use position-specific benchmarks, not the all-participant age target. Use RAT-05 pooled left/right groups, show natural positions diagnostically, and keep K/P separate. Review persistent imbalance even if PRG-04 and RAT-05 pass. Do not establish new hard age limits or forced retirement.

For QB performance, also track the top 10 qualified regular-season passer-rating leaders (14 attempts per scheduled game). NFL 2021-25 reference: average age 28.46, 4.8 under 28 and 6.8 under 30 per season (annual ranges 3-7 and 5-9 respectively). For other positions establish comparable role-appropriate performance or honors cohorts; do not equate NFL stat rank or honors with Madden OVR. Until evidence supports positional elite-age tolerances, record the reference and trend as monitoring, not pass/fail.

v2.8.1 decision (2026-12-23): Jacob requested elite-age monitoring at every position rather than only aggregate age. Existing participant-age and rating-count targets are unchanged. See Franchise/Franchise Audit Technical Guide.md for measurement.

## 10 Salary cap

### Mandatory

| ID | Requirement | Required result |
| --- | --- | --- |
| CAP-01a | League salary cap | $301.20M at opening; at later checkpoints match the configured growth path |
| CAP-01b | Cap and new salary-demand growth | 6% annually with native rounding. Verify later years; use the formula, not a list of annual dollar values. |
| CAP-02a | Annual offer ceiling | $90M opening; later values follow the active rules for that year. |
| CAP-02b | Minimum salary by service and year | Verify opening amounts below and applicable floors at later checkpoints. |
| CAP-02c | Restricted free-agent tenders | Opening tiers: $3.547M / $3.674M / $5.811M / $8.107M. Match later-year rules. |
| CAP-03 | Payroll, room, bonus and penalty rollovers and transactions | Reconcile team totals against player cap hits and current-year dead money. Investigate unexplained differences separately from CAP-05. Verify selected contracts across rollover. |
| CAP-04 | Finance display at/above $1B | Correct units, signs, rounding and B suffix without altering value |

Annual scan: From archived saves, check the cap, each club's payroll, room and dead money, quality free agents and roster population. For closed years, scan owner cash, revenue and expenses. Detailed sampling: Years 1, 5 and 15. Add Year 30 for applicable cap, payroll and contract checks. For owner accounting use the last fully closed year; the final Post save does not close another offseason. Expand only where results drift or fail.

### League-wide target

| ID | Type | Metric | Target |
| --- | --- | --- | --- |
| CAP-05 | TARGET | League-wide cap usage at Week 1 | Aim for 90%; 85-95% on a rolling three-season average. Review single-season misses; no per-club spending floor. |

v2.5.0 decision: Add a provisional cap-usage benchmark to catch sustained overspending or underuse without penalizing normal year-to-year variance. Revisit after rookie deals are calibrated; keep CAP-03 reconciliation separate.

### Opening minimum salary by years of service

| Years | Minimum |
| --- | --- |
| 0 | $885K |
| 1 | $1.005M |
| 2 | $1.075M |
| 3 | $1.145M |
| 4-6 | $1.215M |
| 7+ | $1.300M |

## 11 Contracts and free agency

### Starting targets and open questions

| ID | Type | Metric | Initial range or rule |
| --- | --- | --- | --- |
| MKT-01 | PENDING | Signed salary and positional payroll balance | Compare sampled new deals by position, ratings tier, contract type and cap share. Distinguish accepted salary from cap hit. |
| MKT-03 | HARD | Expected salary demands in sampled years | Verify captured asks against the active position, overall, service and year rules. Record actual asks, not prefilled offers. |
| MKT-04 | HARD | Signed amounts, bonuses and actual pay across rollover | Sample the accepted deal and saved annual pay/bonus schedule. Verify it persists, follows its schedule and handles cuts or trades correctly. |
| MKT-02 | TARGET | Signable 80+ free agents at a single non-specialist position at camp | 0-2 clear; 3-4 review; 5+ holds sign-off until verified at Week 1. If 5+ persist at that position, fail this check. |
| MKT-02b | PENDING | Cap room, dead money, 85+/90+ unsigned and cap-compliance cuts | Investigate by phase before reopening salary bands |
| MKT-05 | TARGET | Original signed contract term mix, league and positional | Comparative NFL 2021–25 review bands below; route-separated, no hard gate until comparable coverage. |

### MKT-05 | Original contract length distribution (Target, comparative review bands)

v2.8.4 decision (2026-12-29): Jacob requested league-wide and positional signed-term targets before changing individual injury FA signings. Use verified 2021–2025 NFL contract-history original signed terms (8,899 ordinary veteran events: street FA, UFA and extensions; exclude drafted/UDFA initial contracts, tenders, practice squad and carryovers). Source: Over The Cap via [nflverse historical contracts](https://github.com/nflverse/nflverse-data/releases/tag/contracts), [dictionary](https://nflreadr.nflverse.com/articles/dictionary_contracts.html); exact retained source, route/usage splits and reproducible code in Franchise/Budgets/Research/NFL Contract Benchmarks/Veteran Follow-up/WorkingData/Term Study/Contract Term Benchmark.md. These are comparative reference targets, not mandatory quotas or a release blocker until equivalent transaction routes are confirmed. Keep all previous target values unchanged.

| Position | n | NFL pooled 1 / 2 / 3 / 4+ years (%) | Observed annual range 1 / 2 / 3 / 4+ (%) |
|---|---:|---|---|
| League | 8899 | 74.2 / 18.4 / 4.9 / 2.5 | 73.2–76.3 / 16.5–20.4 / 3.0–5.8 / 2.3–2.7 |
| QB | 408 | 74.5 / 18.4 / 2.7 / 4.4 | 70.3–79.5 / 15.4–25.3 / 1.1–6.1 / 2.2–7.7 |
| HB | 624 | 76.3 / 19.4 / 3.2 / 1.1 | 69.8–83.6 / 12.3–22.8 / 2.2–5.4 / 0.7–2.3 |
| WR | 1214 | 76.7 / 18.0 / 3.6 / 1.7 | 71.4–83.6 / 14.7–19.5 / 1.3–6.6 / 0.4–2.5 |
| TE | 595 | 74.5 / 18.5 / 5.0 / 2.0 | 69.3–80.4 / 15.2–26.4 / 2.1–7.5 / 0.9–3.4 |
| OT | 559 | 69.9 / 20.6 / 5.5 / 3.9 | 66.2–75.4 / 14.8–24.6 / 2.0–9.0 / 2.0–5.1 |
| OG | 507 | 74.2 / 17.2 / 5.5 / 3.2 | 71.3–76.4 / 15.3–18.6 / 4.3–7.1 / 1.8–5.3 |
| C | 352 | 74.1 / 17.6 / 5.4 / 2.8 | 68.6–81.2 / 10.1–22.8 / 2.5–7.2 / 1.4–3.8 |
| Front seven (pooled) | 2406 | 74.4 / 18.0 / 4.9 / 2.6 | 73.0–76.3 / 15.6–20.1 / 2.2–7.4 / 1.6–3.5 |
| Edge (reference) | 795 | 72.3 / 18.6 / 4.8 / 4.3 | 67.1–76.4 / 12.7–23.7 / 3.5–5.5 / 1.2–5.8 |
| Interior DL (reference) | 850 | 74.0 / 18.9 / 5.1 / 2.0 | 70.6–76.7 / 16.3–20.8 / 1.9–8.4 / 0–3.4 |
| Off-ball LB (reference) | 761 | 77.1 / 16.4 / 4.9 / 1.6 | 72.5–80.5 / 11.7–18.5 / 1.3–8.5 / 0.6–2.5 |
| CB | 1137 | 75.8 / 18.1 / 4.6 / 1.5 | 72.8–79.0 / 16.2–18.9 / 1.4–6.3 / 1.0–2.0 |
| S | 544 | 70.4 / 20.2 / 7.5 / 1.8 | 64.5–76.9 / 18.8–22.5 / 1.7–11.2 / 1.0–2.8 |
| K | 199 | 67.3 / 21.1 / 6.0 / 5.5 | 63.4–75.8 / 15.2–25.5 / 2.6–9.8 / 0–12.9 |
| P | 128 | 64.1 / 21.1 / 8.6 / 6.3 | 52.2–72.7 / 9.1–39.1 / 4.0–10.7 / 0–12.0 |

- Report exact original lengths 1–7 as well as grouped 1/2/3/4+; PCON is original term, PCYL is remaining years, never substitute one for the other. Distinguish signing event distribution from Week 1 stock. In small position-route cells (including specialists and unmapped roles) report descriptive counts, not quotas; group Madden DE/DT/OLB/MLB as front seven until role crosswalk can be validated. NFL FB/LS and LT/RT/LG/RG reference splits are in the detailed research.
- Separate rookie four-year initial drafted contracts, three-year initial UDFA contracts, tender/RFA, tags, extensions/re-sign, offseason UFA, street FA and in-season agreements. Trade carries existing contract unless a distinct new agreement is observed. Route shares (1/2/3/4+): SFA 79.9/18.6/1.3/0.1%; UFA 66.1/17.7/12.6/3.5%; extensions 10.7/17.2/29.0/43.2%. These drive implementation calibration; global pooled mix is secondary and route-composition sensitive. NFL securely dated regular-season UFA/SFA subset n1,139 is 70.1/28.4/1.5/0%, injury intent unknown. Actual min/base/signing bonus coverage incomplete: no numeric minimum/zero-bonus target.
- Use three-season pooled event shares and annual individual counts, plus full 15/30-year equal-season and pooled event shares. Compare observed annual bands only for equivalent transaction/role/position cohorts; persistent misses warrant diagnosis, not forced signing quotas. Report original and remaining Week 1 stock separately: verified 2026 active-list matched n1,227/1,728 (71% coverage), original mix16.6/10.2/15.6/57.5%; sensitivity 18.9/11.3/18.2/51.5%. Provisional stock sanity check, not a target.
- Existing matched SIM066 and SIM067 through2054 offseason FA observed n6,311: 4.8% one-year and46.6% four-plus; offseason UFA comparison differs in coverage/route mix but direction warrants native trace of asks, offered terms, accept/reject and actual PCON/PCYL/pay/bonus. MKT-03 and MKT-04 remain hard exact accounting. No tuning adjustment from these numbers alone.

## 12 Owner finances

### Mandatory

| ID | Requirement | Required result |
| --- | --- | --- |
| OWN-01 | Cash/income/expense and shared-revenue arithmetic | Reconcile sampled closed-year cash and ledger totals. Use the outgoing year's cap for shared revenue. |
| OWN-03 | Later-year expense rules | Compare sampled player and coach payroll, scouting, stadium upkeep and upgrades to their own rules and event changes. No blanket 6% expense assumption. |

### Pending

| ID | Metric | Reference |
| --- | --- | --- |
| OWN-02 | Financial health and expense trends at sample years | Track payroll, facilities and staffing costs versus revenue; flag unexplained jumps, flatlines and recurring losses |

## 13 Coaching and staffing

### Mandatory

| ID | Requirement | Required result |
| --- | --- | --- |
| STF-01 | CPU/delegated vacancies and duplicate coach assignments | 0 at settled Camp/Reg; report manual vacancies separately |
| STF-02 | Staffing recovers without forcing a manual-team hire | Verify saved signed roles, retry behavior and subsequent draft; no stuck vacancy loop |

### Monitoring

| ID | Metric | Reference |
| --- | --- | --- |
| STF-03 | Generated coach identities, role, salary, scheme and profile spread | Compare to pinned coach settings; do not conflate vacancies with manual delegation |

## 14 Release validation

### Mandatory

| ID | Requirement | Required result |
| --- | --- | --- |
| REL-01 | 30 seasons on release-equivalent build plus manual smoke checks | All applicable hard gates proven; no unresolved mature-period target failure |
| REL-02 | Enabled feature combinations and supported save modes | Verify installer contents and played-game/owner/UI cases Quick Sim cannot prove; fullback removal must remain intact |

## How to report

Default to a brief chat summary. If a saved report is requested, record the checklist standard version and build identifier in its header. Show each original target, whole-run mean, existing period means and trend; include five-season blocks, annual range and meaningful drift for progression and other recurring measures. Then list findings with IDs, first affected period and evidence. Keep draft entry, pro years 4-7 and the mature league separate. Missing evidence is Not tested, not Pass.

