# Madden 05 PC progression | what the two careers establish

**Investigate QB entry quality and retention first.** Across 2046-55 baseline and wide averaged 108.7 and 111.7 club players at 90+, close to the approved 116/1,759 (96-136). QBs averaged only 1.1 and 1.3 against five (4-7). Week 1 of 2026 already had 244 and 241 elite players, including 14 and 13 QBs. Treat that opening excess separately. In 2055 the means were 75.65 and 75.58 against 76.41, with 1,685 and 1,683 club players. Counts reflect changing league size. See [approved reference](../../../Database/Research/Rosters/Distribution/Study.md) and [all bands](league.svg).

## Evidence boundary

[Finance audit](../../../Franchise/Budgets/Research/30-Year%20Audit/2026-12-18%20Wide%20vs%20Baseline%20Follow-up.md) identifies Run-20261217-223302-30707 (base, 159) and Run-20261218-104021-9377 (wide, 155). The same 2,381 Pre2026 records agree on every extracted field. This establishes shared opening data, not the source archive or RNG state. Different Week 1 outcomes preclude treating this as a controlled pair. Both used the historical $301.20M cap and $14M ceiling. Contracts, injuries and team decisions can alter exposure and survival. Stock progression is a working attribution only. No per-run executable, runtime or draft table fingerprint establishes exact Patch 6 behavior. [Draft research](../../../Database/Research/Draft%20Class/Stock.md) maps StreamedData.db SPAD.PDRP groups, SPAI attributes, SPAM-SPAA bounds and SPAP weights to entry generation. No evidence identifies these as veteran development tables.

[Checkpoint rates](events.svg) use actual adjacent files. SEAI.SEYR + 2026 agrees with filenames. Order below gives MOIN.MCSA and SEAI.SEWT. Inventory includes raw week, stage and SHA256. Camp 200 precedes preseason 0 within a new year.

* Camp 5/200 to Pre 7/0, skipped per [simulator route](../../../Franchise/Simulator/README.md). No net raw change across 58 intervals. No initial Camp or drill evidence.
* Pre to Reg 9/25, preseason simulation through Week 1 hub. Raw changes in 3,761 baseline and 3,852 wide out of 61,773 each. Wide 2026 Tory Taylor POID 1011 gained awareness 59 -> 62 and kick accuracy 77 -> 79. Stored 75 -> 79, estimator 75 -> 78, PTEN 2 -> 0.
* Reg to Post 9/150 week 22 includes regular play and playoff advancement. Raw changes in 24,815 and 25,005 of 61,773 each. Wide 2026 T.J. Edwards 224 gained PAWR 86 -> 88 and PTAK 89 -> 92, stored 86 -> 89 while morale fell four. Wide recorded 17 starts averaged +0.946 stored (16,087), zero starts +0.705 (17,753), missing +0.019 (17,759). Participation, performance and selection remain entangled.
* Post to RFA 15/175 spans the offseason transition. In wide 3,323/17,635 changed traits, 3,198 on multiple fields. Only losses on PSPD PSTR PAGI PACC PJMP PTHP PKPR PSTA PINJ. At age 28 just 15/1,545 changed versus 553/1,276 at 30 and 510/519 at 33. No universal age cutoff established. Wide 2026 Cairo Santos 262 lost kick power 94 -> 92, stamina 84 -> 83 and injury rating 45 -> 44, stored 82 -> 80. Roschon Johnson moved 80 -> 81 with all 19 traits unchanged. There were 357 such stored-only changes in wide here. Cache refresh and hidden inputs remain possible.
* For 19 detailed offseasons RFA  ->  ReSign 16  ->  BeforeFA 21  ->  AfterFA 22  ->  next Camp showed zero net matched raw or stored changes on each leg. Other 39 offseasons only bound losses to Post-Camp. Both terminal Posts lack successors. Net differences cannot identify intermediate reversals, exact weeks, Pro Bowl, Owner Mode, advance versus load, manual play or CPU versus user logic.

[Age curves](age.svg) and [cohorts](rookies.svg) show why entry and development need separate tests. Wide 2027 had 224 rostered rookies averaging 65.68 at Reg. The 80 rostered eight years later started at 71.20 and reached 78.95. Only 7.75 of the apparent 13.27 points is within those players. Returns count. Wide 2055 club rating points changed by +845 retained -17,995 leaving +16,655 entering = -495 with 11 fewer slots. A declining mean can coexist with retained gains. No tuning values follow.

## Reproduction and limits

From this folder with Evidence Data present run python -B on extract.py, analyze.py, traits.py, moves.py and charts.py in order. Use only the two original folders in FranchiseSim. Evidence Data/cache.gz and the detailed deltas.csv are disposable and not permanent inputs. Obtain the exact original two career folders, verify the 314-file inventory and regenerate them in pipeline order. Rosters/db_reader.py active_records decodes live rows. [Estimator](../../../Database/Research/Rosters/Overall%20Formula.md) is Rosters/derived.py overall, **not verified native**. 418 wide club mismatches at Reg2055. No native progression writer, probability table, award formula or temporary modifier path was verified. The Edit Player technical note's 0xACC53 is a menu case only. See Native.md for the later verified gameplay writers and algorithms; this paragraph describes the historical save-only analysis.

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

    python -B "Franchise/Player Progression/Native Research/career_sensitivity.py" "../FranchiseSim/Run-20261217-223302-30707" "../FranchiseSim/Run-20261218-104021-9377"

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


## Modern quick-sim engine: observed development response

The approved sim-stat engine is now staged separately from the experimental joint draft/progression tables. Compare the existing early-season 2026 joint candidate (Reg2026 to Post2026 under FranchiseSim/Run-20261219-203935-15711, old sim engine) against its later current 2_PlayerRB to 4_PlayerEndA/B season tests. Exclude the 12 old postseason clubs so the old final save does not include playoff development for the matched cohort. Require equal PGID/POID, names, team, position, age, experience, PCPH, stored POVR and all 20 ordinary rating fields (including INJ/STA/TGH) at opening, and retained PGID/POID/team/position in all endpoints. 914 players match. Average both modern endpoint results for each player before averaging the position. PLPL is the bounded native running score signal, not the raw accumulated point total. Two modern replicas and one older season are predictive evidence, not a randomized causal experiment; starting depth, opponents, injuries and opportunities can differ.

Position | N | Old net OVR | New net OVR | Old PLPL | New PLPL
---|---:|---:|---:|---:|---:
All | 914 | +0.83 | +0.49 | 28.40 | 25.33
QB | 31 | +0.23 | +2.16 | 15.00 | 29.18
HB | 61 | +0.79 | +0.98 | 22.38 | 24.72
FB | 11 | +3.64 | +2.45 | 50.91 | 29.36
WR | 108 | +0.76 | +0.80 | 31.10 | 33.92
TE | 51 | +0.96 | +1.23 | 29.41 | 36.20
T | 67 | +0.49 | +1.19 | 28.61 | 34.59
G | 74 | +1.00 | +1.74 | 29.07 | 36.15
C | 36 | +0.72 | +2.00 | 26.64 | 35.00
DE | 85 | +0.29 | -0.76 | 21.27 | 10.45
DT | 88 | +0.42 | -0.44 | 17.34 | 9.66
OLB | 63 | +1.46 | -0.27 | 38.70 | 21.94
MLB | 27 | +2.48 | +1.02 | 43.37 | 34.33
CB | 86 | +0.37 | -0.70 | 22.42 | 11.55
FS | 43 | +0.88 | -0.43 | 24.21 | 11.77
SS | 44 | +0.27 | -1.33 | 28.11 | 12.80
K | 20 | +2.60 | +3.75 | 57.75 | 67.75
P | 19 | +2.47 | +1.13 | 72.37 | 62.82

