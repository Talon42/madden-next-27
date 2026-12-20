# Madden 05 PC progression | what the two careers establish

**Investigate QB entry quality and retention first.** Across 2046-55 baseline and wide averaged 108.7 and 111.7 club players at 90+, close to the approved 116/1,759 (96-136). QBs averaged only 1.1 and 1.3 against five (4-7). Week 1 of 2026 already had 244 and 241 elite players, including 14 and 13 QBs. Treat that opening excess separately. In 2055 the means were 75.65 and 75.58 against 76.41, with 1,685 and 1,683 club players. Counts reflect changing league size. See [approved reference](../Rosters/Distribution/Study.md) and [all bands](league.svg).

## Evidence boundary

[Finance audit](../../../Franchise/Budgets/Research/30-Year%20Audit/2026-12-18%20Wide%20vs%20Baseline%20Follow-up.md) identifies Run-20261217-223302-30707 (base, 159) and Run-20261218-104021-9377 (wide, 155). The same 2,381 Pre2026 records agree on every extracted field. This establishes shared opening data, not the source archive or RNG state. Different Week 1 outcomes preclude treating this as a controlled pair. Both used the historical $301.20M cap and $14M ceiling. Contracts, injuries and team decisions can alter exposure and survival. Stock progression is a working attribution only. No per-run executable, runtime or draft table fingerprint establishes exact Patch 6 behavior. [Draft research](../Draft%20Class/Stock.md) maps StreamedData.db SPAD.PDRP groups, SPAI attributes, SPAM-SPAA bounds and SPAP weights to entry generation. No evidence identifies these as veteran development tables.

[Checkpoint rates](events.svg) use actual adjacent files. SEAI.SEYR + 2026 agrees with filenames. Order below gives MOIN.MCSA and SEAI.SEWT. Inventory includes raw week, stage and SHA256. Camp 200 precedes preseason 0 within a new year.

* Camp 5/200 to Pre 7/0, skipped per [simulator route](../../../Franchise/Simulator/README.md). No net raw change across 58 intervals. No initial Camp or drill evidence.
* Pre to Reg 9/25, preseason simulation through Week 1 hub. Raw changes in 3,761 baseline and 3,852 wide out of 61,773 each. Wide 2026 Tory Taylor POID 1011 gained awareness 59 -> 62 and kick accuracy 77 -> 79. Stored 75 -> 79, estimator 75 -> 78, PTEN 2 -> 0.
* Reg to Post 9/150 week 22 includes regular play and playoff advancement. Raw changes in 24,815 and 25,005 of 61,773 each. Wide 2026 T.J. Edwards 224 gained PAWR 86 -> 88 and PTAK 89 -> 92, stored 86 -> 89 while morale fell four. Wide recorded 17 starts averaged +0.946 stored (16,087), zero starts +0.705 (17,753), missing +0.019 (17,759). Participation, performance and selection remain entangled.
* Post to RFA 15/175 spans the offseason transition. In wide 3,323/17,635 changed traits, 3,198 on multiple fields. Only losses on PSPD PSTR PAGI PACC PJMP PTHP PKPR PSTA PINJ. At age 28 just 15/1,545 changed versus 553/1,276 at 30 and 510/519 at 33. No universal age cutoff established. Wide 2026 Cairo Santos 262 lost kick power 94 -> 92, stamina 84 -> 83 and injury rating 45 -> 44, stored 82 -> 80. Roschon Johnson moved 80 -> 81 with all 19 traits unchanged. There were 357 such stored-only changes in wide here. Cache refresh and hidden inputs remain possible.
* For 19 detailed offseasons RFA  ->  ReSign 16  ->  BeforeFA 21  ->  AfterFA 22  ->  next Camp showed zero net matched raw or stored changes on each leg. Other 39 offseasons only bound losses to Post-Camp. Both terminal Posts lack successors. Net differences cannot identify intermediate reversals, exact weeks, Pro Bowl, Owner Mode, advance versus load, manual play or CPU versus user logic.

