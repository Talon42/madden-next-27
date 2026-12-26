# Madden NEXT 27 | Choosing a player progression system

Decision brief for Madden NFL 2005 PC • Franchise Audit Checklist v2.5.0

**Choose B, practice plus performance above expectation, for offline development.** Keep A as the comparison that preserves most of Madden. Choose C only if the evidence shows that a player's previous opportunities materially improve decisions about how much to trust a breakout.

The change I would make first is to stop paying for the same thing twice. A 94 QB producing like a 94 has demonstrated the value already in his ratings. A 79 QB producing like a top starter over meaningful playing time has given us a reason to revise them. A reserve has given us less information. He can still learn.

This is a design recommendation. No candidate has been fitted, simulated or passed the audit. All numerical settings below are starting hypotheses. The career counts below come from existing archives. The individual examples are calculations on synthetic players.

## 1. What needs fixing

SIM-018 is the comparison parent (Run-20261221-233336-24291, database e8786bc0, runtime d5a4134c). No accepted franchise baseline is designated. The older configuration summary in Experiment History predates the SIM-018 entry.

| Week 1 measure | Years 2-5 | Years 6-10 | Years 11-15 | Approved range |
|---|---:|---:|---:|---:|
| SIM-018 90+ | 155.7 | 150.7 | 110.4 | 96-136 |
| SIM-018 95+ | 48.3 | 42.8 | 19.7 | 29-37 |

The 90+ peak was 167.6 scaled, with 160 of 166 actual players from the opening population. Early 99 averaged 14.1 against 1-5. Late elite QBs averaged 2 against 4-7. Late 75-79 share was 26.97% against the opener's 18.35%. The mature generated population already had **too many 80+ and too few 85+ and 90+**. A uniform increase in learning would start in the wrong place.

In SIM-016 the opener had 163 players at 82-89 with 0-3 years of service. Generated leagues averaged 73.4 in the comparable group in Years 11-15. Many inherited players had strong physical traits and room to gain awareness. In a fixed-attribute diagnostic, restoring opening awareness left only 43 of 184 new inherited elites at 90+. This identifies a powerful contributor. It does not imply awareness should be removed or that generated athleticism is correct.

### A new check on who enters and leaves 95+

I matched consecutive Week 1 club populations using the archive's composite player identity, then checked Post attributes against the pinned annual physical tables. These are **raw transitions** for accounting. The audit still uses normalized count gates. For each interval, ending stock equals starting stock plus crossings up, less crossings down and exits from clubs, plus incoming players already at 95+. The last term was zero in both intervals.

| SIM-018, four transitions each | 2026 to 2030 | 2036 to 2040 |
|---|---:|---:|
| Starting 95+ | 30 | 28 |
| Rose into 95+ while rostered | 34 | 23 |
| Of those, under 30 at the next Week 1 | 20 | 11 |
| Of those 34 or 23, offense including OL | 18 | **1** |
| Stayed on a club but fell below 95 | 14 | 31 |
| Left the club population while 95+ | 2 | 7 |
| Ending 95+ | 48 | 13 |
| Starting player-seasons at 95+, age 30+ / total | 69 / 170 | 60 / 85 |
| Downward crossings reproduced exactly by aging from a 95+ Post rating | 13 / 14 | 30 / 31 |

The 23 late arrivals were 8 CB, 5 DE, 4 K, 4 safeties, 1 MLB and 1 TE. **Zero QB, HB, WR or linemen.** In the same late interval SIM-013, SIM-014 and SIM-016 had 11 of 13, 8 of 9 and 9 of 11 arrivals on offense respectively. Those runs had fewer total arrivals and the opposite positional bias. Different builds and seeds prevent a causal comparison.

In the four archives together the annual calculation reproduced 81 of 85 late downward crossings from a Post rating still at least 95. These are repeated player transitions, not independent trials. An exit can mean free agency or disappearance. The observed aging step was sufficient to explain the drop in these matched cases. That does **not** establish that physical decline was excessive. The older, thinner group had fewer points to spare.

I also checked an intentionally unrealistic upper bound. Among SIM-018 club player-seasons under 30 and rated 80-94 in 2036-40, holding physical traits fixed and setting only AWR and THA to 99 could reach 95 for 62 of 72 QB observations. For OL, setting AWR, PBK and RBK to 99 could reach it for 289 of 297. This separates impossible cases from possible ones. It says nothing about how many can reasonably learn enough in time.

**Design implication.** Measure how soon good young players break through, which positions do it, and how long they stay there. Slower aging alone would retain many of the same veterans and could enlarge the early peak. More generous awards alone would also hit the richer opening pipeline.

### Why I would retire award shares as the main tuning objective

The fixed-cutoff calibration used 43,313 supported regular windows out of 77,808. The same QB and OT cutoffs qualifying roughly 11% for the top award in SIM-018 qualified over 20% in older histories. In the 40/30/20/10 comparison the historical feedback forecast gave 75.4 late 90+ and 8.0 late 95+, versus 98.0 and 26.7 with current-score donors. Raising selected high awards pushed the peak from 168.1 to 190.9 and late 95+ only to 12.1 in the primary forecast.

