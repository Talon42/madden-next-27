# Madden NEXT 27 | Choosing a replacement development engine

Research decision • Franchise Audit Checklist v2.5.0 • Comparison parent SIM-018 • No accepted franchise baseline

**Recommendation.** Take the learning and aging curves called **Core14** in the tables to a limited future integration test, with the version without direct performance adjustments (Core14Quiet) as the control. Treat career development as a process of acquiring skills and losing physical capacity. Statistics provide additional evidence about a small part of that process. Discard PP and the tier system. The archives support a small, reversible QB accuracy correction. They do not support paying an entire offensive line for the same team results.

**No release-ready candidate emerged.** The period averages are substantially better than guarded native or either original System B implementation. The distribution still has too many 75-79 players, shortages at CB and excess linebackers, and unstable individual seasons. The model underpredicts known late SIM-018 elite supply. That limits how precisely it can guide changes.

[Detailed comparison tables](Comparison%20tables.md) cover all 20 active natural positions, each rating band, the alternative systems, entries and exits, and separate donor tests. [Research methods and file guide](Methods.md) describes the assumptions and how to reproduce the work.

## 1. What the archives say about player performance

I matched four saved 2026-40 franchises, SIM-013, 014, 016 and 018. I reconstructed 102,624 matched player-seasons and checked that all three regular-window point sums matched the existing caches. The held-out analysis used 34,810 comparable adjacent-window pairs and 12,457 consecutive-season pairs. Positions were fitted and tested individually. There were no eligible natural FB players.

B1 is the difference between a player's native PP score and expected PP. B2 measures the difference between his opportunity-adjusted efficiency and expected efficiency. Both expectations use position, age, experience, OVR, role and observed workload. B2 includes opponent and related team context. The comparison predicts both next-period PP and next-period efficiency. Rewarding a player for PP because he will accumulate more PP would be circular if it mainly reflects the same role, team or play selection.

The entries below are **percent reductions in held-out mean squared prediction error** over a controls-only model. For example, 18.89 means that adding B2 to the controls removed 18.89% of their squared error. Negative means the prediction got worse. The last two columns also give the controls access to all current attributes, games, starts and team context.

| Next season's efficiency | Pairs | B1 | B2 | B1 with richer controls | B2 with richer controls |
|---|---:|---:|---:|---:|---:|
| QB | 409 | 14.68 | 18.89 | 11.95 | 15.69 |
| HB | 730 | 1.24 | 3.40 | 0.53 | 1.05 |
| WR | 1,190 | 0.19 | 0.92 | -0.10 | 0.38 |
| TE | 358 | -0.43 | 17.93 | 0.09 | 1.05 |
| LT | 500 | 1.50 | -0.03 | 0.05 | -0.24 |
| LG | 501 | 0.85 | -0.39 | -0.27 | 0.29 |
| C | 438 | -2.39 | -0.27 | -0.50 | 0.10 |
| RG | 417 | 0.83 | 0.00 | 0.20 | -0.22 |
| RT | 570 | 0.51 | 0.08 | 0.54 | -0.21 |
| LE | 519 | 12.90 | 11.72 | 3.22 | 1.28 |
| RE | 456 | 5.02 | 14.96 | 8.61 | 5.85 |
| DT | 972 | 6.22 | 11.13 | 5.58 | 3.20 |
| LOLB | 594 | -4.28 | 10.13 | 1.99 | 5.59 |
| MLB | 631 | 14.12 | 26.02 | 28.67 | 34.43 |
| ROLB | 669 | 6.75 | 13.43 | 4.82 | 6.50 |
| CB | 1,310 | 10.36 | 12.66 | 3.75 | 1.11 |
| FS | 552 | 11.14 | 13.71 | 4.04 | 4.49 |
| SS | 710 | 24.65 | 22.57 | 8.53 | 8.31 |
| K | 460 | 0.20 | 0.47 | -0.11 | -0.08 |
| P | 471 | 0.00 | 0.16 | 0.15 | 0.22 |

### Where the added complexity pays for itself