[Age curves](age.svg) and [cohorts](rookies.svg) show why entry and development need separate tests. Wide 2027 had 224 rostered rookies averaging 65.68 at Reg. The 80 rostered eight years later started at 71.20 and reached 78.95. Only 7.75 of the apparent 13.27 points is within those players. Returns count. Wide 2055 club rating points changed by +845 retained -17,995 leaving +16,655 entering = -495 with 11 fewer slots. A declining mean can coexist with retained gains. No tuning values follow.

## Reproduction and limits

From this folder with Evidence Data present run python -B on extract.py, analyze.py, traits.py, moves.py and charts.py in order. Use only the two original folders in FranchiseSim. Evidence Data/cache.gz and the detailed deltas.csv are disposable and not permanent inputs. Obtain the exact original two career folders, verify the 314-file inventory and regenerate them in pipeline order. Rosters/db_reader.py active_records decodes live rows. [Estimator](../Rosters/Overall%20Formula.md) is Rosters/derived.py overall, **not verified native**. 418 wide club mismatches at Reg2055. No native progression writer, probability table, award formula or temporary modifier path was verified. The Edit Player technical note's 0xACC53 is a menu case only. See Native.md for the later verified gameplay writers and algorithms; this paragraph describes the historical save-only analysis.

Evidence Data CSV guide

* inventory covers all 314 files. deltas holds 629,187 adjacent club/FA matches. Join PLAY.POID plus both names, PHGT and PCOL, require unique keys and age and experience increments 0-1. identity flags 6,225 PGID reassignments including 1627 from Ingram to Porter. No matched PPOS switches. Delta columns are later minus earlier in rating points, PTEN difference is categorical. starts uses current-year PSNG.sgms at Post for Reg-Post, otherwise initial snapshot, -1 missing. injured indicates initial INJY membership. origin rookie means first observed active at zero experience after opening, not proof of draft selection.
* moves tracks changes among clubs as a pool, 1009 unsigned, 1015 prospect, 1014 inactive and absent. Exclude duplicate 1010/1011 postseason copies. 8,086 transitions to inactive are retirement candidates, not verified retirements. Disappearance alone cannot establish retirement. 4,883 prospect observations at first appearance split into 4,240 club and 643 FA transitions. cohorts follows Reg rookies through year eight where observed, including opening rookies separately. Reg is after preseason, not pristine draft day.
* distribution gives five-point bins by lower edge, elite counts and nearest-index quantiles for Reg clubs and FA and Post club players with >=9 recorded starts (proxy, particularly limited for specialists). flows uses stored point totals for each pool. rates gives counts divided by n for change rates, stored quantiles, single-dimension strata and position by age/experience. traits summarizes each field across events. [Evidence matrix](evidence.csv) distinguishes hypotheses from outcomes.

## Smallest next tests

Current testing sequence: Calibrate draft classes before tuning progression. Keep the accepted salary curves frozen until roster, draft and progression evidence warrants retuning.

1. Clone a Week 1 preseason save. Take an ordinary reload/resave control, then capture the franchise hub before and after each Simulate Week and each separate Advance prompt through Week 1, playoffs, Pro Bowl, Owner Mode, retirements, RFA and Camp. Keep Progression screen captures before and after opening it on a sibling copy. Compare all teams. A change on reload or before Advance falsifies advance-only timing. At the first positive interval compare one played game with a sim sibling, tracking CPU teams too. Different stats limit attribution.
2. At the first isolated award boundary clone the same pre-advance save. On a disposable research branch vary only one position stat for matched QBs, holding starts fixed. Use untouched teammates and repeated unchanged clones for random variation. Capture stats, depth, Progression and PLAY immediately before and after. A repeatable difference beyond controls supports causality. Equal awards across a broad sweep reject a deterministic threshold in that range. Repeat separately with PAGE alone around 28-33 before the first physical loss, holding PYRP fixed. Capture rating writes and call stacks if available to identify the actual calculation.
3. Clone Camp before selecting drills. Skip versus complete one drill with one player. Save at result, Camp hub and Pre Week 1, then reload. Compare participant and unused teammates. No persistent difference rejects a permanent award for that result. Compare UI against raw values to isolate temporary effects.