The changed production moves QB/OL development upward, reduces defensive and punter progression, and increases kicker development, matching several prior mature-league imbalances in direction. Native PT tables reward passing output/efficiency, own-team offensive production for OL, and opponent outcomes for defenders. The observed one-season response should not be compounded linearly over 30 years: performance, award tier, phase, draft class, availability, age, retirement and roster supply change. Do not proactively boost QB or OL packages or broadly suppress defensive outcomes until a new long career is analyzed. Also inspect K progression inflation and DB underdevelopment, rather than assuming all defensive reductions are desirable. Measure draft classes/rookie entry, score and award distributions by tier/phase, rookie age/retention curves, positional overalls and cap shares. The approved overall distribution target remains unchanged. The next test should use the same joint draft/progression candidate and new validated sim engine, not a new simultaneous adjustment. The test-only joint candidate remains intentionally unstaged.


### Bounded mature-career sensitivity (not a simulation)

Hold exactly the historical joint candidate's Reg 2046-55 player membership, draft entrants, age, experience and exits. For each active player, proxy rating = clip(round(historical POVR + d[position] * min(PYRP,6) * f),0,99), where d is new minus old net OVR response from the matched 914-player contemporary sample above. The 0 arm exactly reproduces historical OVR. Fractions 0.25/0.50 illustrate attenuation of the measured contemporary response; 1.00 is a stress case, not an expected path. Keep actual rookie entry values unchanged. Average seasonal statistics across 10 mature years. Role, age, tier and draft/FA selection feedback are omitted, so these are sensitivity illustrations, not confidence intervals or actual predicted ratings.

Metric | 0 (historical) | 0.25 | 0.50 | 1.00
---|---:|---:|---:|---:
League mean | 77.3 | 76.9 | 76.6 | 76.0
League 90+ | 151.6 | 110.9 | 88.8 | 90.3
League 95+ | 19.7 | 10.5 | 9.4 | 20.9
League below 65 | 103.6 | 101.2 | 102.6 | 124.6
QB 90+ | 0.5 | 2.7 | 4.8 | 15.5
QB mean | 71.4 | 73.3 | 75.3 | 79.2
T mean | 74.4 | 75.1 | 75.7 | 77.0
G mean | 73.5 | 74.2 | 74.8 | 76.1
C mean | 73.5 | 74.8 | 76.1 | 78.7
CB mean | 79.2 | 78.0 | 77.1 | 75.3
K mean | 80.2 | 81.5 | 82.4 | 85.1
P mean | 85.8 | 84.4 | 83.0 | 80.2

The direction suggests potential QB scarcity and excessive defender inflation corrections, but full contemporary effects could overshoot QB and DB balance. Mid-tier/global means improve at conservative fractions while the 95+ tail can weaken. Rookie composition is held fixed by construction; existing excess specialists/FBs and short WR/TE supply need separate investigation. Test the already-installed draft/progression candidate with modern sim before choosing any new values.

## December 20 modern-sim career audit

The 2026-55 modern-sim lean career confirms a mature offense/defense progression imbalance despite acceptable opening-season stats. Identical candidate draft and progression stream tables (only COLL and COCH differ from Dec 19) give 2046-55 averages of 249.4 elite players including 33.2 QBs, versus 151.6 and 0.5 in the preceding candidate; CB/FS/SS have zero 90+ and 101 players leaguewide reach 95+. Modern 73.61% completions, 8.79 YPA and 0.76% interceptions contrast with an opening 65.02%, 7.06 and 2.20%. Final PROR/PWRA fits indicate positive award eligibility/loss differences across positions. Hold generator, aging and salary changes; prioritize a bounded position/tier PLLO trace and isolated scouting/draft evidence. Cap conforms to 6% and no observed Week 1 clubs exceed cap. See Evidence Data/Modern Sim Audit/Audit.md and its Python scripts for provenance, detailed CSVs, plots, counterexamples and reproduction. No stage or release change.

## 2049 matched QB and secondary balance test

Use Reg2049 from Run-20261220-101236-11179 and same-run Reg2026 as the
reference. The four 1_Bal saves hold team membership, coaches, depth,
schedule, injury ratings and all other unit ratings fixed at entry.
Transfer like-ranked 2026 trait profiles within the same position and
starter/reserve bucket; regenerate native POVR. Only eligible club PLAY
QB and/or CB/FS/SS rows change. Each test ran the same 60 regular games
through Week 4, saving when Week 5 opened. Pool regular-season BOFF rates
and use SCHD for scores. One simulation per arm, not replicated outcomes.

| Arm | Completion % | Pass yards/att | INT % | Points/team-game |
|---|---:|---:|---:|---:|
| 2049 untouched | 73.44 | 8.59 | 0.73 | 30.03 |
| 2049 restored secondary only | 70.32 | 8.60 | 1.64 | 28.53 |
| 2049 restored QBs only | 69.39 | 8.10 | 1.03 | 28.31 |
| 2049 restored both | 63.40 | 7.61 | 1.93 | 25.13 |
| 2026 archived Weeks 1-4 | 65.87 | 7.07 | 2.14 | 21.33 |

Four clubs with a Week 5 bye received the native early progression
award in Week 4; only these clubs exhibited changes in the checked
non-durability traits. Removing their four Week 4 games preserves the
conclusions (56 matched games; both arm 63.61% / 7.62 / 1.93% / 25.34,
control 73.36% / 8.63 / 0.70% / 30.05). Use Weeks 1-3 if a strict
pre-award replay is needed. The Week 5 cached TRQB/TRDB across teams
read 84.25/84.41 in both versus 95.56/67.91 control, confirming refresh.
The both arm still had TROL 91.97 and TRDL 69.84 versus opening 84.00
and 85.09. Secondary recovery sharply increases interceptions;
QB normalization reduces yards per attempt. Correcting both overshoots
completion slightly versus 2026 while leaving scoring high. Do not use
this result to tune base completion alone or ascribe the residual to the
trenches without a separate matched test. Prioritize complementary QB/DB
progression thresholds and isolate front/OL balance next; preserve draft,
sim engine and salary tuning until supported.

### 2049 offensive and defensive line follow-up

1_BalLines adds only LT/LG/C/RG/RT and LE/RE/DT profile changes to
the 1_BalBoth Week 1 save, using the same 2026 within-position and
depth-bucket mapping. 1_BalLinesW5 completes the same 60 games.
Week 5 team TROL/TRDL 82.69/84.06 vs 91.97/69.84 for Both and
84.00/85.09 in Reg2026. TRQB/TRDB remained 84.25/84.41 in both arms.

| Weeks 1-4 | Points/team-game | Completion % | Pass yards/att | Rush yards/att | Sack % |
|---|---:|---:|---:|---:|---:|
| QB + DB restored | 25.13 | 63.40 | 7.61 | 4.80 | 6.43 |
| QB + DB + lines restored | 23.53 | 64.02 | 7.13 | 4.32 | 7.86 |
| 2026 archived Weeks 1-4 | 21.33 | 65.87 | 7.07 | 4.25 | 7.23 |

Joint line restoration moved yards/attempt near the 2026 reference.
One result per arm cannot separate OL from DL or establish the exact
scoring effect; a matched-game resample put the scoring difference
at roughly -3.21 to +0.08 points/team-game conditional on these
realizations. Use a matched full season to test persistence and
track in-season progression, not to estimate a static ratings effect.