Keep the approved 50/25/15/10 fit and the 40/30/20/10 comparison as controls. B and C explicitly propose replacing positive-tier frequency as a design objective. The acceptance standard stays intact.

## 2. Rules shared across designs

- Honor progression enabled/disabled, Pre W3, regular W5/W11/W18 and the corrected eligible playoff boundaries, including native early completion where applicable. No extra W17, idle-team or Pro Bowl award. A checkpoint can legitimately produce zero. Consume each game once, even across trades, byes, reloads or a postseason bye.
- Use actual base attributes. After each write clamp to 0-99 and refresh native PORC overall and PTEN tendency. Preserve before-images, notifications and morale semantics where applicable. Validate those explicitly when replacing a package. Never write an OVR bonus. Keep manual Training Camp separate and fixed across comparisons.
- Keep the SIM-018 annual PYRA pass in all first comparisons. Increment age and service once, take x = min(17, max(new service, new age - 24)), and select by position, pre-pass OVR band and x. Each physical value becomes floor(old × percentage / 100), clipped to 0-99. Refresh phase and ratings. Include eligible unsigned players. No game-driven increases in speed, acceleration, strength, agility, jump, arm power, kick power, injury or stamina. Leave toughness alone. Stamina and injury still affect availability.
- The same rules apply to both populations. No origin, draft round, season number, league rank, elite count, contract or desired roster shape enters any player formula. A late pick can outperform his evaluation. A first-rounder can stagnate, lose skills or lose his job. Age can take away athleticism even in a great season.
- Use one saved franchise seed and immutable player identity, season, event and draw purpose for reproducible independent draws. Avoid recycled PGID alone. A uses no new random draw. For B and C, use the same draws on reload and across paired comparisons. No reroll on reopening a screen. A stable key and a safe save/load path remain feasibility checks.