First audit QB prospect  ->  drafted  ->  Camp  ->  Reg and retained QB performance by opportunity. Then test physical decline and retirement separately. Leave global progression, salary bands, tendency and OVR logic alone pending those tests.

## Native implementation follow-up

[Patch 6 code and data evidence](Native.md) establishes separate PRWE performance and PRYR ageing writers, the PORC-based OVR routine, draft generation and camp paths. See the [native lever matrix](native_levers.csv) and [offline instruction checks](verify_native.py). This later work supersedes the earlier uncertainty about the native arithmetic and baseline archive lineage. All original save statistics and estimator columns are unchanged.

## Joint draft entry and progression sensitivity

Entry distribution and the development curve must be calibrated together; a stable global elite count can still hide positional failures. The read-only `career_sensitivity.py` uses the actual regular-season opening player histories in both stock 30-season careers. It applies a hypothetical entry OVR shift only to generated rookies, multiplies positive *net annual OVR change* for matched identities by a selected factor, and preserves negative net changes, club/FA transitions and historical exit timing. Values remain bounded at 0-99. The stock 0/1.0 arm must reproduce stored OVR exactly. New or unmatched identities enter at actual OVR, except eligible generated rookies. No native scoring or gain package is modified. Fractional OVR is an analytical proxy, not a stored rating.

From Madden Mods, run:

    python -B "Database/Research/Progression/career_sensitivity.py" "../FranchiseSim/Run-20261217-223302-30707" "../FranchiseSim/Run-20261218-104021-9377"

The output averages 2046-2055 over both careers. Selected rows from the full 12-case sweep:

| Entry OVR shift | Positive annual change factor | Mean OVR | 90+ | QB 90+ | 85+ | 80+ | Below 65 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.75 | 73.6 | 19.4 | 0.0 | 126.0 | 386.1 | 228.9 |
| 0 | 1.00 | 75.4 | 110.2 | 1.2 | 300.6 | 593.4 | 216.8 |
| 0 | 1.25 | 77.2 | 237.2 | 4.0 | 457.8 | 697.0 | 214.1 |
| 2 | 0.75 | 75.6 | 42.2 | 0.0 | 208.8 | 527.0 | 140.8 |
| 2 | 1.00 | 77.4 | 182.0 | 2.6 | 417.1 | 706.0 | 135.6 |
| 4 | 0.75 | 77.6 | 90.8 | 0.5 | 320.8 | 674.7 | 79.5 |
| 4 | 1.00 | 79.4 | 257.6 | 4.5 | 534.2 | 850.4 | 78.0 |

These are sensitivity bounds, not causal forecasts or proposed knob values. Positive net annual OVR is not the performance award alone; underlying progression and annual decline can offset. Counterfactual stats, tier transitions, CPU selection, injury, retirement and position changes would also alter results. A universal nerf would make the existing elite-QB scarcity much worse. Calibrate physical/technical entry profiles against current converted rookies, then independently model PLLO award eligibility/frequency, PWRA package effects, and PYRA decline by position, experience, opportunity and starting tier. Test the joint candidate against the complete approved positional distribution, age peak/retention curves, rookie tiers/round outcomes, and cap shares; do not optimize only the global 90+ count. Preserve the frozen salary tables while doing this.

### Position-dependent model and observed native award frequency

