# Franchise Audit Checklist

Madden NEXT 27 - PC Edition | Standard v2.5.0

Acceptance standard: Use the metric IDs and targets here. A miss calls for diagnosis, not a new target. A test result or conversation does not replace the standard. Record the explicit decision and reason, then update the version, before changing a target. See Franchise/Franchise Audit Technical Guide.md for measurement and reporting. Use Franchise/Franchise Experiment History.md to log changes and their effects without changing this standard.

| Tuning | Final validation |
| --- | --- |
| 15-year simulation | 30-year simulation + manual checks |

| Category | What it means | Checks |
| --- | --- | --- |
| HARD | Must pass when applicable | 26 |
| TARGET | Current range; revisit after more runs | 37 |
| MONITOR | Track; not a pass/fail limit | 15 |
| PENDING | Range not yet set | 13 |
| Total | Standard coverage, not a run score | 91 |

| Period | What to look for |
| --- | --- |
| Year 1 | Opening roster |
| Years 2-5 | Contract renewals |
| Years 6-10 | League development |
| Years 11-15 | Generated players take over |
| Years 16-25 | Long-term stability |
| Years 26-30 | Late-career stability |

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

Two reference populations: 1,759 club players in the design target, and 1,760 in the measured 2026 opener. Both include injured club players and exclude free agents and prospects. Scale the elite count gates to the design population; use the opener for band drift.

### Approved targets

| ID | Metric | Target | Acceptable range |
| --- | --- | --- | --- |
| RAT-02 | Players rated 90+ | 116 | 96-136, scaled |
| RAT-03 | Players rated 95+ | 33 | 29-37, scaled |
| RAT-04 | Players rated 99 | 3 | 1-5, scaled |
| RAT-05 | Quarterbacks rated 90+ | 5 | 4-7, not scaled |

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

Compare each 50-89 band to the measured opener. Review a shift larger than 2 percentage points or 15% of opening share, whichever is larger. For a nonzero opening band below 5% of the roster, also review growth of at least 50% and 10 equivalent players in two consecutive comparable periods. Keep under-50 counts visible even when the opener has zero. These are review triggers; RAT-02 through RAT-05 keep their existing gates. Report every band by position and role; keep club players, free agents and prospects separate.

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
| PRG-03 | TARGET | Mature generated players rated 80+ / 85+ / 90+ / 95+ | Combined population, per 100 rostered players in pro years 4-7: 44.6-54.6 / 22.0-32.0 / 8.2-14.2 / 0.7-4.7. Pool at least three classes. Compare each position with its own reference distribution, not these league-wide ranges. |
| PRG-03b | PENDING | Career length, retirement and share of original entrants who reach each tier | Follow everyone from entry; don't count still-active careers as retirement |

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

Default to a brief chat summary. If a saved report is requested, record the checklist standard version and build identifier in its header. Show the original target by period, then list findings with IDs, trends, first affected periods and evidence. Keep draft entry, pro years 4-7 and the mature league separate. Missing evidence is Not tested, not Pass.