### Full 2049 regular-season follow-up

1_BalBothEnd and 1_BalLinesEnd both load as Wild Card entry with the
same 272 completed regular games and no played playoffs. Continue the
original Week 5 saves without further edits. Compare against archived
Post2026 and Post2049 regular rows only.

| Arm | Points/team-game | Completion % | Pass yards/att | Rush yards/att | Sack % | INT % |
|---|---:|---:|---:|---:|---:|---:|
| 2049 archival untreated | 29.75 | 73.95 | 8.95 | 4.78 | 5.35 | 0.69 |
| QB + DB | 25.46 | 65.02 | 7.65 | 4.80 | 6.94 | 1.87 |
| QB + DB + lines | 23.17 | 64.90 | 7.35 | 4.30 | 6.92 | 1.85 |
| 2026 opening roster | 22.35 | 65.02 | 7.06 | 4.35 | 7.02 | 2.20 |

In the lines arm, passing efficiency rose 7.13 -> 7.34 -> 7.47
across weeks 1-4, 5-11, 12-18, but scoring stayed near 23.2 and
rush efficiency held near 4.30. Matched club players (PGID, same
position at entry, Week 5 and Wild Card) had these net entry-to-end
OVR changes: QB +3.45 (82), OL +1.82 (358), DL -0.62 (234),
CB -0.32 (134), FS+SS -0.67 (131). QB 90+ rose 7 -> 17 in both
branches; matched OL 90+ was 18 -> 39 in Lines vs 134 -> 149 in Both.
CB+S losses were smaller in Lines than Both (-0.50 vs -1.14 pooled).
This is net development, not exact award counts or proof of a
specific threshold. The normalized team unit estimates still shifted:
QB 84.25 at Week 5 -> 88.59 at Wild Card; OL 82.69 -> 84.78;
DL 84.06 -> 83.72; DB 84.41 -> 84.06. The pair indicates the modern
engine can give a believable mature-year season with balanced units,
but the development rules still push talent away from that balance.
First candidate: retune QB/OL top-award frequency and defensive loss
eligibility using actual checkpoint scores; do not globally shrink
gains or change draft entry, aging or engine rates on this evidence.

### Modern progression threshold trial

Replay the final regular-season award window (Weeks 12-18) for Both and
Lines. Only use players with an observed position-stat row in every
scheduled club game in this window; QB must have at least 15 attempts
in each. Use PROR pre-award OVR, current career phase, actual game and
team statistics, and end-of-season opponent unit ratings as a context
proxy. Compare inferred package against actual PROR-to-PLAY raw-trait
delta. All 410 retained observations had a compatible actual package;
373 fits were unique. Some distinct packages collide under clipping.
This is a high-opportunity sample from two matched test arms in one
season, not an all-player award rate or direct native counter trace.

| Observations | Current / trial top awards | Current / trial medium awards |
|---|---:|---:|
| QB, 33 | 30 / 10 | 2 / 17 |
| OL, 132 | 77 / 24 | 25 / 60 |

The trial raises middle and top PLLO cutoffs only for QB/OL in the
70+ bands; small-award and no-play cutoffs are unchanged. In the
82-89 band the QB middle/top go up 10/20 native points and OL 4/9.
DB loss was common (124 of 245 replayed). PLSP is an unsigned field
also used as the no-appearance score; do not encode a negative
threshold. Instead, as a temporary table-only first pass, move CB
loss awareness from -2 to -1 and FS/SS loss tackling from -3 to -2.
This moderates the penalty without changing who gets a loss or
giving a defender growth for ordinary play. That may not be enough
over a career; review with live results.

From this folder run python -B replay_modern_checkpoints.py.
The candidate builder is Franchise/Player Progression/Tools/calibrate_modern.py;
use the pinned BeforeModernProgressionTrial.db under Evidence Data
as the source and output to a new .db there if regeneration is needed.
Only PLLO (96 fields) and PWRA (18 fields) differ from source.
SPAD, aging, calendar, salaries, sim runtime and release stage are
unchanged. Candidate is test-only pending a matched season.

### Live 2049 modern progression trial

1_BalTrialEnd uses the unchanged 1_BalLines opening save with the
modern progression table trial installed. Compare 1_BalLinesEnd
(baseline). Both reached Wild Card view with the same 272 regular
games and no played postseason games. Both windows are one sample.

| Measure | Baseline | Trial |
|---|---:|---:|
| Points/team-game | 23.17 | 22.52 |
| Completion % | 64.90 | 64.29 |
| Pass yards/attempt | 7.35 | 7.33 |
| Rush yards/attempt | 4.30 | 4.30 |
| Interception % | 1.85 | 1.97 |
| Sack % | 6.92 | 6.64 |
| Matched QB OVR gain (82 players) | +3.45 | +2.17 |
| Matched QB 90+ (7 at entry) | 17 | 11 |
| Matched OL OVR gain (358 players) | +1.82 | +1.50 |
| Matched OL 90+ (18 at entry) | 39 | 39 |
| Matched CB OVR change | -0.32 | 0.00 |
| Matched FS/SS OVR change | -0.67 | -0.42 |

Replaying the same Weeks 12-18 method with each arm's pinned PLLO/PWRA
produced compatible before/after packages for all retained rows.
Among independently qualified entrants, top package reads were QB
11/13 baseline vs 3/12 trial, and OL 37/67 vs 5/66. The OL frequency
change therefore took effect, but did not prevent 90+ crossings:
T 17 vs 17, G 14 vs 13, C 8 vs 9. This does not establish which
individual award caused each crossing. It points to testing upper-tier
small/medium OL package sizes next, before raising the top threshold
again. Hold QB/DB trial and engine rates for the next comparison.
No installer/staging changes were made.

### Live 2049 OL package refinement

1_BalOLEnd vs 1_BalTrialEnd, same 1_BalLines Week 1 seed and 272
regular-season games; both end at Wild Card entry before playoffs.
Remove only +1 pass/run blocking from small OL awards for 76-81
OVR and small/medium awards for 82-89. Awareness, stamina, top
awards, all cutoffs, and QB/DB tuning are identical to the first
modern progression trial. Only 18 PWRA values change. Reproduce
using calibrate_modern.py --ol-packages against the pinned first
ModernProgressionTrial.db; optional output ModernProgressionOLTrial.db.

| Measure | First trial | OL-only refinement |
|---|---:|---:|
| OL 90+ (18 at entry; 358 matched) | 39 | 23 |
| Matched OL net OVR | +1.50 | +0.94 |
| End team OL unit mean | 84.41 | 83.81 |
| Completion % | 64.29 | 65.04 |
| Pass yards/attempt | 7.33 | 7.47 |
| Rush yards/attempt | 4.30 | 4.31 |
| Sack % | 6.64 | 6.79 |
| Points/team-game | 22.52 | 23.29 |

The Week 18 replay fit all 72 qualified trial OL before/after
packages (71 uniquely), including 37 of the 82-89 small/medium
packages and 3 of the 76-81 small packages. Different regular-season
outcomes were observed despite the shared seed. The OL elite count
improved without proof that the scoring movement was causal. QB
90+ 11 -> 13 and total CB/S 90+ 19 -> 22 despite unchanged QB/DB
settings illustrate realization variance. Retain the exact integrated
candidate for longer franchise validation. Confirm young OL growth,
defensive depth, mature ratings and statistical drift before release.
No installer/staging changes.

## 15-season modern progression validation (2026-2040)