For the two-parameter positional sensitivity, search positive entry shifts 0-8 OVR at 0.5 increments and positive net annual factors 0.50-1.50 at 0.05 increments, with a +/-2 OVR prior around the trait-based entry pilot and factors limited to 0.60-1.40. Compare all nine cumulative boundaries 60/65/70/75/80/85/90/95/99 against the approved per-position active distribution (pool the native 17 rating groups), weighting 85 and 90 by 1.25 and 1.5; the 99 boundary has half weight. Normalize by actual per-position population, since historic club roster counts differ from the opening target. Small squared penalties favor the trait prior and stock gain factor. The model is not a native implementation; it establishes whether two simple controls are sufficient.

| Group | Target mean | Stock mature mean | Stock mature 90+ | Fit mean | Fit 90+ |
|---|---:|---:|---:|---:|---:|
| QB | 73.1 | 71.7 | 1.2 | 73.7 | 4.3 |
| HB | 75.7 | 74.6 | 0.8 | 76.3 | 1.1 |
| FB | 77.0 | 73.0 | 0.3 | 76.0 | 1.7 |
| WR | 76.6 | 78.0 | 12.9 | 77.5 | 0.8 |
| TE | 76.2 | 72.9 | 2.8 | 77.1 | 5.4 |
| T | 77.2 | 66.8 | 0.4 | 73.3 | 2.5 |
| G | 77.1 | 71.4 | 0.4 | 76.9 | 11.0 |
| C | 77.0 | 68.6 | 0.0 | 74.8 | 5.4 |
| DE | 76.3 | 76.8 | 11.8 | 77.5 | 5.0 |
| DT | 75.6 | 79.3 | 13.3 | 76.8 | 1.9 |
| OLB | 74.8 | 78.0 | 16.8 | 76.0 | 1.5 |
| MLB | 76.6 | 79.5 | 12.1 | 77.2 | 0.9 |
| CB | 77.3 | 76.8 | 1.3 | 78.6 | 3.1 |
| FS | 75.7 | 76.8 | 2.2 | 77.6 | 1.3 |
| SS | 76.2 | 77.8 | 4.0 | 77.3 | 2.2 |
| K | 83.2 | 79.9 | 8.0 | 81.4 | 8.0 |
| P | 81.5 | 86.1 | 21.9 | 81.6 | 8.6 |

The fit mean 76.79 is close to the target, but it produces only 65 mature 90+ players. A simple per-position entry shift and positive gain multiplier cannot sustain both the whole distribution and the elite tail. Tier- and phase-specific tuning, with physical aging separate, is needed. In particular, tackle progression remains insufficient even when the broad positive net factor is at the maximum tested; WR/DT/LB means need restraint without eliminating their high-end performers. No mod values have been selected from this fit.

At the final regular-season checkpoint in the two historical stock careers, matched 102,111 Post PLAY/PROR before-images against the signed PWRA package rows. Every observed raw 11-trait delta fits at least one native level, including zero; identical packages/clipping can leave the exact level ambiguous. Unique level rates below are percentages of all matched club players, not just starters or qualified performers. Low rates partly reflect players lacking opportunity.

| Position | N | Top / mid / low positive | Unique neutral | Unique loss | Ambiguous |
|---|---:|---|---:|---:|---:|
| QB | 5,718 | 3.2 / 2.2 / 4.1 | 61.0 | 24.5 | 5.0 |
| T | 8,486 | 1.4 / 1.3 / 1.2 | 85.1 | 9.3 | 1.7 |
| G | 8,578 | 1.5 / 1.4 / 3.6 | 78.0 | 13.9 | 1.5 |
| C | 4,122 | 2.2 / 1.4 / 2.5 | 79.4 | 13.0 | 1.6 |
| OLB | 8,541 | 5.4 / 4.9 / 7.7 | 52.5 | 3.4 | 26.1 |
| MLB | 4,807 | 4.4 / 3.8 / 5.3 | 61.6 | 3.5 | 21.4 |
| P | 2,672 | 19.7 / 8.6 / 8.0 | 39.0 | 0.3 | 24.4 |