- **QB is the strongest actionable case.** B2 beat B1 by 4.21 percentage points on next-year efficiency, with a descriptive archive-season bootstrap interval of +2.01 to +6.20. Adding B2 to a model already using B1 gained 4.06 points. The advantage over B1 survived current attribute controls, a 12-start minimum in both years (17.14 vs 13.20) and evaluation on SIM-018's withheld seasons (28.21 vs 24.87). Adjacent-window gains were smaller, 5.60 vs 4.58. B1 edged B2 for predicting next year's PP, 12.90 vs 12.05. Use the season's efficiency evidence for a small accuracy adjustment.
- **HB, WR, TE.** The standout TE result almost vanished once the actual attributes and context were supplied. Re-awarding known catching ability would count it twice. HB and WR improvements were small. Keep their rates as diagnostics until better target, blocking or route information is available.
- **All five OL positions.** B1 reduced error predicting future PP by 20.28-25.98%. In 1,414 same-team pairs of starting linemen, own PP residual correlated 0.900 with the other linemen's residual. Correlation with own future PP was 0.445 and teammates' correlation with his future PP was 0.431. Subtracting teammate PP left only 0.085. Individual sacks-allowed efficiency had only 0.005 year-to-year correlation. There were just 39 qualifying team changes. Use practice, role and aging for blocking. Team results remain a unit-level diagnostic.
- **Defense.** MLB and the outside linebackers show residual persistence. The MLB signal survives even a retrospective comparison controlling for the next season's attributes and role (22.24% for B2 vs 11.55% for B1). But the data cannot distinguish the player from every assignment. Across 49 team-changing front-seven pairs, efficiency correlation was only 0.099, versus 0.427 over 1,778 same-team pairs. Secondary results were stronger across the 31 changes (0.438), but small and pooled. Passes defended without targets can reward being targeted. Do not treat silence as a coverage failure. A positive-only LB/safety variant added complexity without a consistent distribution win.
- **K/P.** Neither signal added a dependable rate prediction after controls. Accuracy and power already have unusually large OVR effects. Practice accuracy cautiously. Age power separately.

This is evidence of repeatability in Madden's simulation. It cannot identify innate NFL ability. Changes in ratings from the original progression system can themselves influence later stats. The future-control check is an attribution diagnostic only. It cannot be used when forecasting a game yet to be played.

## 2. Why I would replace both original B designs

All figures here are offline means across eight paired seeds in each of two donor environments. The rating columns are scaled Week 1 counts. The last column is pooled generated survivor quality with equal class weights.

| Development rule | 90+ Y2-5 | 90+ Y6-10 | 90+ Y11-15 | 95+ Y11-15 | Pro years 4-7 per 100 at 80 / 85 / 90 / 95+ |
|---|---:|---:|---:|---:|---|
| SIM-018 saved career | 155.7 | 150.7 | 110.4 | 19.7 | 57.5 / 20.5 / 7.9 / 1.0 |
| SIM-018 resampled control | 159.9 | 150.1 | 83.9 | 14.4 | 58.2 / 20.0 / 5.3 / 0.7 |
| Guarded native | 107.0 | 51.1 | 4.0 | 0.3 | 23.5 / 3.7 / 0.1 / 0.0 |
| Guarded, extra proxy preseason | 113.9 | 59.0 | 7.8 | 0.3 | 24.3 / 4.5 / 0.4 / 0.0 |
| Awareness practice only | 94.5 | 38.7 | 1.6 | 0.0 | 31.4 / 5.8 / 0.0 / 0.0 |
| Technique practice only | 95.2 | 39.9 | 2.3 | 0.0 | 34.7 / 8.3 / 0.0 / 0.0 |
| B1 games only | 93.3 | 36.9 | 2.0 | 0.1 | 20.2 / 2.8 / 0.0 / 0.0 |
| B2 games only | 88.8 | 34.6 | 1.9 | 0.1 | 19.6 / 2.1 / 0.0 / 0.0 |
| B1 plus awareness | 99.1 | 42.9 | 5.0 | 0.1 | 31.0 / 6.2 / 0.4 / 0.0 |
| B2 plus awareness | 95.9 | 39.6 | 2.9 | 0.2 | 30.4 / 5.8 / 0.1 / 0.0 |
| B1 plus technique | 101.1 | 45.5 | 7.1 | 0.1 | 34.3 / 8.2 / 0.5 / 0.0 |
| B2 plus technique | 97.2 | 42.0 | 4.6 | 0.2 | 34.0 / 8.2 / 0.2 / 0.0 |
| B1 plus triple technique practice | 131.5 | 108.4 | 73.1 | 4.4 | 64.4 / 28.2 / 6.9 / 0.4 |
| B2 plus triple technique practice | 129.1 | 110.7 | 75.9 | 4.4 | 64.1 / 28.7 / 7.0 / 0.4 |
| **Core14** | **130.6** | **125.6** | **110.8** | **29.5** | **45.3 / 22.8 / 10.5 / 3.2** |