Question: Do the QB and OL award reductions and softer DB losses hold
after the opening roster turns over, on the unchanged modern sim engine?

Evidence: FranchiseSim/Run-20261220-123605-6531, lean mode, pinned
StreamedData ad0ca753e3beb9954bde530c00571666d9c752ad4b1fd5ba2a59f1536322c67a.
The journal reached complete at Post2040. All 44 archived checkpoint
hashes match: 15 Reg, 15 Post, 14 Camp (the start was already at Reg2026).
Each Post contains 272 completed regular-season games. Compare the same
years in Run-20261220-101236-11179, pinned stream 85553b48...; all other
listed build hashes match. Distinct seeds and opening saves mean this is a
career comparison, not an identical matched simulation.

Mean per season, 2036-2040 (ratings are club players at Week 1; game
stats use the 272 regular-season games per year):

| Measure | Before | Trial |
|---|---:|---:|
| 90+ players, all | 252.8 | 181.2 |
| 90+ QB | 30.0 | 23.4 |
| 90+ OL (all five positions) | 139.2 | 77.6 |
| 90+ secondary (CB/FS/SS) | 0.0 | 1.0 |
| CB / FS / SS mean OVR | 67.25 / 63.41 / 60.40 | 72.05 / 67.18 / 63.29 |
| Points per team-game | 29.08 | 26.75 |
| Completion / INT rate | 73.12% / 0.78% | 70.84% / 0.98% |
| Pass yards/attempt / sack rate | 8.65 / 5.21% | 8.16 / 5.61% |
| Rush yards/attempt | 4.81 | 4.52 |
| Payroll as share of cap | 53.75% | 48.96% |

At Reg2040: 154 elite players, including 16 QB, 63 OL, 1 DB and 20
FB (35 FB total); 26 teams below 53 players, none over cap. Cap tracked
both runs exactly ($301.20M to $680.98M); underuse is not evidence of a
cap arithmetic bug. The trial's first year was 21.76 points/team-game,
64.36% completions and 2.15% INT vs 26.03, 69.15%, and 1.03% in 2040.
Pace held (62.67 to 62.16). The top-five rookie median across observed
Camp cohorts (mean of annual medians, five per class) was 80.3 OVR.
Post active injury records averaged 2.11 per club over 2036-2040 vs
2.09 before; these snapshots do not measure missed time or incidence.

Generated 2027-2033 Camp entrants who were still on clubs at their
eighth Camp: trial QB 70.15 to 84.41 OVR (27, eight 90+); OL 75.11 to
81.77 (141, 29 elite); CB 72.36 to 72.73 (70); FS 71.05 to 66.35 (40);
SS 68.94 to 61.78 (32); combined DL 72.04 to 65.92 (118). The old
career lost more on CB/FS/SS (-5.30/-7.74/-12.09) and grew QB/OL
faster (+20.62/+8.75). These are survivor trajectories, not an average
for all entrants. At same-team Reg-to-Post endpoints in 2036-2040,
trial FS/SS lost an average 3.94/4.80 tackle points, and CB lost 1.17
awareness. Opening cohorts had similar entry OVR; the post-entry
difference is not explained by rookie OVR alone.

Relevance: Retain current OL reductions as the working baseline, not
a release pass. Isolate CB/FS/SS performance scoring and negative
packages next (events/opportunity, then tackle/awareness loss when
qualified); include DL as a separate check. Compare league passing
and QB progression before further QB cuts or draft-wide changes.
Separate FB acceleration and roster supply from the defensive trial.
Do not retune the engine or salary/cap on this evidence. Re-run joint
career validation once the defensive loop is corrected; the same
direction persists past year 10, but year-30 stability is untested.

Reproduction: Use Evidence Data/Modern Sim Audit/audit.py extract and
index on the named run with its LABEL entry (do not overwrite the
old audit CSVs). The corresponding older data are in league_season,
position_distribution, and team_season CSVs from the same audit.
For cohorts read PLAY from Camp2027..Camp2040 with Rosters/db_reader.py;
match unique POID, names, college, height and position; require
TGID 0..31 at entry and horizon, PYRP 0 then 7 and PAGE +7. For
Reg-to-Post deltas use the same identity, age, experience and club.
These endpoints can include playoff development in ratings, not
in the regular-only game statistics. Saves/build/staging unchanged.

## Secondary progression: offline replay and candidate

Question: Can the recorded secondary decline be reproduced, and can
the awards be tuned without running another career for every change?

Findings: Replay the 30-year modern run and the 15-year OL trial using
their pinned streams and raw Reg/Post saves. Compare only non-playoff
teams. On players with all required defensive game rows, 3,017 of 3,017
Week 18 predicted levels fit the observed PROR-to-PLAY trait changes
(2,967 uniquely). For 1,844 same-club player-seasons with all 17 box
scores, replay from Reg Week 1 through all three regular checkpoints.
The intermediate Week 18 PROR, final award-sensitive fields and stored
OVR match all 1,844; mean absolute OVR error is zero. Players with
missing stat rows are not counted as exact full-season reproductions.

Candidate: Cap only the four worst opposing score/yardage/first-down
coefficients (terms 14,15,20,25) at a lower bound of -2 and reduce the
separate opposing pass-TD penalty (term 27) from -2 to -1. Change PTCB,
PTFS, PTSS regular periods 1-3 only. Still penalize bad team outcomes,
but reduce overlapping charges; leave all personal inputs, thresholds
and reward packages intact. For FS/SS, change the existing PWRA loss
package from -2 to -1 tackling (all tiers; the loss package is shared
across checkpoints). CB's awareness loss remains -1. The dry run
changes 90 fields in each of the three score tables plus 12 PWRA fields;
no other tables changed. No engine, draft, QB, OL or finance changes.

Fixed-stat replay on the latest trial's 2036-2040 window (an offline comparison, not an independent live run). Average regular-season net OVR for the exact
17-game samples:

| Position | N | Current | Smaller loss only | Candidate |
|---|---:|---:|---:|---:|
| CB | 127 | -0.73 | -0.73 | -0.02 |
| FS | 42 | -0.81 | -0.41 | +0.50 |
| SS | 39 | -1.72 | -0.87 | +0.15 |

In 2026-2030 the same candidate yields CB -0.04, FS +0.18, SS +0.11.
In the older 2041-2055 stress sample CB remains negative (-0.93 vs
-1.96), FS +0.13 vs -1.70, SS -0.16 vs -2.45. Week 18 losses in
the latest held-out window drop from 255/323 to 138/323; positive
packages rise from 11/323 to 44/323, not a blanket reward. The narrower
loss-only change helps safeties but does not change award frequency
or arrest CB decline. Keeping defenses competitive may reduce QB
growth, but that feedback is not in this fixed-production replay.

Validation: Run one fresh 15-season career using simulator option 5
once the candidate is installed for testing. Compare 2026, 2031-2035
and 2036-2040 to the 15-season OL trial: age/experience and 90+ counts by
position (especially SS and QB); scoring, completions, INTs, sacks, and
rushing; generated starter retention. Do not infer draft or cap changes
from this replay. Use a full 30-year acceptance run after joint tuning,
not after each candidate. No installed files, saves or staging changed.

Reproduce: from Franchise/Player Progression/Native Research, run
  python -B replay_secondary.py