Early-career 60-69 OVR tackles (1,671 observations) uniquely receive positive levels only about 0.5%, whereas 94.7% are neutral. Early-career 60-69 QBs (946) uniquely receive positive levels 3.1%, and 18.1% have the loss package. Compare score/opportunity among players who actually play before translating these into thresholds; backups should not automatically develop as starters. The native PROR check exposes award frequency rather than merely inferring it from season-end OVR. No saved per-game PG statistics exist in the historical snapshots; actual score thresholds cannot be uniquely reconstructed from the final package. A partial window in the corrected-calendar test saves can provide a preliminary score sample, but full live per-period score tracing is needed before claiming exact causal frequency under a new threshold.

### Tier-sensitive joint candidate

A second 675-case sensitivity per native position group uses entry shifts 0-8, separate positive net annual OVR multipliers below/at-or-above 76 (0.5, 0.75, 1, 1.25, 1.5), and negative net changes at age 29+ (0.75, 1, 1.25). The old simulated rating chooses the gain band. Compare all nine CDF thresholds, with tolerances 3.5/5/6/6/6/5/2.5/2/1 percentage points respectively, plus mean deviation and small penalties for distance from entry priors, stock positive gains and stock age effect. Hold historical identities, playing opportunities and retention fixed. Relative target counts are scaled to observed position population. The fit has mean 76.53 and 110.6 90+ players, 4.0 elite QBs, and 1.4 players at 99, at 1,681 average occupied club slots. Stock has mean 75.4, 110.2 90+, 1.2 elite QBs and 8.4 at 99. The more detailed fit better controls the lower tail (below 65: 106.1 vs stock 216.8), although tackles remain below target (73.5 vs 77.2, despite the strongest modeled gain multipliers). This confirms direction, not literal native settings. No claim is made that this projection is the candidate game's expected distribution.

The corrected test career's Week 18 pre-game PPSP/PPGA partial-window scores provide a concrete mechanism check. The starting tackle median score is 12, versus 0 for reserves. Stock early-career tackle lowest positive thresholds are 18 at the 60-89 OVR tiers (15 below 60), irrespective of old Overall. Guard and center starter medians are 12 and 10. QB starter median 4, reserve median 0; punter starter median 31.5. These explain why low-rated tackles rarely qualify and why punter awards are often generous. These scores are from one incomplete window, not a sample of every award.

### First native test candidate (not a release)

Franchise/Player Progression/Tools/calibrate_candidate.py is the deterministic candidate builder. It accepts the original hash-pinned StreamedData.db and by default prints the candidate hash and changed cells without writing anything. The test changes only SPAD bounds, PLLO positive thresholds and PWRA positive awareness amounts (899, 594, and 80 cells respectively); every unrelated table and bit field is verified unchanged. Durable and speed/power aging tables, roster, finances, native OVR formula, draft accept range and schedule are unchanged. The first candidate is intentionally bounded; the projection's net negative age factor is not a native PYRA factor and cannot justify blindly changing integer physical percentages.

SPAD uses the modern active+FA rookie profile and position-dependent prior entry shifts. A paired 60,000-draw-per-group sensitivity of the actual candidate weighted by the fresh draft count estimates mean OVR 63.60 -> 66.50, p10/median/p90 53/64/73 -> 57/67/76, 75+ shares 7.66 -> 15.00%, 80+ 1.71 -> 4.06%, and 85 OVR 0.12 -> 0.27%. T mean 62.03 -> 68.29, G 64.63 -> 68.62, C 61.07 -> 67.18; QB 62.12 -> 63.05 with higher athletic traits and lower awareness, P 63.21 -> 64.66. This keeps 40-85 prospect acceptance and all SPAP weights. Sampled candidate acceptance remains >=97.5% for nonspecialists; K/P remain about 91%/90%. Independent native generation and selection must be verified live.