The original practice proposal has too little cumulative development. A QB entering at 22 and zero service receives an expected 2 × (1 + 5/6 + 4/6 + 3/6 + 2/6 + 1/6) = 7 raw practice points before taper across the entire window, about three OVR from awareness. A three-year HB gets just four raw practice points. A correctly centered performance residual averages near zero. It cannot generate the improvement that an ordinary young professional needs. B2's better QB predictions do not solve that arithmetic.

Keeping the same practice budget and redirecting it to technique improved maturation modestly and did not recreate the opening peak on average. Tripling the budget moved too many players into the low 80s while still starving the 95+ group. B2 with triple awareness practice had 56.7% at 80+, just 2.8% at 90+ and 0.07% at 95+. The needed ingredient is variation in *how much* players learn over several years, alongside position-appropriate skills.

### Does the elite taper protect stars?

Yes. Holding SIM-018's exact archived inputs and opening ratings fixed over the three regular windows, 528 player-seasons began at 95+. The symmetric B2 taper turned -0.529 expected raw negative points into -0.264. It also cut +0.531 to +0.265. The net was nearly zero in both cases, but the symmetric version slowed movement in both directions. At 90-94 it reduced negative points from -0.497 to -0.421. Unsupported players had no game adjustment under any rule.

| B2 technique version | Expected + / - at 90-94 | Y2-5 95+ | Annual fraction of 95+ falling below, Y2-5 |
|---|---|---:|---:|
| Symmetric | +0.432 / -0.421 | 26.70 | 12.57% |
| Same positive taper, full losses | +0.432 / -0.497 | 24.59 | 15.30% |
| No taper | +0.509 / -0.497 | 26.73 | 14.16% |
| Steeper positive taper, full losses | +0.360 / -0.497 | 24.20 | 15.47% |

The first column isolates arithmetic. The next columns allow roster feedback. A positive-only taper on a centered noise signal creates a negative expected change even for appropriately rated players. **Apply diminishing returns to positive learning. Leave the signed game correction symmetric and small. Keep physical decline independent of OVR.** This avoids both automatic elite protection and a hidden annual star tax.

## 3. The replacement I would test

Core14 is a research label. The player-facing explanation is simple. Players differ in how quickly they learn. Repetitions help, even in practice. Athleticism fades on its own clock. A QB who consistently throws better than his ratings predict can gain a little more accuracy. A lightly used player is never charged for missing opportunities.

### Three controls to expose first

| Lever | Trial value | Next sensitivity | What it changes |
|---|---:|---:|---|
| Career learning scale | 22 raw skill points per unit of learning | 21-23 | Number and quality of developing starters. Affects both early and mature supply. |
| Variation between players | 2.2 learning-factor units per standard deviation | 2.0-2.4 | Separation between modest careers and breakouts. Clipping also changes the mean, so recheck the middle bands. |
| Physical loss multiplier | 1.15 times the age slope | 1.00-1.25 | Age-specific loss and elite duration. Faster losses can create more vacant roles and weaker veteran depth. |

The accessibility of three controls is a design choice. The engine still needs fixed age anchors, practice allocations and a small QB model. Freeze these for the first test. The high-end curvature and QB-specific learning factor are important secondary assumptions. They are not independent of the three levers.

### Exact annual calculation tested

Let e be completed seasons, a current age and R current native OVR. All random variates below are standard normal unless stated otherwise. Use the same rule at every franchise date.