or add --sample for a fast subset. Uses replay.py's prerequisites and
the specified pinned streams/saves; prints results without writes.
From repository root, build a fresh research copy using:
  python -B "Franchise/Player Progression/Tools/calibrate_modern.py" --secondary "Franchise/Player Progression/Native Research/Evidence Data/ModernProgressionOLTrial.db" --output "Franchise/Player Progression/Native Research/Evidence Data/ModernProgressionDBTrial.db"
Expected SHA256:
a85a02ee5a7692434c5a8fccf1fe3d6a039d2b12ee8bcca72027cec5062d860c

## Secondary candidate: 15-season live validation

Run-20261220-131448-14114 completed 2026-2040 with the secondary candidate
hash above; all 44 checkpoint hashes matched and every postseason
checkpoint contained 272 completed regular-season games. Compare with
Run-20261220-123605-6531; different fresh seeds. The comparison is a
live replication of the direction, not a same-seed effect estimate.

| Club Week-1 ratings / season stats | 2036-2040 prior | 2036-2040 candidate |
|---|---:|---:|
| CB / FS / SS mean OVR | 72.05 / 67.18 / 63.29 | 73.79 / 71.86 / 69.94 |
| CB+FS+SS rated 90+ | 1.0 | 2.0 |
| QB rated 90+ | 23.4 | 25.6 |
| OL rated 90+ | 77.6 | 74.0 |
| All club players rated 90+ | 181.2 | 177.4 |
| Points per team/game | 26.75 | 25.96 |
| Completion % / pass yards per attempt | 70.84 / 8.16 | 69.46 / 7.91 |
| INT % / sack % | 0.98 / 5.61 | 1.16 / 5.88 |

In 2040 there were 4 elite DBs (none at CB), 22 elite QBs and 58
elite OL. The global elite count fell from 201 in 2036 to 156 in
2040; the league had not stabilized. Starting QB average Reg-to-Post
OVR rises remained positive in 2040 (+4.07 in years 0-3, n=15;
+1.39 in years 4+, n=116, stable matched players; may include playoff
changes). Mean DB ratings and the passing environment moved in the
intended direction, not enough for release. Payroll was 46.24% of the
680.98M cap in 2040, with 26 clubs below 53 players and no club over
cap; roster headcount alone does not establish noncompliance.

Keep the DB correction as the test baseline. Diagnose the mature QB
gain packages by tier and by repeated checkpoints offline; check the CB
elite tail and weak DL separately from generic sim engine settings.
Keep finance and draft inputs fixed in the next comparison unless
testing them explicitly. No reason to extend this candidate to 30
seasons before tuning.

## QB award stacking and CB supply: offline diagnosis

Source: Run-20261220-131448-14114 and its exact StreamedData.db pinned
above. Filter to same-player, team, position, age and career phase,
non-playoff clubs, valid regular games, and complete box-score coverage.
Using replay.py, reconstruct each game with BOFF for QB or BDEF/BKPR
for CB and the applicable BTES and TEAM context. Average points by the
three regular windows, select PLLO level using the current OVR tier,
apply PWRA and recalculate OVR between windows. Require agreement with
PROR before the final window and with final PLAY attributes and OVR.
All 138 QB and 309 CB complete seasons passed these checks across
2026 and 2031-2040. This is fixed-stat sensitivity, not a career estimate.

2036-2040 QBs entering 82-89: all 15 sampled player-seasons earned a
positive award in all three windows (6 small, 28 medium, 11 top across
45 awards). Mean +7.13 AWR, +0.93 THA and +3.53 OVR; 6 crossed 90.
Reducing small-package AWR alone by up to 2 points at 76-89 still
produced all 6 crossings. Reducing both small and medium AWR by up
to 2 at 76-89, flooring at zero and preserving all top rewards,
gave +1.80 OVR and 4 crossings; the same change at 2031-2035 gave
+2.00 vs +3.88 OVR and 1 vs 3 crossings (n=8). A 1-point trim
with a floor of 1 gave +2.73 but still 6 crossings in 2036-2040.
The 42 complete 90+ QB seasons still averaged +1.26 OVR, so the
76-89 change is not a complete answer for the 99 OVR tail. Keep
QB scoring thresholds, draft and top award intact in the next
isolated test; separately consider the maintenance rewards at 90+.

Of 27 complete 82-89 CB seasons in 2036-2040, only two earned two or
more positive checkpoints. Baseline +0.44 OVR; lowering positive
thresholds 2 points in the 82+ tiers yielded +0.67, with the same
single 90 crossing. Adding 2 AWR only to top awards at 76+ gave
+0.59, also no extra crossing.

| CB cohort (best 10 by OVR) | OVR | AWR | SPD | AGI | CTH | TAK |
|---|---:|---:|---:|---:|---:|---:|
| Opening 2026 roster | 93.9 | 90.4 | 93.2 | 92.9 | 74.1 | 66.2 |
| Generated rookies, pooled 2036-2040 | 78.7 | 73.4 | 89.2 | 85.6 | 64.1 | 56.6 |
| All club CBs, 2040 | 84.6 | 87.8 | 94.9 | 86.6 | 61.2 | 55.5 |

These are best-at-each-stage groups, not matched players. The mature
top group already has more speed than the opening group. Normal 70+
CB packages change AWR only. Prefer investigating upper-tail rookie
attribute combinations (AGI, CTH, TAK and their tradeoffs), not a broad
speed boost or another leaguewide CB progression increase. Maintain
separate controls for scoring and progression because stronger
coverage can change subsequent QB performance. No saves or tables
changed in this diagnosis.

### Isolated test builds

From Madden Mods, run the existing candidate builder with one of
--qb-rewards or --cb-draft and the input
Franchise/Player Progression/Native Research/Evidence Data/ModernProgressionDBTrial.db.
Without --output it previews the validated changes; with --output,
give a new .db filename in that same folder. The arms are separate,
not layered. Both retain the validated secondary candidate as rollback.

- ModernProgressionQBRewardsTrial.db:
  243df86e47a599b3ff0a8f202a04ca78b54588a14fab881caef7945b4316be99
  Only four native PWRA awareness values changed. At OVR 76-81, small
  +1 -> 0 and medium +3 -> +1; at 82-89 both +2 -> 0. The maximum
  awards, accuracy gains, thresholds, 90+ packages, and draft ratings
  stay unchanged. PWRA rewards are shared across progression phases;
  the offline measurement covered the regular season only. Installed
  as the sole change to the closed desktop test build, not staged.
- ModernProgressionCBDraftTrial.db:
  f68474199c5eb31c2a0cc3d864cd9e7ba799e2eb9d81a248e930b629fddc8166
  Only four CB SPAD bounds changed: agility 81-90/91-99 to
  81-91/92-99, top catching 61-70 to 61-76, top tackling 60-69 to
  60-75. Preserve density weights, other groups and speed. Mapping the
  same within-band percentiles of 105 rostered rookie CBs from
  2036-2040 increased mean OVR 68.30 -> 68.81 and top-ten mean
  78.7 -> 79.7, with 3 -> 5 at 80+. One proxy exceeded the native
  85 acceptance ceiling. The game can reroll and use these recipes
  for other created players, so this is a sensitivity check, not a
  verified draft result. Keep this arm off the installed game.

### QB-only live trial: 15-season results

Run-20261220-134827-20704 completed 2026-2040 on the isolated QB
reward DB above. All 44 checkpoints matched recorded hashes; each
Post save contained 272 completed regular-season games. Compare
Run-20261220-131448-14114 (secondary baseline, different fresh seed).
Club counts are opening regular-season rosters.