PLLO positive thresholds are lowered selectively for QB/OL/TE and upper CB; increased for WR/DT/LB and P where indicated. T lower-tier 18/21/24 becomes 11/14/18 in phase 0; top-rated thresholds are not made easier. No-play PLSP is unchanged and all positive thresholds remain strictly above PLSP. In the single partial window, T positive eligibility rises 0 -> 2 of 54 below 76 and 13 -> 21 of 74 at/above 76. G rises 3 -> 6 and 20 -> 27; upper CB 40 -> 49; upper punters fall 22 -> 9. This is a score-bin sensitivity and not a forecast of the actual award count. PWRA clamps outlier positive awareness gains to at most 8/6/4 per award level; other package attributes and losses remain untouched.

Test the candidate in a new 30-season franchise, including first scouting and Camp if available. Compare the entire OVR distribution by group, age/experience, newcomer-to-prime trajectories, native award eligibility and actual cap shares, using the corrected calendar. The installer stage remains on the prior validated calendar-only release until the candidate is accepted. The desktop test deployment was verified against SHA-256 afcd5c414887f55ac884cb79b3197cf713315c276491630c82453f5dc1bee772; the staged stream, live templates and runtime remained unchanged. The first fresh career has completed; see the audit below.

### First joint candidate: completed career evidence

The new lean run at F:/Madden 05/FranchiseSim/Run-20261219-203935-15711 contains 30 Reg, 30 Post and 29 generated Camp checkpoints; the initial manually saved Camp2026 is not present in this archive. All 30 Reg saves have the expected season and Week 1 state, OPLP=1, and all 30 Post saves have 272 completed regular-season games. The original journal pins the candidate stream SHA-256 afcd5c414887f55ac884cb79b3197cf713315c276491630c82453f5dc1bee772 and corrected templates. The journal itself is still marked waiting at the final Pro Bowl transition, but the actual final Post2055 save is present and agrees with the completed-game native phase. Use the save evidence, not the stale journal, for this audit. No release changes.

Compare 2046-2055, after the opening population largely turns over. Earlier careers used older opening rosters, calendar and salary settings, so these are comparative outcomes, not a matched RNG or one-variable causal test. Club PLAY rows only, excluding FA, retired and postseason duplicate pools.

| Metric | Two stock careers (mean) | Joint candidate | Target |
|---|---:|---:|---:|
| Club population | 1680.7 | 1686.6 | 1759 |
| Mean OVR | 75.4 | 77.3 | 76.4 |
| 90+ players | 110.2 | 151.6 | 111.2 scaled |
| 90+ QB | 1.2 | 0.5 | 5 |
| Below 65 | 216.8 | 104.0 | 147.7 scaled |
| Generated rookie Reg mean, 2027 onward | 65.5 | 68.2 | Not a fixed quota |
| Generated rookie Camp mean | 65.3 historical | 68.1 | Not a fixed quota |

Candidate full rating distribution vs target (percent; 2046-55 pooled club rows):
| OVR band | Target % | Candidate % |
|---|---:|---:|
| <60 | 1.82 | 1.64 |
| 60-64 | 6.94 | 4.50 |
| 65-69 | 15.41 | 12.00 |
| 70-74 | 18.59 | 21.77 |
| 75-79 | 18.76 | 20.19 |
| 80-84 | 19.44 | 17.13 |
| 85-89 | 12.45 | 13.78 |
| 90-94 | 4.72 | 7.82 |
| 95-98 | 1.71 | 0.92 |
| 99 | 0.17 | 0.25 |

Per-position average OVR and elite counts. Last column scales the position-specific target to observed positional headcount, rather than asserting the original headcount is correct.