1. **Time to learn.** Set tau = 0.76 × 2 for HB, 0.76 × 3.7 for QB, OL and K/P, and 0.76 × 2.8 for others. Compute f(e) = exp(-e/tau) - exp(-(e+1)/tau). Move 35% of f(0) into f(1) for every career. This spreads the fastest learning over two seasons and gives rookies time to adjust. No franchise-year exception.
2. **Individual growth.** Draw Z once per player, U once per season. Learning factor m = clamp(-0.75 + 2.2Z + U, -0.12, 4). There is no fixed ceiling or draft pedigree factor. This is a strong assumption about differences between people. A poor learning year can cost a small amount of skill even without playing. Limited opportunity itself never triggers a loss. This form risks making too many careers depend on one draw. See the limitations below.
3. **Position and opportunity.** Let c be the three regular confidence weights defined in Methods. Work factor = 0.8 + 0.4 × mean(c). Let d be the unrounded native OVR sensitivity of one skill point split 45/32/23 as below. Scale = clamp(0.39/d, 0.35, 1.6), with a further ×1.20 for QB. This corrects for different units of attribute leverage, especially KAC. No OVR points are written. With no special QB factor, the matched CoreEven scenario averaged 2.86 elite QBs in Years 11-15 versus 4.18 in Core, an isolated test using the less restrictive curvature.
4. **Raw learning.** D = 22 × f(e) × exp(-0.13 × max(0,a-27)) × m × work factor × scale. If D is positive multiply by 1 - clamp((R + 0.055D - 50)/50, 0, 1)^14. This continuously reduces gains as a player approaches the maximum. The small forward term also slows very large projected jumps. There is no count or rating-band lookup.
5. **Learn the skills.** In order, apply 45% of D to awareness, 32% to the primary skill and 23% to the secondary skill. For positive changes multiply each allocation by min(1,(100-current attribute)/14). Re-read the attribute if repeated. Round each signed amount by taking the integer part of its magnitude and awarding the remaining fraction with that probability. Restore the sign and clamp to 0-99. Discard overflow. Example, +1.25 gives +1 three quarters of the time and +2 otherwise.
6. **QB only.** Add to THA the stochastically rounded value of clamp(sum(c × clip(B2 residual,-2,2))/2,-2,2) across regular windows and up to one postseason game. Recompute native OVR. Zero attempts give zero correction. Four full games at +1 in one window give +0.5 expected THA, and three such windows give +1.5. The maximum is two accuracy points either way. A supported bad season can lower accuracy even on an elite QB.
7. **Aging.** At annual rollover, advance age and service once. Set a player-specific wear factor W = clamp(1 + 0.22 × independent lifetime draw, 0.45, 1.6). For each physical attribute, subtract a stochastically rounded 1.15 × W × min(4, slope × max(0,new age - onset)). Clamp and recompute native OVR. Age eligible free agents too. Football skills do not receive the physical multiplier.

| Position | Primary | Secondary |
|---|---|---|
| QB | THA | THA |
| HB | BTK | CAR |
| WR | CTH | CTH |
| TE | CTH | RBK |
| LT, LG, C, RG, RT | PBK | RBK |
| LE, RE, DT, LOLB, MLB, ROLB | TAK | TAK |
| CB | AWR | CTH |
| FS, SS | AWR | TAK |
| K, P | KAC | KAC |

This tested version has a limitation for pass rushers. Madden lacks separate rush-technique ratings in this mapping, so their trainable skill mix can overemphasize tackling. AWR receives 77% at CB and safety. Recheck matchups before adopting that choice.

| Physical attributes | Onset age | Slope, raw attribute points per additional year |
|---|---|---:|
| SPD, ACC, AGI, JMP | HB 25, QB/OL/K/P 29, others 27 | 0.32 |
| STR | 30 | 0.22 |
| THP | 32 | 0.27 |
| KPR | 34 | 0.32 |
| STA, INJ | 28 | 0.17 |