| Measure | Prior 2036-2040 | QB trial 2036-2040 | Prior 2040 | QB trial 2040 |
|---|---:|---:|---:|---:|
| 90+ QBs | 25.6 | 16.4 | 22 | 12 |
| 90+ offensive linemen | 74.0 | 60.0 | 58 | 51 |
| 90+ all club players | 177.4 | 156.6 | 156 | 141 |
| Points/team/game | 25.96 | 24.80 | 24.96 | 23.37 |
| Completion % | 69.46 | 68.23 | 67.85 | 66.78 |
| Pass yards/attempt | 7.91 | 7.74 | 7.73 | 7.54 |
| INT % | 1.16 | 1.26 | 1.18 | 1.33 |
| Rush yards/carry | 4.60 | 4.39 | 4.55 | 4.34 |
| Sack % | 5.88 | 6.27 | 5.98 | 6.49 |

The QB tail moved in the intended direction, without eliminating 99s
(7 -> 3 at 2040). It was still above the 4-7 QB target and continued
falling through year 15. Seed and cohort differences prevent assigning
the full league change to the 4-field edit; OL was not directly changed.
Zero 90+ CBs in 2040, with 24 clubs below 53 players and 46.03% of
cap used as payroll. The 680.98M cap matched the previous test and no
teams were over cap; headcount alone does not establish roster
noncompliance.

Replaying the exact saved stats from 2036-2040 matched all 71 usable
QB final-window awards and all 57 complete regular seasons (non-playoff
teams and exact input coverage). Among 29 beginning at 82-89 OVR,
the trial averaged +2.07 OVR and 7 reached 90. Restoring the previous
four awareness values on those same inputs gives +3.76 and 12 reaching
90. That isolates the award effect, not the multi-season feedback.
Preserve this change as the next test baseline. Test the CB draft
arm separately on top of it before further tightening QBs or changing
base sim efficiency. No new edits or staging in this audit.

### Cornerback draft test on QB baseline

The desktop test build uses ModernProgressionQBCBDraftTrial.db
(SHA256 3b9517fc131bad77fb56bdcc3536c248d5c17d5caa2751db737ac3097016f867).
Reproduce with calibrate_modern.py --cb-draft using
ModernProgressionQBRewardsTrial.db as the pinned source. Only the
four CB SPAD bounds above differ from the installed QB-only baseline.
PWRA, QB scoring, all speed bins, and installer staging are unchanged.
Use fresh option 5. Compare several rookie CB cohorts and the years
11-15 CB OVR tail, pass efficiency and interceptions against the
QB-only run. Madden can reuse generator slots outside the draft;
check observed new entrants rather than treating the recipe proxy
as a league prediction.

### Cornerback draft test results

Compare Run-20261220-142010-26918 to the QB-only
Run-20261220-134827-20704. The tracked build inputs match except for
StreamedData.db. The seeds differ. All 44 save hashes matched and each
of the 15 Post saves had 272 completed regular-season games.

| Measure | QB only | QB + CB draft |
| --- | ---: | ---: |
| Rostered rookie CBs at 80+, 2036-2040 pooled | 1 of 107 | 3 of 107 |
| Rostered rookie CB mean OVR, 2036-2040 pooled | 68.00 | 68.29 |
| 90+ CBs per year, 2036-2040 | 0.6 | 1.8 |
| 85+ CBs per year, 2036-2040 | 7.8 | 8.8 |
| 80+ CBs per year, 2036-2040 | 30.6 | 30.4 |
| 2040 top CB OVRs | 89, 88, 86, 86 | 92, 90, 89, 89 |
| 2040 QBs at 90+ | 12 | 11 |
| Points per team/game, 2036-2040 | 24.80 | 24.83 |
| Completions %, 2036-2040 | 68.23 | 67.55 |
| Yards/pass attempt, 2036-2040 | 7.74 | 7.65 |
| INT %, 2036-2040 | 1.26 | 1.28 |
| 2040 payroll share of cap | 46.03% | 46.07% |

The CB upper tail improved without lifting the full position. Rookie
means rose in catching and tackling; neither draft speed nor QB rewards
was edited. These are rostered opening-week rookies after roster cuts,
not paired pre-draft rolls. The runs do not show that the CB change
fixed elevated passing/scoring or low cap use. In 2040 the trial still
had 18 elite FBs among 39, zero elite DTs among 108, and 20 clubs below
53 players. Raw headcount is not proof of noncompliance.

Keep the CB changes in the test baseline. Investigate draft/roster
composition and DT development offline before another career or any
global QB, speed, or finance edit. This comparison is not release
approval.

### Where the mature roster spots went

In the CB draft trial, 2026 to 2040 Week 1 club headcount fell from
1,760 to 1,658. Growing groups added 140 slots and shrinking groups
lost 242. The biggest gains were OL +65, FB +23, K +20, LB +16, and
P +15. The biggest losses were DT -57, WR -41, CB -39, TE -31,
S -30, DE -26, and HB -18. Do not count inactive TGID 1014 rows as
signable players; there were 1,837 inactive rows in 2040. Clubs plus
actual FA (TGID 1009) fell from 2,381 to 2,048.

| Natural position | 2026 club + FA | 2040 club + FA | Clubs at common 2040 floor | 2040 best actual FA | Median best/last floor-slot OVR, 2026 to 2040 |
| --- | ---: | ---: | ---: | ---: | --- |
| CB | 176 + 67 | 137 + 38 | 25 at 4 | 69 | CB1 88 to 82; CB4 73 to 69 |
| DT | 165 + 78 | 108 + 28 | 22 at 3 | 65 | DT1 86.5 to 77; DT3 76 to 67 |

No 70+ CB or DT was unsigned in any 2036-2040 Week 1 checkpoint.
A club can still have a low-rated reserve (2040 natural CB4 low 57,
DT3 low 51). The depth chart used two safeties at CB4 and defensive
ends at DT4 for 22 clubs. Four CBs and three DTs are the editor's
conservative roster floors and observed counts, not proof that the
CPU has a hard maximum or that every transaction uses the same floor.

Across Camps 2036-2040 there were 107 club rookie CBs and 79 club
rookie DTs; none at those positions in the active FA pool had zero
experience. The lean Camp and Week 1 saves show identical rookie
counts and have no full pre-pick pool. That separates a shortage of
playable veterans from the claim the CPU passed on available stars,
but cannot distinguish low generation volume from earlier draft,
signing, and retention decisions. Capture one mature pre-draft,
post-draft, and post-signing sequence before changing class size or
CPU positional weights. No build, save, or installer changes.

### Generated rookie talent versus later development

Run-20261220-142010-26918. Only club PLAY rows beginning with zero
years pro in 2027-2040 are entry observations. The opening roster is
a mature-league distribution reference, not a generated rookie sample.
Within-run matches use PGID, POID, names, height and college, requiring
exact age/experience advance and same position group. The year-five
mean uses only matched club survivors; it is not the whole cohort mean.
Peak is any club Week 1 observation in experience years 4-7 from complete
2027-2033 entry cohorts, including entrants that never made it that far.