Position | Stock mean | Candidate mean | Target mean | Candidate 90+ | Target 90+ scaled
---|---:|---:|---:|---:|---:
QB   | 71.7 | 71.4 | 73.1 | 0.5 | 5.1
HB   | 74.6 | 75.2 | 75.7 | 2.9 | 5.2
FB   | 73.0 | 75.5 | 77.0 | 0.8 | 2.6
WR   | 78.0 | 77.7 | 76.6 | 14.8 | 9.8
TE   | 72.9 | 76.5 | 76.2 | 6.7 | 3.5
T    | 66.8 | 74.4 | 77.2 | 2.5 | 11.6
G    | 71.4 | 73.5 | 77.1 | 1.3 | 8.9
C    | 68.6 | 73.6 | 77.0 | 0.8 | 4.3
DE   | 76.8 | 78.9 | 76.3 | 21.1 | 11.5
DT   | 79.3 | 80.4 | 75.6 | 19.9 | 6.9
OLB  | 78.0 | 78.5 | 74.8 | 20.3 | 8.6
MLB  | 79.5 | 80.7 | 76.6 | 14.1 | 6.0
CB   | 76.8 | 79.2 | 77.3 | 5.6 | 9.3
FS   | 76.8 | 77.8 | 75.7 | 8.3 | 3.4
SS   | 77.8 | 79.9 | 76.2 | 6.7 | 3.7
K    | 79.9 | 80.2 | 83.3 | 4.1 | 9.3
P    | 86.1 | 85.8 | 81.5 | 21.2 | 6.0

The new career begins with 119 elite players, rises to 304 in 2030/31, then falls to 134 in 2039 and settles at 141-166 in the final decade. The old careers peaked at 422/423 from bloated opening rosters. The new draft is materially stronger overall and on OL: generated Reg tackles 63.0 -> 68.9, guards 65.4 -> 69.2, centers 65.8 -> 71.0. In 29 Camp cohorts (6466 club rookies) the mean is 68.05, 75+ share 17.91%, 80+ 4.35%, 85+ 0.29%; the corresponding Reg mean is 68.16. Rookie admission is not the entire prospect population. Eight years after the generated Reg rookie baseline, 2396/4680 remain on clubs; the same retained players average 72.86 -> 81.02 (+8.16), compared with about +9.27 for the stock retained cohort. QB survivors gain only 3.43 (vs ~5.7 stock), T +2.40 (vs ~0.07), OLB +13.66, MLB +14.06, P +17.16. These are matched survivor trajectories, not average gains for all entrants. The direct Reg-to-Post net mean for QBs is -0.31, for T +0.21, OLB +1.37, MLB +1.29, P +1.25. Net awareness gains can exceed a single PWRA package cap over repeated checkpoints. Sample Post-to-Camp matches in four years show age <28 had no physical change, age 28-30 means -0.14 to -0.22 OVR, 31-33 -1.12 to -1.23, 34+ -2.00 to -2.26; the candidate does not change PYRA.

Positional occupancy is a separate problem: late averages P 47.8 (target 32), K 49.4 (32), FB 41.5 (16), WR 142.8 (190), TE 68 (98), DT 113.4 (165), CB 147.4 (175). Do not compensate for roster composition by forcing player ratings. Investigate generated positional supply and CPU roster allocation (DRPS count mechanism not yet verified).

Financial observations: correct cap grows from $301.2M to $1.632B (2055), with zero over-cap teams at any Reg opening; mean team payroll/cap 87.3% at opening, 74.9% in 2030, 51.6% in 2040, 55.2% at end. Mature average 55.4% vs ~30.7% in the older careers, whose salary settings differed. 2055 QB cap charges only 1.78% of league capacity, compared with 9.61% in 2026. 2055 end-opening FA pool has one 90+ unsigned; no persistent glut evident in the Reg checkpoint series. Do not infer the stock-to-candidate difference solely from progression or force higher OVR to fill cap.

### Simulation statistical baseline (before additional tuning)