NFL evidence informs the structure, without supplying Madden coefficients. Age curves among remaining starters are biased by who still plays and by position mix, as [PFF's aging analysis](https://www.pff.com/news/nfl-investigating-positional-aging-curves-with-pff-war) illustrates. The different career patterns in [quarterback production](https://www.pff.com/news/age-of-decline-qb) and [running back production](https://www.footballguys.com/article/2022-shelf-life-nfl-running-backs) motivate testing longer learning windows at QB. Fantasy output combines skill and workload. No exact age cutoff follows from it.

### Measuring good play without paying for volume

For A use the simple workload and direction checks below. B and C use the full comparison to expected performance. The table specifies a first offline version. These are proposed evidence channels, conditional on field verification in both modes.

| Role | Quality signal, higher is better | One game of evidence, capped here | Primary trainable skill |
|---|---|---|---|
| QB | Completion rate, yards/attempt, negative INT rate | 25 attempts | THA |
| HB | Yards/carry, negative fumbles per touch | 12 carries | BTK for efficiency, CAR for security |
| WR, receiving TE | Yards/catch and negative drops per catch plus drop opportunity | 4 catches plus drops | CTH |
| OT, OG, C and blocking TE | Negative individual sacks allowed per estimated pass-block opportunity. Use run efficiency only as a secondary check | 25 team dropbacks in a verified start | PBK. RBK only with attributable run evidence |
| DE, DT, rush OLB | Sacks per opposing dropback and tackles for loss per opposing rush while involved | 30 estimated plays | TAK for run stops, AWR for rush production |
| Off-ball LB | Tackles for loss per opposing rush and passes defended per opposing attempt | 30 estimated plays | TAK or AWR by channel |
| CB, FS, SS | Passes defended per opposing attempt, plus run stops for box roles | 30 estimated plays | AWR for coverage, TAK for run stops |
| K | Make rate adjusted by distance bucket | 2 FG attempts | KAC |
| P | Net yards/punt adjusted for touchbacks and field position when known | 4 punts | KAC |

Use natural position and verified assignments to choose the role. If ambiguous use the natural group, e.g. off-ball OLB or receiving TE. Do not double count roles or pay return production again in the primary skill. Choose the strongest absolute supported standardized channel agreeing with the sign of the composite for the primary skill, breaking ties in table order. If primary is AWR, combine the two allocations there. Keep distinct natural positions in the audit.

For team-denominator proxies require actual participation and a verified full role, or use measured individual snaps. A team stat alone never grades a reserve. No defensive penalty just because an uncontested corner has zero events. Require attributable negative evidence for a defensive loss, otherwise suppress that negative update. No team-only OL gain or loss. No raw pancakes, touchdowns, team score or total yards as independent bonuses. NFL [Next Gen Stats' pressure model](https://www.nfl.com/news/next-gen-stats-introduction-to-pressure-probability) shows why identifying blocker assignments matters. Madden's sacks allowed cannot reproduce that detail.

**Reproducible scoring proposal.** For game i set weight w_i = min(1, verified opportunities / the table load). Use opportunity-weighted rates with that game cap. Omit undefined channels. Adjust each signed game rate for opponent unit and context by subtracting its expected rate at that context. Fit by position and role on the training archive alone, with a linear model using opponent unit rating, relevant teammates' pregame unit strength excluding the player where available, and distance or field bins where applicable. Use only common verified fields. Exclude the player's own unit aggregate if it leaks his rating. Freeze fit and scales before evaluation.

For A the comparison omits player rating. For B/C include current pre-window OVR with a nonnegative slope for each favorably signed rate. Divide each residual by its training residual SD, clip to [-2,2], and average available channels equally, then games with weights w_i. Call the result q for A and s for B/C. Drop zero-variance terms. If a channel has no repeatable predictive value on held-out seasons, remove it before comparing candidates. No refitting to that year's league or to audit counts.

Define confidence c = r × min(1, sum(w_i)/4), where r = 1 for direct opportunities, 0.5 for verified but indirect OL/defensive proxies and 0 for unsupported evidence. Verified individual blocking assignments could eventually justify r = 1. An empty window has c = 0 and no performance delta. Missing data and a genuine zero are different. Cap the sum of playoff evidence at one full game's weight across eligible windows per player. Process in order, consuming only unused evidence. That limits playoff advantage and keeps every scheduled event.

For a numerical B/C example, suppose a QB goes 18/25 for 200 yards and no interceptions. Use hypothetical context expectations of 64%, 7.0 yards/attempt and 2% interceptions, with residual scales of 8 percentage points, 1.0 yard and 2 percentage points. The three favorable residuals are (72-64)/8, (8-7)/1 and (2-0)/2. All equal +1, giving s = +1. Four such games give c = 1. One 10-attempt cameo at the same quality has c = 0.10. Four 50-attempt games at unchanged efficiency still give c = 1. With only one verified comparable game for an OL proxy, c = 0.125. Clipping also limits the impact of one absurd game. Human play can still exploit efficiency, so test replayed play calls and short quarters separately.

All workload constants, channel choices and position mappings above are **fixed hypotheses to validate**, not dozens of independent distribution controls. To minimize runtime work use the simple A guard for the first screen. It uses raw signed rates versus fixed group means with the same clipping and workload math. The worked A cases assume the direction checks pass. A strict table-only version cannot enforce those checks.

## 3. A — Guarded native awards

**Idea.** Keep native performance points and packages. Remove routine compounding near the top and require enough evidence before paying or docking a player.

Keep PT scoring, PLSP, the native calendar, PRCP phases, six OVR bands, PWRA writer and PYRA. For PPGA > 0 the native score is truncation toward zero of (PPSP + (scheduled count - PPGA) × PLSP) / PPGA. Preserve no-appearance substitution and the native counter lifecycle. PLSP also controls losses. It is unsafe to reinterpret it as a freely adjustable idle-player reward.

Use the revised 50/25/15/10 positive PLLO triplets from Experiment History, including the eight revised groups. Multiply the high threshold only for 90+ by 1.25, rounding up. For phase 2 add one PP to each positive threshold, leaving PLSP alone. This deliberately tests a small departure from the flat cutoff control. Phase uses the existing position-specific PRCP boundaries. Re-read current OVR each window.

| Current OVR | Low | Medium | High | Supported loss |
|---|---|---|---|---|
| Below 76 | +1 technique | +1 technique, +1 AWR | +2 technique, +1 AWR | -1 technique |
| 76-81 | 0 | +1 technique | +1 technique, +1 AWR | -1 technique |
| 82-89 | 0 | 0 | +1 technique, +1 AWR | -1 technique |
| 90+ | 0 | 0 | +1 technique | -1 technique |

For A use a fixed technique per native group because PWRA cannot choose by stat. QB THA, HB BTK, WR/TE CTH, OL PBK, DL/LB TAK, DB AWR, K/P KAC. For DB, replace the second AWR in a two-trait package with TAK. For K/P replace any multi-point package with at most one KAC. Skip unused FB. Only a native score below PLSP can lose. Neutral stays zero.

A small eligibility guard vetoes positive packages unless q > 0, and losses unless q < 0 with credible adverse evidence. Require c >= 0.5 in the regular season and preseason. For playoffs admit only the first eligible window with c >= 0.125 and absolute q >= 1, at most one signed technique point. Preserve event bookkeeping on veto. The guard, including playoff tracking, needs logic beyond current tables. The database alone delivers the package shape, not complete opportunity protection. A young reserve can earn preseason improvement and otherwise hold.

**Controls.** Raise the 90+ high multiplier (1.10-1.40 times) to cut immediate 95/99 crossings and eventually shorten elite careers. Move the last band paying a medium award between 70-75, 76-81 and 82-89 to control early acceleration, then future starter depth. Vary high gains below 90 by one technique point (1-2 total technique points per event) to change the upside of breakouts and later supply. Vary the minimum evidence in a separate sensitivity only (0.25-0.5 confidence). Higher values protect cameos and can strand rotational players. Leave adverse packages at one point first.

**Trade-off.** Most familiar and easiest to reproduce on known PP. Score and opportunity drive all randomness. It still has abrupt cliffs, shared team production and a large 90-99 bucket. A 79 QB can reach 82 and stall despite similar improvement. Preseason remains a poor substitute for learning behind a starter. Multiple exceptional windows can still stack. This is the control I would keep if runtime scope dominates.

## 4. B — Practice plus performance above expectation

**Idea.** Young players learn in practice. Game evidence can move a player up or down throughout his career. The game pays for the part of performance the current rating did not already predict.

Replace the PP-to-package decision, retaining schedule, progression option, annual aging and native refresh. No lifetime potential, training XP account or required multi-year development record. The model needs the current attributes, role, age, service, verified game evidence, a stable seed and consumed-window bookkeeping.

1. At Pre W3 set e = max(current service, current age - 24), L = max(0, 1 - e/D). Start D at 6 effective years for QB, OL, K and P, 3 for HB, 4 for others. This is time for practice growth. Game improvement stays open at every age.
2. Let h(R) = clamp((100 - current OVR)/10, 0.5, 1). It slows both directions near the top so a fair performance signal has no built-in downward bias. Practice awards AWR = SR(P × L × h × u). P = 2. Each season independently draw learning multiplier u = 0, 1 or 2 with probabilities 25%, 50%, 25%. A rostered backup gets the same chance to learn. No extra preseason stat award.
3. At W5, W11, W18 and eligible playoffs, compute signed skill points n = SR((G/3) × c × s × h). Start G = 3. These are total raw skill points per fully supported three-window season at +1 standardized unit before taper. For K/P multiply this amount before rounding by one third because their accuracy carries about 1.3-1.5 OVR per point. Game performance never pays for power.
4. Split |n| evenly between the primary skill and AWR. Give the odd point to the primary at W5/W18 and in playoffs, to AWR at W11. Apply the sign to both. A saturated point expires. Never move it into another attribute. Refresh before evaluating the next window.
5. SR(x) = sign(x) × floor(|x| + U), with a fresh reproducible uniform U in [0,1). Thus +0.2 means one point with 20% probability and otherwise zero. Negative values use the same rule. No discarded fractional bias, forced tier share or hidden season balance.

At the defaults the most a non-specialist can get from three regular-season windows is six raw skill points, even with unlimited stats. A full practice breakout adds at most four AWR points at entry. A young player who happens to stage a breakout sooner can win opportunities sooner. The fitted expectation rises with rating, so repeating the same stat line should buy less. If the fitted slope is zero for an unreliable stat, do not count on this protection. Test it or remove the channel.

| Main control | Start and screen | Immediate effect of raising it | Long-run risk or benefit |
|---|---|---|---|
| P, early practice | 2, try 1-3 AWR/year at full L | More young and reserve growth | More potential starters, also inherited AWR inflation and crowded 75-84 |
| G, evidence response | 3, try 2-4 raw points per standardized unit/year | Larger positive and negative moves | Wider career dispersion if performance persists, more churn if it is noise |
| Evidence for full confidence | 4, try 3-6 full games/window | Higher requirement shrinks small samples first | Fewer false discoveries, slower rotational development |
| Learning variability | 25%, try 10-30% **each** for u=0 and u=2 | More stalls and leaps, same expected practice before clipping | More gems and busts, possible selection-driven inflation |

Keep D, the taper and the skill split fixed in the first screen. Only if age-at-breakout is wrong, shift D one year for the affected position family and recheck both populations. A larger D extends practice into second contracts. Do not tune P and D simultaneously.

**Why first.** Zero evidence gives zero game penalty. A 70 and a 94 with identical efficiency carry different expectations. A high-end player can still gain through a truly unexpected season. A backup can preserve technique and improve awareness. Different physical profiles and demonstrated skills survive. A late breakout is possible after practice stops. Draws add variation but the expected uncapped change is transparent.

**What could sink it.** Madden's game stats are partly generated from the ratings themselves. If adjusted performance mostly measures luck or user play, G becomes a noise control. AWR practice also risks reproducing the opener spike. At average surprise, young players improve only through practice. If there is insufficient sustained upside in low-rated generated starters, this design may still thin the top. Test those propositions before coding.

## 5. C — Persistent uncertainty about individual skills

**Idea.** Treat a rating as an estimate. An untested player can be re-evaluated quickly. An established veteran needs repeated evidence. The same performance can move two equally rated players by different amounts because their histories differ.

Use B's preseason practice, learning schedule and physical pass. Give each player a learning multiplier with the same initial probabilities as B. Each Pre W3 after the first retain the previous multiplier with probability 0.5, otherwise redraw. Runs of rapid growth or stalled learning can end. No predetermined ceiling or career outcome.

For each supported primary skill keep uncertainty V in squared raw attribute points and signed fractional remainder f. On first observation initialize V = 1 + 8L and f = 0 using current experience for any player. At Pre W3 add process variance Q = 1 to each V, capped at 9. At each scheduled game checkpoint update the primary skill only. Use the same c and s as B. For this design use the chosen skill's channel composite, averaging channels mapped to it. Skip if c = 0.

    K = c V / (M + c V)
    evidence in raw points = b × s
    tentative move = f + K × b × s
    delta = nearest integer to tentative move, ties away from zero
    f = tentative move - delta
    V = (1 - K) × V

Start M = 9 squared points and b = 4 raw points per standardized unit. For K/P divide b by three. Apply the signed delta and refresh. Discard outward remainder at an attribute bound. The estimate is a simplified updating rule. It is not a claim that a box score measures a precise latent NFL skill. Current OVR still enters the expected-performance calculation. No additional h taper on game evidence.

Example at c = 1 and s = +1. A QB with V = 9 gets K = 0.50 and +2 THA. An otherwise identical QB with V = 1 gets K = 0.10 and banks +0.4, initially no visible gain. A season on the bench adds uncertainty at the next preseason without deleting skill. A later opportunity can change the evaluation quickly. Repeated strong evidence eventually reduces the amount any one game can change. Annual Q prevents permanent lock-in.

| Control | Start and screen | Immediate effect of raising it | Long-run effect |
|---|---|---|---|
| M, observation noise | 9, try 6-16 squared points | Smaller initial updates, uncertainty falls slower | Slower discovery and fewer brief spikes |
| Q, year-to-year change | 1, try 0.5-2 squared points/year | More responsiveness after rollover | More late bloomers and veteran reversals, more volatility |
| b, evidence scale | 4, try 3-5 skill points/unit | Larger revisions both ways | Greater separation or stronger noise amplification |
| Persistence of learning | 0.5, try 0-0.75 probability/year | Little change to a single cross-section | Longer hot and cold stretches, higher career variance |

Freeze B's practice settings here. V, f, learning state and event identity need reliable persistence across trades, position changes, FA, save-as, reload, career branching and ID reuse. Keep state by skill rather than transferring certainty from PBK to CTH. This is the highest-risk implementation. Archived histories can replay the arithmetic from an assumed starting state. They cannot tell us a player's true uncertainty. Missing prehistory affects early predictions even though the initialization rule is universal.

## 6. Six worked careers under all three systems

These are conditional examples, **not forecasts or sampled franchise results**. They isolate the award rules using illustrative PP and evidence inputs. The standardized signals have not been fitted. A specific PP total does not imply a specific s. For comparison each design sees the stated surprise at each checkpoint. In a paired raw-stat replay, s would be recalculated as trajectories diverge.

For compactness, use ordinary practice u = 1 and U = 0.5 for every illustrated stochastic rounding decision. This is one reproducible illustration of rounding, not the expected trajectory. C carries its actual fractions. No playoff games, manual camp or other residuals. All except the reserve have neutral A preseason. Each row starts before Pre W3. The endpoint includes the annual physical pass. The young players' OVR inputs are unchanged by that pass.

**Native calculation used.** For the three example positions, let S be the weighted sum below, W the sum of weights and H the upper normalization constant. OVR = clamp(floor((S - 35 × W) / ((H - 35) × W × float32(1/99)) + 0.5), 12, 99). This is the project's native replay calculation, separate from the roster converter.

- QB, W=13, H=89. S = 3 AWR + 4 THA + 3.5 THP + 1.5 SPD + 0.5 AGI + 0.5 BTK. All QBs share THP 90, SPD 68, AGI 70, BTK 55.
- LT, W=11, H=92. S = 2 AWR + 3 PBK + 2.5 RBK + 2 STR + 0.5 each of AGI, SPD and ACC. Fixed RBK 90, STR 92, AGI 65, SPD 66, ACC 70.
- WR, W=11, H=93. S = 1.5 AWR + 3 CTH + 1.5 each of AGI, SPD and ACC + JMP + 0.5 each of STR and BTK. STR 60, BTK 75, AGI 92, SPD 94, ACC 94, JMP 91, STA 85 and INJ 80. The last two do not enter S.

In the table each cell is **AWR / technique, then OVR**. Technique means THA for QB, PBK for LT and CTH for WR.

| Player, age / completed years | Start | A • Native | B • Practice and evidence | C • Uncertainty |
|---|---|---|---|---|
| Exceptional rookie QB, 22 / 0 | 57 / 75, **70** | 60 / 81, **75** | 62 / 78, **74** | 59 / 84, **76** |
| Starting QB season 1, 23 / 1 | 71 / 81, **79** | 71 / 84, **81** | 74 / 83, **82** | 73 / 85, **82** |
| Same starter, season 2 | prior endpoint | 71 / 86, **82** | 76 / 85, **84** | 74 / 87, **84** |
| Same starter, season 3 | prior endpoint | 71 / 86, **82** | 78 / 87, **86** | 75 / 89, **85** |
| Backup QB, 23 / 1 | 81 / 86, **86** | 82 / 87, **87** | 83 / 86, **87** | 83 / 86, **87** |
| Struggling veteran LT, 28 / 6 | 85 / 88, **88** | 85 / 85, **87** | 84 / 86, **87** | 85 / 86, **87** |
| Elite QB, 27 / 5 | 92 / 92, **94** | 92 / 92, **94** | 92 / 92, **94** | 92 / 93, **95** |
| Aging elite WR, 33 / 11 | 91 / 94, **95** | 91 / 94, **93** | 91 / 94, **93** | 91 / 94, **93** |

**1. Exceptional 70.** Each regular window has 34 PP, c = 1 and s = +2. A clears the QB high cutoff of 31 three times, each +1 AWR/+2 THA. B starts with +2 AWR and earns two points per window, one each to AWR and THA. Its stored path is 70 → 71 → 72 → 73 → 74. The unrounded QB calculation rises from 69.88 by (5×3 + 3×4)/7.09091 to 73.69. C starts V = 9 and adds +2 practice AWR. Gains of 4, 2.67 and 2 raw THA before fractional carry become +4/+3/+2. That fast correction is also C's false-breakout risk.

**2. Starting 79.** Each window has 26 PP. Use c = 1 and s = +1.0, +0.8, +0.6 in successive seasons as his advantage narrows. A's 16/24/31 thresholds produce medium awards. Five +1 THA events take him to 82, where medium stops paying. B's yearly practice adds +2/+1/+1 AWR. The illustrated regular draws add +1 THA, +1 AWR, +1 THA each season. C's regular THA events are (+2,+1,+1), (+1,+1,0) and (+1,0,+1). His precision improves more than his awareness. Holding all else fixed, this is why matching an OVR curve alone would miss gameplay differences.

**3. Backup 86.** Three full preseason performances yield 32 PP for A with favorable rates, then no supported regular evidence. A earns one high 82-89 package. B/C award SR(2 × 5/6) = 2 practice AWR. No regular loss. If he also sat out preseason, A stays at 86. In B/C practice is still available. A veteran who has exhausted practice could simply hold until physical decline.

**4. Poor 88.** Verified individual sacks allowed give -2 PP against a zero LT loss line, c = 0.5 and s = -2 each window. A removes one PBK each time. B's three -1 payments hit PBK, AWR, PBK. C starts the season after preseason with V = 2. Its first K is 0.10. The three fractional revisions sum to about -2.19 PBK and yield -1, -1, 0. A bad team rushing average alone would do nothing.

**5. Elite 94.** He plays extremely well in absolute terms, 36 PP, c = 1, but only +0.2 beyond expectation. A needs ceil(31 × 1.25) = 39 for a gain. B's practice expectation is 0.2 AWR and game expectation +0.12 points per window. All round to zero on this path. C accumulates about +0.53 THA, yielding one point at W18. His initial 94.28 becomes 94.84, displayed 95. This is a useful warning about counting one crossing as a major leap.

**6. Aging 95.** The WR remains technically excellent, with 16 PP and s = 0 at full support. No skill change. The next effective age index is max(12, 34 - 24) = 12. The SIM-018 WR 90+ row applies 98% to AGI 92→90, SPD 94→92, ACC 94→92, JMP 91→89, STA 85→83 and INJ 80→78. STR stays 60. The weighted numerator falls by 11. OVR goes from 94.97 to 93.26, displayed 95→93. His hands and awareness survive.

## 7. How to decide before spending a live career

### What to measure

Apply the full 91-check standard for final validation. These are the decision-critical checks, with no proposed target changes. Preserve HARD, TARGET, MONITOR and PENDING status. Missing evidence is Not tested.

| Audit area | Required comparison |
|---|---|
| RAT-02/03/04/05 | Week 1 club players including injured, excluding FA and prospects. Scale counts by 1,759 / actual club population. 90+ 96-136, 95+ 29-37, exactly 99 1-5. QB 90+ raw 4-7. Report peaks, period averages, ranges and final year. |
| RAT-01/07/08, TEAM-01 | Mean 76.41 is pending. Compare all bands below 40, 40-49, 50-59, 60-64, 65-69, 70-74, 75-79, 80-84, 85-89, 90-94, 95-98 and 99 against the measured 1,760 opener by position and role. Apply the checklist drift triggers below. Track attribute p10/median/p90, joint profiles and starter vs backup gaps. Stored team median 83-87 and population SD 1.73-3.11. |
| DRF-01/02/03, PRG-03 | Verify 257 pre-pick prospects, no natural FB, valid identities. Separate entry, actual round, unsigned and retained rookies. Pool at least three comparable generated classes, one Week 1 record per rostered PYRP 4-7 player per service year, equal class weight. Per 100 rostered, 80+/85+/90+/95+ must be 44.6-54.6 / 22-32 / 8.2-14.2 / 0.7-4.7 combined. Use each position's own reference. SIM-018 was 57.48 / 20.54 / 7.92 / 1.03. |
| PRG-01/02/03b, ROS-01/02 | Check calendar, duplicate awards, cached OVR, legal unique assignments and configured roster limits. Track annual skill vs physical changes, age at first tier crossing, years in tier, starting seasons, reserve-to-starter transitions and loss of role. Follow all entrants separately. Censor active careers. Separate unsigned, FA, cuts, missing and confirmed retirements. |
| CAP-01 through 05, MKT-01 through 04, OWN, STF | Keep $301.20M opening cap, 6% growth with native rounding and existing price rules. Reconcile payroll, dead money, bonuses, asks and signed schedules separately. Week 1 rolling three-year league usage 85-95%, aim 90%. At camp, signable 80+ FA per natural non-specialist position 0-2 clear, 3-4 review, 5+ hold and fail if still 5+ at Week 1. Check second contracts, cap cuts, owner ledgers and staffing. |
| SIM, DEF, PLY, INJ | Use all full-precision checklist tolerances. Match team/opponent totals and event definitions. Compare positional matchups, depth workloads, efficiency and leader counts together. Healthy W1 starters 14.0-15.3 games and 35-55% all 17. Separate missed opportunity from talent. |

RAT-07 review at 50-89 if absolute drift exceeds the larger of 2 percentage points or 15% of opener share. For nonzero bands below 5% also flag at least 50% growth and 10 equivalent players in two consecutive comparable periods. Keep under-50 counts visible. These are review signals. Apply the same official opener from Run-20261220-170913-27279, Reg2026, throughout.

SIM-018's late natural starter QB/HB/WR/LT means fell to 82.07/82.47/84.84/81.08 from 83.84/85.69/87.97/85.84. Late completion 61.22%, YPA 6.34, YPC 3.82 and points 19.04 missed 62.58-66.58%, 6.84-7.26, 4.23-4.49 and 21.27-23.51. Only 0.6 QBs reached 4,000 yards and none threw 30 TDs on average. The final rolling cap figure was 65.56% despite no over-cap team at archived checkpoints. Do not explain away any of these misses with a good 90+ count. Stronger starters may help demand and offense. Too many highly paid veterans can instead displace young players. Accounting, salaries, injury rates and simulation coefficients need separate attribution.

### Screen in this order

1. **Reproduce the parent.** Pin the four archives and candidate table hashes. Use replay.py for PP, signed integer arithmetic, no-appearance handling, PYRA and PORC. Use joint_talent.py to match Reg, Post and next Reg. Preserve actual stored opener OVR and phase for the control. Label any change from a stale display refresh separately. PROR is a before-image, not an event log. Reconcile exact synthetic and known non-playoff cases before evaluating alternatives.
2. **Validate the evidence signal before awarding points.** Rebuild rates from BOFF, BOLN, BDEF, BKIC, BKPR, BTES and schedule rows. The cached PP sums cannot recover attempts, targets or assignments. Audit missing rows, true zeros, signed fields, opponent strength as known at game time, and supported samples by mode, position and depth. Fit on SIM-014, check SIM-016 and SIM-013, reserve SIM-018 for transfer. These archives already informed design, so a future untouched run is necessary. Compare next-window and next-season rate prediction with and without residual performance beyond current rating and role. Avoid overlapping windows, future ratings as labels and conditioning only on next-year starters. Test whether an apparent breakout persists after a change of team or workload.
3. **Replay identical inputs.** Compare SIM-018, the two prior frequency controls and A/B/C on the same eligible players. Keep roster, draft, PYRA, schedule, salary, Quick Sim and manual training fixed. Recompute each candidate's rating and expectations between events. Report conditional mean, variance, zero rate and clipping of each attribute by group, experience, opening band and opportunity. Break down crossings into regular, postseason, physical rollover and roster selection. Report unexplained changes separately. Never add the parent's observed postseason or camp residual wholesale on top of a replacement rule.
4. **Test the critical mechanism of each design.** A — identical PP with different loads, thresholds at 75/76, 81/82, 89/90, no-stat PLSP and team-only OL points. Compare pure tables with guarded A. B — zero s, positive and negative matched s, bench vs injured, full vs double volume, practice-only vs evidence-only, and the same efficiency after a rating bump. C — equal current attributes and stats but different histories, an established starter vs a long-term reserve, one hot month vs several strong windows, year-to-year calibration of predicted uncertainty and sensitivity to missing prior games. Compare C against B on future held-out rates, not in-sample fit.
5. **Allow opportunity to change.** Use joint_feedback.py retention-only and refined profiles, original as sensitivity. Re-rank natural roles, resample matching full performance records with the new denominators, then re-evaluate retention, FA and replacement. Do not substitute native PP donors for the new signals. Use common random draws across arms, fresh seeds for confirmation, and report the spread across seeds and profiles separately. Start with the existing six-path comparison for comparability, then increase until rankings and tail uncertainty are clear. Recheck SIM-018 score donors and SIM-016 entry supply independently. Bracket missing preseason and postseason evidence with zero and plausible bounded effects. A 95+ verdict that reverses across reasonable environments is unresolved.
6. **Separate supply from development.** Compare matched current OVR, service, age, role and attributes across populations. Track players under 30 reaching 85, 90 and 95, their dwell time, retained starters and size of the incoming pool. Keep a reconciliation like section 1 for every position. If the only feasible elite path demands near-perfect trainable ratings, examine entry physical distributions and role access separately. If Post talent is healthy but first declines arrive implausibly early within matched cohorts, test a separate one-index shift in the affected physical rows, keeping the age increment and phase logic. Never learn an origin-specific correction.
7. **Decide whether to go live later.** Reject any arm whose apparent improvement depends on a single donor environment, cap proxy, playoff windfall, artificial cutoff pileup or loss of positional identity. Require credible paths through both transition and generated-only conditions. If every arm misses, identify the binding constraint before changing another setting. Register a comparison parent, settings and guardrails before an authorized test. Validate one matched played/sim checkpoint sequence, saves and reloading first. Then the checklist calls for 15 years for tuning and 30 plus manual checks for final validation.

Report Year 1, Years 2-5, 6-10, 11-15, 16-25 and 26-30 separately. Label the original population by identity for analysis only. A late calendar year alone does not prove an all-generated league. Use generated-only slices and an offline population built from generated cohorts for stress testing. Longer extrapolations from the current 15-year archives remain scenarios. Scan finances annually and sample Years 1/5/15/30, using the last fully closed owner year. Preserve RUN, RAT-06, roster, staffing and REL hard checks including played games, owner modes, supported saves and no-FB behavior.

### What the offline model can support

| Design | Most trustworthy | Main uncertainty and what would change the decision |
|---|---|---|
| A | High conditional accuracy for the existing PT/PLLO/PWRA/PYRA arithmetic and integer boundaries | Exact participation vetoes, played-stat parity and playoff exposure require adjacent evidence. Prefer A if B's rates fail validation and the guarded packages survive both donor environments. |
| B | Exact conditional expectation before clipping, exact realized changes given inputs and draws. Simpler to isolate practice from evidence | Moderate prospective confidence at best until rate channels, opportunity and performance persistence validate. Reject if adjusted game evidence mostly adds noise, or practice recreates the inherited peak. |
| C | Exact recursion given complete history and initial state | Lowest confidence on long careers. True skill uncertainty is unobserved. Choose over B only with repeatable improvements in held-out prediction and career diversity, plus reliable save persistence. |

The existing refined native model reduced aggregate period 90+ error across three archives from 8.25 to 5.92 players. On SIM-018 its late positional 90+ error worsened from 1.89 to 2.57 and its 95+ period error from 4.41 to 5.25. No accuracy number transfers automatically to B or C. The feedback model holds room sizes, rookie market supply and total player capacity largely external. Salary and term are selection predictors. It cannot prove cap compliance, bargaining, retirements, real draft selection, new team workloads or user gameplay. Future evidence needs full pre-pick and Camp pools, actual roles or snaps, adjacent development events including playoffs and rollover, injury histories, transactions, actual asks, signed contracts and played-game samples.

## 8. Ranking

These are engineering judgments before candidate tests.

| Criterion | A. Guarded native | B. Practice + evidence | C. Persistent uncertainty |
|---|---|---|---|
| Football realism | Moderate. Familiar production rewards | High if rate evidence holds | High potential, especially after a long bench spell |
| Long-term stability | Lower confidence. Cliffs and repeated awards | Best initial hypothesis. Bounded and responsive | Uncertain. State and selective survival interact |
| Ease of tuning | Moderate. Few rules, coarse integer steps | Best. Independent practice, response and confidence controls | Lower. Variance, scale and persistence interact |
| Offline accuracy | Best on existing inputs | Strong conditional math, needs new rate histories | Exact with complete state, weakest historical identification |
| Individuality | Preserves physical profiles, repetitive packages | Good. Different skills, circumstances and learning years | Best potential. History changes response |
| Native compatibility | Highest. Guard needs runtime support | Calendar, aging and refresh remain native | Same integration plus persistent state |
| Implementation complexity | Low for tables, moderate with guard | Moderate to high | Highest |
| Unforeseen effects | Medium. Known threshold and volume problems | Medium. Proxy quality and practice inflation | High. False confidence, state loss and correlated growth |
| Rank | **2** | **1** | **3** |

**Decision.** Start with B's evidence test and a guarded A control. Measure whether equally rated players with better rate performance keep that advantage after workload changes. If the answer is yes, B has a football reason to move ratings. If it is no for a particular role, protect that role from bad evidence. If it is no broadly, the main premise of performance-driven progression needs revision before another career run. Reserve C for a demonstrated history effect strong enough to justify its state.

## Local evidence and reproduction notes

Paths below are relative to F:\Madden 05\Madden Mods.

- AGENTS.md and Franchise/Franchise Audit Checklist.md v2.5.0, with Franchise/Franchise Audit Technical Guide.md for populations and measurement.
- Franchise/Franchise Experiment History.md and Franchise/Franchise Tuning Findings.md, especially SIM-013 through SIM-018 and the fixed cutoff, frequency and exceptional payout comparisons.
- Franchise/Player Progression/README.md, Technical Guide.md and Tools/README.md for ownership, current calendar and checkpoint caveats. Franchise/Player Progression/Native Research/Native.md and README.md for the native equations and archived test history.
- Franchise/Player Progression/Native Research/replay.py, joint_talent.py, joint_feedback.py, joint_candidate.py, joint_frequency.py and targeted_high_award.py for the existing modeling paths. The new count check used existing JointFeedback and JointTalent caches under Evidence Data, paired by archive labels confirm, train, holdout and sim018 respectively for SIM-013, SIM-014, SIM-016 and SIM-018.
- To reproduce the flow counts, keep TGID below 32 at each Reg, pair by archive UID in adjacent years and compare stored OVR across the boundary. Sum start years 2026-29 and 2036-39 separately. Count receiving-year position 0-9 as offense. For matched drops with Post OVR still at least 95, apply that archive's PYRA row to the observed Post traits and recompute native PORC. Count exact next-Reg OVR matches. This uses survivor observations and the existing archive matches, not a new game run.