| Group | Entry 80+ / all | Year-5 mean OVR change (n) | Years 4-7: 85+ / 90+ / entrants |
| --- | ---: | ---: | ---: |
| QB | 2 / 162 | +8.69 (45) | 9 / 5 / 83 |
| HB | 9 / 214 | +6.22 (63) | 19 / 8 / 108 |
| FB | 10 / 87 | +13.54 (39) | 23 / 18 / 53 |
| WR | 9 / 297 | +6.43 (63) | 19 / 14 / 147 |
| TE | 3 / 68 | +7.75 (32) | 6 / 4 / 29 |
| OL | 56 / 662 | +4.10 (185) | 45 / 20 / 337 |
| DE | 13 / 283 | -3.36 (66) | 0 / 0 / 139 |
| DT | 12 / 212 | -1.51 (57) | 0 / 0 / 102 |
| LB | 14 / 450 | +0.76 (142) | 16 / 2 / 225 |
| CB | 11 / 297 | +2.52 (84) | 8 / 1 / 149 |
| S | 2 / 255 | +0.96 (97) | 5 / 2 / 123 |
| K | 14 / 69 | +6.96 (27) | 13 / 9 / 33 |
| P | 12 / 90 | +3.93 (29) | 1 / 0 / 45 |

Even when comparing 80+ entrants, the year-five club survivors changed
by -6.14 DE (7) and -6.17 DT (6), versus +2.12 CB (8) and +6.26 OL
(34). Among generated players at experience 1-7 in 2036-2040, same-club
same-position Reg-to-Post means were -0.26 DE (400) and -0.52 DT (307).
Losses are already present before rollover, not just age-related.
None of 26 DEs or 20 DTs entering at 75+ reached 85 in years 4-7,
versus 8 of 22 CBs and 1 of 11 safeties. This prioritizes a development
fix on the DL, both levers at CB, and the entry upper tail at safety.
It does not identify the causal award terms or establish the size of
the full draft pool before cuts. Tune groups in one candidate while
keeping salaries, roster floors, and aging fixed for the comparison.

### Progression-only balance candidate and Year 15 forecast

ModernProgressionBalanceTrial.db, SHA256
2ca7374bccd72f015aeba2a0fea9216a77fc31026124ba3e335d6ab8e9642298.
It changes PLLO (432 cells), PWRA (178), PTDE (162) and PTDT (135).
The four prior CB draft edits are retained; SPAD, PYRA, salary, roster
rules, season calendar and unrelated table bytes are unchanged. The
updated DL scoring eases the team-performance penalty and puts more
weight on individual tackles for loss and sacks; a bad stretch can
still cost ratings. The reward/threshold changes favor underdeveloped
defense and punting, and reduce easy or repeated gains at QB, FB, WR,
OL and K. HB and TE progression are unchanged.

The 2026 reference is exactly the 1,760 launch-roster club players
from installed DB_TEMPLATES.dat member 5 (team IDs 1-32), before any
franchise progression, not the Week 1 save or the 2005 roster.
The baseline replay matched all native award traits in both the Week 18
before-image and final save for 30,359 of 31,068 comparable non-playoff
player-seasons across two prior careers. On these matches, per-season
OVR impact was DE +1.36/+1.37, DT +2.32/+2.27, CB +0.21/+0.22, WR
-0.33/-0.31 and FB -1.10/-1.07. The comparison holds observed box
scores, usage, teams, cohort entry, and aging outcomes fixed. Player
ratings carry forward as paired candidate-minus-control attribute
deltas. No separate preseason or playoff replay is included. The
second projection applies effects only to exactly matched seasons.
The range of 90+ counts spans both methods and both observed careers;
it is not a confidence interval or a live result. The projected mean
and population SD use the main run and broader regular-season replay.

| Position | 2026 base mean +/- SD | 2040 observed | 2040 projected | Counts 90+: base / observed / projected range |
| --- | ---: | ---: | ---: | ---: |
| League | 76.5 +/- 8.6 | 75.8 +/- 8.8 | 76.5 +/- 8.4 | 110 / 143 / 93-128 |
| QB | 73.5 +/- 10.2 | 77.7 +/- 10.2 | 77.4 +/- 9.9 | 5 / 11 / 7-9 |
| RB | 76.1 +/- 7.4 | 78.0 +/- 8.4 | 78.0 +/- 8.4 | 5 / 7 / 6-7 |
| FB | 75.1 +/- 8.3 | 86.9 +/- 9.1 | 79.6 +/- 5.9 | 1 / 18 / 1-9 |
| WR | 77.1 +/- 7.8 | 77.5 +/- 9.3 | 76.4 +/- 8.5 | 13 / 27 / 15-21 |
| TE | 77.2 +/- 7.7 | 79.0 +/- 6.1 | 79.0 +/- 6.1 | 6 / 4 / 4-6 |
| LT | 76.6 +/- 10.5 | 77.3 +/- 7.9 | 76.1 +/- 6.7 | 6 / 6 / 1-8 |
| LG | 76.8 +/- 9.3 | 78.1 +/- 7.9 | 77.1 +/- 6.7 | 4 / 9 / 0-9 |
| C | 76.3 +/- 9.8 | 79.4 +/- 8.0 | 78.2 +/- 7.0 | 4 / 11 / 1-9 |
| RG | 76.0 +/- 9.7 | 78.6 +/- 7.9 | 77.5 +/- 7.0 | 4 / 10 / 2-6 |
| RT | 76.7 +/- 9.4 | 80.4 +/- 9.0 | 78.6 +/- 7.5 | 3 / 20 / 5-14 |
| LE | 77.1 +/- 8.0 | 69.2 +/- 5.9 | 73.5 +/- 8.4 | 7 / 0 / 1-2 |
| RE | 77.0 +/- 8.6 | 69.9 +/- 5.9 | 74.5 +/- 8.8 | 7 / 1 / 2-6 |
| DT | 76.3 +/- 7.5 | 71.1 +/- 6.8 | 77.7 +/- 9.1 | 9 / 0 / 2-7 |
| LOLB | 74.8 +/- 7.8 | 70.0 +/- 8.0 | 70.9 +/- 8.8 | 3 / 1 / 0-1 |
| MLB | 75.5 +/- 9.3 | 73.9 +/- 8.8 | 74.2 +/- 9.0 | 2 / 3 / 3-4 |
| ROLB | 75.4 +/- 7.6 | 71.6 +/- 8.3 | 72.7 +/- 9.1 | 3 / 0 / 1-2 |
| CB | 77.3 +/- 8.3 | 74.7 +/- 6.7 | 75.8 +/- 7.7 | 11 / 2 / 1-10 |
| FS | 75.3 +/- 8.7 | 72.9 +/- 7.2 | 74.1 +/- 8.5 | 3 / 1 / 4-7 |
| SS | 75.9 +/- 9.0 | 72.3 +/- 6.6 | 75.5 +/- 9.2 | 5 / 1 / 2-6 |
| K | 82.4 +/- 7.9 | 82.8 +/- 7.6 | 81.2 +/- 6.7 | 5 / 11 / 4-10 |
| P | 81.4 +/- 6.4 | 76.1 +/- 6.9 | 78.7 +/- 8.5 | 4 / 0 / 4-7 |

The projection does not refill the roster: only 1,658 club slots in
the projected run versus 1,760 in the base. Similar average OVR does
not mean similar distribution or depth. Note the remaining deficits at
DE, outside linebacker, and the number of 80+ corners. Monitor both
80+ and 90+ counts and late-season sim stat balance before release.

Reproduce from Madden Mods with Python 3 and the existing replay.py
dependencies and pinned evidence DBs. Build with calibrate_modern.py
--progression-balance, source ModernProgressionQBCBDraftTrial.db.
Then run from Franchise/Player Progression/Native Research:

    python -B replay_year15.py Run-20261220-142010-26918
    python -B replay_year15.py Run-20261220-134827-20704

replay_year15.py is a maintained read-only research utility; it
prints distributions, paired effects and baseline fit without writing
saves or running Madden. Candidate and rollback DBs are local evidence,
not installer inputs.