Compare complete regular-season BOFF/BKIC and SCHD aggregates, not playoff stats or just matched roster survivors. NFL benchmarks are the local NFLverse season REG tables for 2022-25 with verified source receipts (Rosters/Working Data/CareerStats/source_receipt.json), equal-weight season ratios, 542 team-games in 2022 and 544 otherwise. Madden has 544 team-games each season. Receiving shares use post player positions where identifiable; NFL RB includes running backs, not separately labeled FB. Game's gross passing yards are compared to player passing yards (not net team passing yards).

Metric | Candidate all 30 | Candidate 2046-55 | NFL 2022-25
---|---:|---:|---:
Completion % | 52.25 | 50.73 | 64.58
Pass attempts/team-game | 32.76 | 32.72 | 32.95
Yards/pass attempt | 5.24 | 4.90 | 7.05
Interception % | 4.43 | 4.42 | 2.25
Sack % per dropback | 8.47 | 8.41 | 6.90
Rush attempts/team-game | 29.47 | 29.68 | 26.99
Rush yards/attempt | 3.29 | 3.07 | 4.36
Pass yards/team-game | 171.5 | 160.4 | 232.3
Rush yards/team-game | 96.8 | 91.0 | 117.7
FG make % | 74.31 | 73.87 | 85.15
Gross punt average | 43.42 | 43.40 | 47.29
Net punt average | 34.00 | 34.24 | 41.64
WR catch share % | 65.97 | 67.65 | 55.21
TE catch share % | 17.88 | 16.75 | 23.38
HB/RB catch share % | 11.88 | 11.17 | 20.69
FB catch share % | 4.16 | 4.33 | 0.55
4000+ yard passers per year | 0.07 | 0 | 7.75
1000+ yard rushers per year | 13.83 | 12.30 | 15.25
1000+ yard receivers per year | 9.00 | 7.80 | 23.50

Madden points/team-game fall from 19.83 in 2026 to 15.40 in the final decade. Passing volume is close to modern NFL but efficiency is not; the native PTQB terms include passing TD/yards, completion percent, passer rating and interceptions. This creates direct incentive bias in the development scoring. Low offense also changes OL/team-based and defensive scoring, so do not blindly raise positive award factors to compensate. Recommend retaining this draft candidate as the starting point, investigating the native quick-sim generator next, and repeating a short statistical calibration plus one long career after any engine changes before finalizing PLLO/PWRA. Preserve native physical aging for now. Do not stage the joint candidate yet. Progression and draft tuning are paused pending quick-sim pace, efficiency and coach philosophy research. See Database/Research/Rosters/Sim Trait Evidence.md for the verified pace and coach baseline.

Reproduction: use check_calendar.py's database and db_reader.active_records to read PLAY, SEAI, MOPT, SCHD, BOFF and BKIC from these exact saves. Use the active integer rows of Database/Research/Rosters/Distribution/ratings.csv for the target. Match POID, PFNA, PLNA, PCOL with unique keys and position/experience guards for longitudinal comparisons. Recalculate cohorts using PYRP=0 at Reg 2027 onward and same identity at years 4 and 8. Use native signed per-game BOFF gaya (12-bit), guya/gcya (11-bit), BKIC gpya/gpny (12-bit) and SEYR/SEWT=25, TGID 0-31 filters. For league rates sum raw numerator and denominator within each season before averaging across seasons. This reproduces the audit without keeping another large copy of the saves. Existing analyze_career_traits.py has the stat-field mapping; the stat comparison above includes all league game records, not only its matched player cohort.


Shared native inspection - inspect_coach_rules.py reuses native.py, the stock GAMEDATA archive, db_reader and the existing local Unicorn package to decode the played-game decision script, join playbook groups and verify isolated native VM examples. Run from this folder with python -B inspect_coach_rules.py. Full commands, expected outputs and findings are in Database/Research/Coaches/Coach Aggression.md. No generated game data is written.