For example, at average wear, an HB entering age 29 loses 1.472 expected speed points and an OL entering the same age loses zero. A QB entering age 35 loses 0.932 expected arm power and retains learned accuracy unless his evidence changes it. Do not interpret the anchors as precise NFL estimates. [Running-back career data](https://www.footballperspective.com/a-closer-look-at-running-back-aging-patterns-part-ii/) supports earlier workload decline, while [tackle survival data](https://www.footballperspective.com/dbrickashaw-ferguson-and-how-tackles-age/) and [PFF's selection-bias analysis](https://www.pff.com/news/nfl-investigating-positional-aging-curves-with-pff-war) explain why aging must be separated from who remains employed. [NFL tracking research](https://www.nfl.com/news/next-gen-stats-introduction-to-pressure-probability) illustrates the missing blocker-attribution detail.

## 4. Stability and audit verdict

These are means of 16 conditional paths. Years 16-30 reuse measured incoming classes and team slots with new player identities and new development draws. They are extrapolations. In Years 11-15 the model still averages 106 inherited club players. In Years 26-30 it averages zero.

| Period | 90+ | 95+ | 99 | QB 90+ | Mean OVR | Annual observations meeting all four elite ranges |
|---|---:|---:|---:|---:|---:|---:|
| Approved RAT-02/03/04/05 | 96-136 | 29-37 | 1-5 | 4-7 | Pending | Diagnostic only |
| 2-5 | 130.58 | 36.63 | 2.59 | 6.67 | 77.40 | 37.50% |
| 6-10 | 125.63 | 35.99 | 3.15 | 5.70 | 77.12 | 25.00% |
| 11-15 | 110.82 | 29.51 | 3.29 | 4.15 | 76.39 | 26.25% |
| 16-25 | 105.31 | **27.98** | 3.96 | 4.22 | 76.39 | 8.75% |
| 26-30 | 108.28 | 29.27 | 4.79 | 5.01 | 76.32 | 13.75% |

**Only 90 of 464 post-opening annual observations** met all four elite ranges together. RAT-02 alone was in range 87.5% of the time, RAT-03 46.6%, RAT-04 68.5% and RAT-05 67.7%. The highest single scaled 90+ count was 152.65. Narrow bands and small QB counts matter. The joint percentage is a diagnostic, not a new acceptance criterion.

**Generated maturity, PRG-03.** The first seven complete classes averaged 45.30 / 22.77 / 10.46 / 3.22 per 100 at 80 / 85 / 90 / 95+, within 44.6-54.6 / 22-32 / 8.2-14.2 / 0.7-4.7. Ten of 16 paths met all four. The later synthetic classes averaged **44.54 / 21.63** / 10.14 / 3.11. Only seven of 16 paths met all four. Class weights are equal. These are combined rostered-player gates, never imposed per position.

**RAT-07 and RAT-08.** In Years 26-30, the 65-69, 75-79 and 85-89 shares were 13.24%, 25.31% and 8.74% against 17.16%, 18.35% and 11.93%. Each crosses a review trigger. The mean looks almost perfect while the middle remains compressed. Years 11-15 had about 13.1 elite WR and 24.4 elite OL versus opening 13 and 21, but only 7.0 elite CB versus 12 and 6.6 MLB versus 2. Primary QB averaged only 79.71 versus 83.84 at opening. HB/WR/LT were 83.69/86.89/82.84 versus 85.69/87.97/85.84. An adequate count of star QBs can coexist with poor ordinary starters. WR primary stamina averaged 60.77. Do not infer statistical, injury or payroll recovery from the league mean.

**95+ turnover.** Rates count crossings among all below 95 and exits among those already 95+. A player leaving club rosters may still be signable. Counts are raw mean annual transitions into each destination period. The slight difference from scaled stock is intentional.

| Period | Entered from below | Entry rate | Fell below | Left clubs | Total exit rate |
|---|---:|---:|---:|---:|---:|
| 2-5 | 6.06 | 0.36% | 4.08 | 0.12 | 12.46% |
| 6-10 | 5.06 | 0.30% | 5.60 | 0.10 | 15.70% |
| 11-15 | 4.08 | 0.24% | 5.36 | 0.09 | 17.77% |
| 16-25 | 4.50 | 0.26% | 4.34 | 0.08 | 15.97% |
| 26-30 | 4.34 | 0.25% | 4.15 | 0.14 | 14.79% |

The result depends heavily on **longer elite tenure**. The saved parent had 6.2 crossings up and 40.18% total exits per year in Years 11-15. The resampled native control reproduced a 39.93% exit rate but only 3.11 upward crossings. Core14 had fewer upward crossings than the saved parent. Its tiny number of elite roster departures warrants investigation. The model might be exaggerating how reliably younger stars stay employed.

**Retention and career length.** Of 1,485 original SIM-018 club rookies across the first seven cohorts, 583 were on clubs in pro year 4 and 688 in pro year 7. These are separate snapshots and allow returns. The native feedback model averaged about 787 at year 4 and 694 at year 7 from 1,484. Core14 averaged 884 and 755 from 1,513. These discrepancies preclude claims about retirement or full-draft survival. The primary check needed is the movement into and back out of free agency around the first contract. Zero roster appearances should not be coded as confirmed retirement.

### Which parts earn their complexity?

- **Learning schedule.** Early exploratory Curve had 2.60% of retained rookies gaining 10+ OVR in Years 11-15. Core14 reduced that to 0.10%, versus 1.43% observed. The median stayed zero. The 99th percentile was 7.2 vs 11.5 observed. Several settings changed here. This is a warning that the smoother schedule may suppress exceptional rookies too much, not proof of a single causal lever.
- **Free-standing physical aging.** With Core's learning held constant, substituting native aging increased middle 90+ from 126.89 to 141.82 and middle 95+ from 37.95 to 42.78. The native version did better on generated maturity. Age-dependent physical loss is worth keeping separate and testing against actual career ages.
- **Upper-end curvature.** In Years 26-30 the matching schedules with no OVR learning taper, exponent 20 and exponent 14 produced 10.58, 6.60 and 4.79 perfect ratings. Full downside remains. This is the most direct evidence for the positive-learning brake.
- **Performance.** Core14Quiet still uses practice and repetitions. Removing the QB correction improved the main period means on several metrics, with 113 of 464 annual joint hits versus 90. Core14 and Quiet both met all first-class maturity ranges in 10/16 paths. In the extrapolated cohorts Core14 did so in 7/16 versus 3/16. Direct QB evidence is justified by individual prediction and the design goal of recognizing exceptional play. It has no proven league-stability benefit. If simplicity and aggregate stability alone decide, choose Quiet.
- **New donor conditions.** A repeat-performance sensitivity placed Core14 at 107.78 / 27.58 for late 90+/95+. A separate 20-path transfer check on SIM-013 and SIM-016 donors yielded 113.21 / 28.68 and 3.91 elite QBs in Years 11-15. Years 26-30 in transfer averaged 110.58 / 29.54 / 4.12 / 4.91. The ranking against native holds, but the 95+ boundary does not.

### What can be trusted

The tests of score persistence describe archived games. The paired arithmetic describes known inputs. The career trajectories are estimates with a significant error floor. The native control predicts 83.91 late 90+ instead of 110.43 observed, and 14.39 late 95+ instead of 19.75. The current comparison harness uses identical whole-season donors for both scores with explicit workloads. The project's earlier PP-only feedback forecasts sometimes tracked aggregate counts better. Do not transfer those error figures to this experiment or add the apparent error back to Core14.

No targets were changed. PRG-01 event behavior, native roster legality, actual draft pool, owner and CPU decisions, CAP-03 reconciliation, CAP-05 rolling use, MKT, starters' health, TEAM-01, SIM, DEF, PLY and release checks are **not tested for any replacement**. The payroll and sim-stat engines were never run. The current 85-95% rolling league cap target and all other checks stand. Higher retention may increase second contracts or crowd out affordable players. The parent ended at 65.56% rolling usage. Monitor real demands, accepted pay, dead money, camp and Week 1 FA supply before attributing a change to ratings.

## 5. Future integration decision

Keep the native attributes and PORC because gameplay, team evaluation and contracts consume them. Keep a separate physical and learning clock because a veteran can still read a defense while losing speed. Keep scheduled evaluations because they bound noise, make changes explainable to the user and preserve the existing PRG-01 calendar. No evidence supports retaining native PP, discrete packages or effective-age buckets in the new engine.

A replacement must suppress both native rating writers without losing age/service increments, career metadata, roster processing or retirement sequencing. Own only permanent development changes. Preserve the user's progression option, manual camp, before-images, career notifications, tendency refresh and native OVR recomputation. Use one identity across trades, free agency, save-as and reloads. Persist the evidence already consumed and the franchise random seed. Do not let a recycled PGID inherit another player's development. Do not let an event or a reload draw twice.

The tested curve is **annual**. It updates after observing a donor season, then ages the player. A compatible live design would accrue the annual budget, book practice at Pre W3, book the incremental exposure component at W5/W11/W18, and use eligible playoffs for the remaining bounded evidence. Apply the same pre-season reference values, deterministic rounding carry and once-only ledger. No extra W17 event. The timing changes roles and statistics, so this is an untested integration proposal. Validate intermediate trajectories and the exact PRG-01 events before treating it as equivalent. A compatible future build would need the shared runtime and a verified save-state strategy.

**First future test.** Run one matched season with Core14 and Quiet, capturing controlled and simulated games at every checkpoint, one trade, an injured starter, an idle reserve and a reload. Prioritize whether the grade predicts later QB efficiency in played games, whether year-four players really disappear into the FA pool, and whether low-rated starters can win opportunities. A full 15-year tuning career and 30-year release-equivalent career with manual checks would follow only after these failure modes are understood. No installation, game, database, staging or live simulation work was performed.