## Shared talent calibration (SIM-017)

joint_talent.py is a maintained offline research utility. It requires
Python 3.14, NumPy, the existing replay.py/native.py/DB reader and local
hash-pinned SIM-013/014/016 archives and DB inputs. Run from
Franchise/Player Progression/Native Research. No save edits or live game execution.

    python -B joint_talent.py reference
    python -B joint_talent.py extract --arm train
    python -B joint_talent.py extract --arm holdout
    python -B joint_talent.py extract --arm confirm
    python -B joint_talent.py validate
    python -B joint_talent.py model
    python -B joint_talent.py joint
    python -B joint_talent.py refine
    python -B joint_talent.py advanced
    python -B joint_talent.py build

The reference and extraction caches, selected search parameters and
candidate DB are generated under ignored Evidence Data. validate verifies
all 76,914 cached attribute observations and 420 native OVR fixtures.
The control reconstruction includes observed residuals and is not a
held-out forecast. model includes a separate conditional donor forecast;
joint/refine/advanced are sequential paired candidate screens. build
previews the exact selected native parameters and performs bounded SPAD
draws without writing a DB. To reproduce the binary, use --output and a
new path in Evidence Data; existing files cannot be overwritten. See SIM-017
in Franchise Experiment History for candidate SHA, outcomes and limitations.
The stored candidate is not approved for installation or staging.

## Closed-loop feedback calibration

joint_feedback.py extends joint_talent.py with observational role,
retention, market-pool and performance-feedback models. Run from
Franchise/Player Progression/Native Research using the same NumPy and archived inputs.

    python -B joint_feedback.py extract --arm train
    python -B joint_feedback.py extract --arm holdout
    python -B joint_feedback.py extract --arm confirm
    python -B joint_feedback.py fit
    python -B joint_feedback.py dynamic
    python -B joint_feedback.py scores
    python -B joint_feedback.py slots
    python -B joint_feedback.py validate
    python -B joint_feedback.py candidate
    python -B joint_feedback.py sweep

extract caches the opening club and signable FA pool, actual native
role, games played, contract covariates and next-year status in ignored
Evidence Data. fit uses only SIM-014 to learn retention, role and usage
and reports held-out errors on SIM-016 and SIM-013. dynamic reselects
players and reorders natural depth roles under observed headcounts and
market-capacity constraints; scores is an optional trait-dependent
sensitivity, not the default; slots tests independent headcount forecast.
validate checks unique identities, field ranges, roster/market size and
positional count constraints across both 15-year paths. candidate
reevaluates SIM-017; sweep stores only new offline inspection parameters,
not an installed game patch. The last tested parameter set failed the
audit; see Franchise Tuning Findings. No game/salary changes.

## SIM-018 roster-aware candidate search

joint_candidate.py is a maintained research tool using joint_feedback.py,
joint_talent.py, NumPy and the same locally pinned archived saves/caches.
From Franchise/Player Progression/Native Research:

    python -B joint_candidate.py select
    python -B joint_candidate.py evaluate
    python -B joint_candidate.py tail
    python -B joint_candidate.py group-tail
    python -B joint_candidate.py entry

The stages screen position-group native award settings, combine them for
whole-league validation, inspect elite cutoff sensitivity, and retain the
best final parameter arrays under ignored Evidence Data. To reproduce the
local candidate from the selected arrays without installing/staging:

    python -B -c "import numpy as n,joint_talent as j;p=n.load(j.E/'Joint18FinalParameters.npz');j.build_candidate(parameters=((p['thresholds'],p['awards'],p['aging']),p['draft']))"

Pass output='Evidence Data/NewCandidate.db' to build_candidate only to
write a new evidence DB; existing files cannot be overwritten. The
verified SIM-018 payload is Joint18RosterAwareTrial.db; see Experiment
History for SHA and projections. This is an exploratory candidate, not
a passing run or an installer input. No full game/cap or role-capacity
forecast is claimed.

## Feedback model revision: tier, elite and aging calibration

Run from Franchise/Player Progression/Native Research with NumPy and the locally pinned
archives (including SIM-018). The maintained entry points are:

    python -B joint_talent.py extract --arm sim018
    python -B joint_feedback.py extract --arm sim018
    python -B joint_feedback.py revision --seeds 2 3 4

The revision command compares original, retention-only and refined profiles,
with an equal-weight sensitivity summary, holding SIM-018, SIM-016 and
SIM-013 out of the SIM-014 training fit. --arm selects one evaluation archive;
--training explicitly selects a different training set, with overlap rejected.
For future parameter sweeps, use prepare_forecast(profile, train_arms) and
forecast_profile(arm, config, seed, profile, train_arms, draft, prepared=...)
in joint_feedback.py; prep is reusable across seeds and arms using the same fit.
Use both retention and refined profiles, and the baseline comparator; do not
select by one seed or one late-year count. Detailed validation includes
reconstructed tier probability error, end-of-season OVR, observed-Post-input
rollover, older elite retention and whole-career positional/count errors.

The newest archive is not the default training set. Fine cells match rating,
natural position, rank, phase and service; age/elite interactions improve
survival prediction. Native PYRA aging remains exact where applicable; the
remaining offseason correction is observational, not an award trace. The
model remains conditioned on exogenous rookie supply and roster capacities.
See Experiment History for measured gains and remaining misses. No game
files or installer inputs are changed.

## Fixed positive performance thresholds

    python -B joint_candidate.py fixed-cutoffs

Fits integer positive cutoffs from verified SIM-018 regular-season scores by native position group. Returns offline PLLO arrays, retains loss cutoffs and PWRA/PYRA values, and saves the compact ignored FixedPositionalCutoffs.json evidence. The command checks prior archives and held-out seasons; it does not build or install a database. See Experiment History for the exact settings and limitations.

## Fixed-cutoff award payout search

    python -B joint_candidate.py award-search
    python -B joint_candidate.py award-evaluate
    python -B joint_candidate.py award-refine
    python -B joint_candidate.py award-refine-evaluate
    python -B joint_candidate.py award-robust
    python -B joint_candidate.py award-robust-evaluate

These ordered research commands keep fixed positive cutoffs, draft, native
aging and negative awards unchanged. They screen integer award packages using
the historical-model profiles and the SIM-018 current-score counterfactual.
Generated arrays and metrics live in ignored Evidence Data. The second
refined package is an offline comparator only; none met the audit. See
Experiment History for exact validation and limitations.

## Joint award frequency and payout search

    python -B joint_frequency.py screen
    python -B joint_frequency.py sensitivity

Historical research commands; require pinned SIM-018/SIM-014/SIM-016 caches,
NumPy and the fixed-cutoff award screen evidence above. Test eight proposed
per-position award mixes against 11 integer payout families and compare
frequency-only, amount-only, uniform and position-specific combined arms.
Validate selected settings on fresh seeds, recorded scores and translated
older entry supply. Exact arrays and evidence are written only to Evidence
Data/JointFrequency*. No native archive, game or installer changes. See
Experiment History for the results and limits; none passed the audit.

## Targeted high-tier payout comparison

    python -B targeted_high_award.py

Historical research. Requires the JointFrequency-uniform-2 arrays, pinned
SIM-014/SIM-018/SIM-016 caches and NumPy. Screen increases to exceptional
awards in weak groups and high OVR buckets only; retain every cutoff and
other award. Outputs TargetedHighAwardEvaluation.json and exact arrays in
the ignored Evidence Data folder. Full OVR histograms and independent
sensitivity cases included. No game/install changes; none passed.
