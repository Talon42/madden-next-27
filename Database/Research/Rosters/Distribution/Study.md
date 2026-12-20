# Madden NEXT 27 | A 30-season rating standard

> Raw game-table exports, per-player diagnostic/source records and generated player atlases remain in the local project; they are intentionally excluded from Git. Aggregate tables, own algorithms, charts and methodology are versioned. Recreate local datasets from the pinned inputs and documented extraction commands; links to local evidence require the working dataset.
**Research decision • 19 December 2026 • PC test installation • No gameplay changes**

## Recommendation

Use **116 of 1,759 club players at 90+ (6.59%), including five QBs**, as the opening reference. Allow roughly 96–136 league-wide and four to seven QBs. Reserve 95+ for about 33 players and 99 for about three. Aim for 335 at 85+ and 677 at 80+. The mean is 76.41, down only 0.87 from the recomputed roster. Most of the work is separating outstanding starters from solid ones. The installed QB trial already reaches five. Review tackle, interior line, DT and safety first.

**Approve this for measurement only.** Opening deals survive rating changes. The main risk comes at the first renewal wave, followed by potential under-spending. With the installed demands the model uses 88.6% in 2027 and only 57.9% in 2055. No credible talent distribution tested fixes that pricing gap. The more expensive experimental market uses 90.2% and 72.2%. Both require a live CPU test. Increasing OVR to force spending would work against scarcity.

High confidence in counts and installed inputs, moderate in broad scarcity and relative price effects, low in individual slots, CPU outcomes and long-run utilization. Throughout, an active player means a club PLAY row, including injuries. The target keeps the installed headcounts to isolate ratings. It is larger than the NFL 53-man convention.

![Current ratings and preferred shape](figures/ratings.png)
![League tier shares](figures/tiers.png)

## Counts and roles

| Overall | stored | actual | actual_pct | target | target_pct |
| --- | --- | --- | --- | --- | --- |
| 99 | 4 | 6 | 0.34 | 3 | 0.17 |
| 95–98 | 59 | 51 | 2.90 | 30 | 1.71 |
| 90–94 | 172 | 140 | 7.96 | 83 | 4.72 |
| 85–89 | 312 | 236 | 13.42 | 219 | 12.45 |
| 80–84 | 299 | 281 | 15.97 | 342 | 19.44 |
| 75–79 | 321 | 326 | 18.53 | 330 | 18.76 |
| 70–74 | 325 | 324 | 18.42 | 327 | 18.59 |
| 65–69 | 175 | 261 | 14.84 | 271 | 15.41 |
| 60–64 | 64 | 95 | 5.40 | 122 | 6.94 |
| <60 | 28 | 39 | 2.22 | 32 | 1.82 |

| position | N | 99 | 95–98 | 90–94 | 85–89 | 80–84 | 75–79 | 70–74 | 65–69 | 60–64 | <60 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QB | 87 | 0 | 2 | 3 | 9 | 12 | 10 | 15 | 16 | 13 | 7 |
| HB | 122 | 0 | 2 | 4 | 11 | 22 | 27 | 28 | 18 | 8 | 2 |
| FB | 16 | 0 | 0 | 1 | 2 | 3 | 4 | 3 | 2 | 1 | 0 |
| WR | 190 | 1 | 3 | 9 | 20 | 39 | 39 | 38 | 29 | 9 | 3 |
| TE | 98 | 0 | 1 | 4 | 12 | 20 | 18 | 19 | 17 | 6 | 1 |
| LT | 67 | 0 | 2 | 4 | 12 | 14 | 8 | 8 | 11 | 6 | 2 |
| LG | 61 | 0 | 1 | 3 | 11 | 14 | 10 | 7 | 9 | 5 | 1 |
| C | 67 | 0 | 1 | 3 | 11 | 15 | 11 | 9 | 11 | 5 | 1 |
| RG | 68 | 0 | 1 | 3 | 11 | 14 | 12 | 10 | 11 | 5 | 1 |
| RT | 61 | 0 | 1 | 3 | 12 | 13 | 9 | 7 | 10 | 5 | 1 |
| LE | 83 | 1 | 1 | 4 | 8 | 15 | 16 | 17 | 14 | 6 | 1 |
| RE | 74 | 0 | 2 | 4 | 8 | 14 | 15 | 14 | 11 | 5 | 1 |
| DT | 165 | 0 | 3 | 7 | 15 | 26 | 36 | 38 | 26 | 11 | 3 |
| LOLB | 64 | 0 | 1 | 3 | 4 | 9 | 13 | 17 | 11 | 5 | 1 |
| MLB | 67 | 0 | 1 | 4 | 8 | 13 | 13 | 13 | 9 | 5 | 1 |
| ROLB | 66 | 0 | 1 | 3 | 4 | 9 | 14 | 17 | 12 | 5 | 1 |
| CB | 175 | 1 | 2 | 8 | 25 | 41 | 34 | 28 | 24 | 9 | 3 |
| FS | 86 | 0 | 1 | 3 | 12 | 15 | 14 | 17 | 16 | 7 | 1 |
| SS | 78 | 0 | 1 | 3 | 11 | 15 | 13 | 15 | 13 | 6 | 1 |
| K | 32 | 0 | 2 | 4 | 7 | 9 | 7 | 3 | 0 | 0 | 0 |
| P | 32 | 0 | 1 | 3 | 6 | 10 | 7 | 4 | 1 | 0 | 0 |

Use the columns as overlapping role guides in football terms. 90+ represents franchise talent, 85–89 above-average starters, 80–84 ordinary established starters, 75–79 marginal starters and principal rotation, 70–74 reserves and development, 65–69 replacement depth, and lower grades fringe or early projects. Workload and role settle ambiguous cases. A starting K or P can grade below 80. Developmental status also depends on age and experience.

The cumulative anchors in [model.py](model.py) are judgment calls constrained by observed room sizes, workload, the older engine and price sensitivity. Approximately 21 core offensive and defensive roles per club fit above 79. Starting assignments extend below that threshold. Use 26 such QBs plus six lower-rated starters, 39 backs in shared roles, 72 receivers and 77 corners for multi-receiver and nickel packages. The 16 FBs are optional specialists with six at 80+. Preserve the project's mid-tier TE proxy through its dedicated FB rows. TE has 37 at 80+ including receiving and inline roles. The five OL rooms together cover most regular jobs, with LT slightly deeper at the top. Split ends share 12 elite slots, DT has ten for a large rotation, and the three LB rooms share 13 to limit double-counting edge talent. FS and SS share eight. Side-specific differences have weak evidence. Pool mirror roles when evaluating swaps.

K/P get three 95+ combined and no required 99. Stock had seven 95+ among 67, the modern selected source had zero 90+ among 69. The project's steep linear kick-power and accuracy formulas amplify small changes. Do not infer positional dominance from high specialist OVR or compensate for low specialist pay with extra 99s. The illustrative WR, LE and CB 99s can move across positions with evidence.

![Positional counts](figures/heatmap.png)
[All 21 paired position charts](figures/positions.png) use the same order and colors. Outer rings show the recomputation.

[ratings.csv](ratings.csv) covers every integer 0–99, disjoint bands and cumulative cutoffs. Difference is target minus recomputed actual. Stored is a separate count. Percentages use each population and position's own denominator. ALL is the sum of positions. Spread each anchor interval evenly using rank midpoints and integer flooring, with the lowest tail starting at 53. Low/high cases shift active slots by −1/+1 with four/seven elite QBs and otherwise fixed QB band totals. They give 94/158 elite players, deliberately testing outside the preferred envelope. The high case includes ten 99s. Per-cell review tolerances are ±ceil(0.65√target), at least one and bounded by room size, with explicit 90+ overrides. These are soft diagnostic limits, neither simultaneous extrema nor statistical confidence intervals. Check cumulative tails before individual cells.

Keep the 622 FAs independent. Their design survival percentages at 80/75/70/65/60 are 1/6/22/54/84 rounded within each room, with no planned 85+. Five currently clear 85 by calculation, including Wagner at 92. Investigate unsigned veterans separately. The active zero-year subset inherits its parent's mapped slots and must never be added again. For incoming classes use the separate 224-slot draft_reference, largest remainders by camp position frequency and empirical within-position quantiles, ±2 sensitivity. Actual there is the 223 rostered rounds 1–7 camp players in 2055, stored only. It is a baseline for testing, subject to signing selection.

## What is actually installed

Direct reads of DB_TEMPLATES.dat members 3/6/9 give matching 170-row SADP monetary fields, $301.2M SCAD, $90M SLRI.SMAD and thirty paired SCIP/SLIP values of 6. Member 5 club IDs 1–32 and FA 1009 exclude historical teams. One club carries 54 and the rest 55. All 2,381 IDs match DB_TEAMS.dat members 0–31 and 228 on POVR and PAWR. Editable TEAMS exports disagree on 93 POVR and 2,229 PAWR. The installation hashes 68485033… and 69ba5111… match the live QB trial context. Gameplay.dll 628bd13f… matches staged finance runtime. The staged receipt instead points to template 006faa8a… and teams a31d4cc1… . Its SAYR, SLRI.3 and PLAY CSV digests match the editable exports, including 6% and the $14M staged ceiling. No staged SADP override appears. [Budget release notes](../../../../Franchise/Budgets/README.md) identify the built 1.2.5.0 as 8%. That release was not reinstalled. [Input digests](sources.csv) preserve identification.

The live QB row 7 matches Veteran Balance V1 Tuned6 pricing. VetMid and the experimental DLL curve are distinct. The latter two are absent from this installation. [Negotiations](../../Budgets/Negotiations.md), [V1](../../../../Franchise/Budgets/Research/Salary%20Curve/README.md) and Gameplay/Research Inputs/Salary Curve receipts document the alternatives. The installed QB review took 14 projected elites to five, with 58 of 108 QBs editorially reviewed. Later quick-sim fixtures are separate saves.

Use [Overall Formula](../Overall%20Formula.md) and Rosters/derived.py unchanged. The project combines 18 direct traits, PBKT→PBTK and rounded mean short/medium/deep accuracy during conversion. For ordinary positions sum weighted deviations from 50 in tens, round once to even, add base and clamp. K/P use their own affine formulas. Stock matches 1,643/2,009 exactly and all within one. Native PORC fields differ. Current stored POVR matches only 322/2,381, including all 108 QBs, with errors up to 12 after the non-QB trait trial. Treat recomputation as a working estimate and verify native refresh. The club counts at 90+ are 235 cached versus 197 calculated. Neither is a measured post-refresh count.

## Evidence behind the scale

* [Reference extract](reference.csv) uses the project's Patch 6 PC stock clubs (1,728, mean 77.37, 220 at 90+, 64 at 95+, four at 99) and selected Madden-27-RL5-9280390 clubs (1,932, mean 73.97, 95/38/5). The supplied official-labeled file's exact date and provenance are unconfirmed. Exclude FA and compare rates. Unadjusted conversion gives 490 at 90+ and 122 at 99. Stock LT had 16/63 at 90+, WR 14/178. Both sources had nine elite QBs. [Project intake](../Research%20Notes.md) explains selection and trial transforms.
* [Madden 06 archive](https://2karchive.com/guides/madden-99-club/) lists both Akers and Vinatieri at 99. [Kansas City's August 2024 release](https://www.chiefs.com/news/seven-chiefs-earn-90-ratings-in-madden-nfl-25) reports seven 90+ including two 99s on one contender. [EA's Madden 26 reveal](https://www.ea.com/games/madden-nfl/madden-nfl-26/reveal-week-hub) and [July 28, 2025 coverage](https://www.sportingnews.com/us/nfl/news/madden-26-ratings-99-club-players-2025/3f7f13222972939a860215a0) identify seven launch 99s. These are tail checks, with no complete verified 06/25/26 league census.
* The [2024 AP team](https://amp.nfl.com/news/2024-all-pro-team-lamar-jackson-jamarr-chase-justin-jefferson-highlight-roster) distinguishes one first-team passer and multiple receivers. The [January 2, 2025 original Pro Bowl lists](https://media.nfl.com/news-and-releases/pbg/rosters-announced-for-2025-pro-bowl-games-) name six QBs and 88 total selections including special teams. The [2025 NFL QB Index](https://www.nfl.com/news/ranking-all-63-starting-quarterbacks-from-the-2025-nfl-season) covers 63 starters including relief roles. Awards, editorial rankings and starts have different denominators. [NFL roster rules](https://operations.nfl.com/rules-officiating/featured-rules) and [Green Bay's 2024 personnel discussion](https://www.packers.com/news/mike-s-mid-week-chat-what-are-the-keys-to-beating-the-rams-2024) inform roster and nickel assumptions.
* Downloaded December 19 from [nflverse snaps](https://github.com/nflverse/nflverse-data/releases/tag/snap_counts) and [regular-season player stats](https://github.com/nflverse/nflverse-data/releases/tag/stats_player). Retained 2023–25 CSVs. For each PFR ID take modal position and sum larger offensive/defensive game share divided by 17. Established ≥60%, rotation 25–<60%, depth below. Exclude dedicated specialists. [Annual counts](nfl_usage.csv) average 24.7 established QBs, 51.3 WR, 65 CB, 20.3 TE and 10.3 RB. Another 75.7 WR and 42.3 RB rotate. Injuries reduce shares. Generic OL/DL/DB codes change across years. These counts guide depth, with no equation equating snaps to talent.
## Frozen salary tests

[Salary grid](salary.csv) uses millions of 2026 dollars. Filter by curve and scenario. Each row has the modeled opening annual ask, cap percentage, annual bonus component, population and full repricing exposure. The grid includes 60–99 and the lower tail. [Raw SADP](anchors.csv) provides SIDO, SBID, base bounds and row identifiers. Interpolate their all-in annual sum between rows 5/6/7 at 80/90/100, mapping 99 directly to 7. A $1.5M manual change moved 98 Mills by $0.3M/$1.2M on rows 6/7. DT 83 and WR 82 support the lower segment. Two natural 99 QBs reached row 7. Rows 8/9 showed no 98 effect. Below 80 extrapolate ten-point spacing down through rows 4/3 at 70/60. That extension, universal 99 behavior and CPU interpolation are assumptions. Round to $10k and protect [service floors](minimum.csv) ($885k to $1.30M, longest-service grid). Model the floor on all-in pay. A base-only minimum could increase results. SMAD offer ceilings and SADP bounds are separate. No modeled opening central grid ask reaches the $90M ceiling.

VetMid reconstructs 80 and 99 from NativeBandAllocations.old_native_ask, 90 from VetMidReplay.new_ask_90, scaled by 301.2/338.428256. Retain installed lower rows and bonus inputs as proxies. Installed QB 80/90/99 costs $4.05/11.33/28.41M versus $4.05/40.05/59.63M in VetMid. [Prior NFL benchmark](../../../../Franchise/Budgets/Research/NFL%20Contract%20Benchmarks/Benchmark.md) has eight premium extensions at 20.77% median APY and six bonuses near 26.55% of new money. Installed 99 is just 9.43%. Native tests found Jackson at Expects and Williams at 110%, with manual prefills higher. Keep bonus inside total. The grid's +10% and three-year 90% initial charge are sensitivities. Neither is a fitted CPU discount or premium.

![Position price schedules](figures/curves.png)

### Cost of the distribution versus cost of the curve

| curve | scenario | premium90 | top99 | new_market_M | 2055 use % | 2055 P90 % |
| --- | --- | --- | --- | --- | --- | --- |
| installed | POVR | 235 | 4 | 7547.00 | 73.49 | 84.49 |
| installed | recalc | 197 | 6 | 6655.23 | 65.02 | 76.01 |
| installed | low | 94 | 0 | 5441.29 | 53.50 | 63.01 |
| installed | central | 116 | 3 | 5906.89 | 57.90 | 68.03 |
| installed | high | 158 | 10 | 6420.25 | 62.77 | 74.04 |
| VetMid | POVR | 235 | 4 | 9688.78 | 94.07 | 111.15 |
| VetMid | recalc | 197 | 6 | 8549.72 | 83.24 | 100.88 |
| VetMid | low | 94 | 0 | 6731.84 | 65.93 | 80.73 |
| VetMid | central | 116 | 3 | 7395.91 | 72.23 | 90.19 |
| VetMid | high | 158 | 10 | 8141.16 | 79.32 | 97.48 |

Market is the annual replacement quote for every slot in 2026 dollars, useful for price decomposition only. Holding installed prices fixed saves $748.34M versus recomputation. Mapping only players originally at 90+ saves $184.66M (25% of net). Under VetMid those amounts are $1,153.81M and $344.56M (30%). The rest comes from lower ranks including the expensive 80s. This sequential split includes changes within the elite group. At unchanged central ratings, moving between the two frozen schedules changes quotes by $1,489.02M. The decomposition depends on order. A cached-rating analysis alone materially overstates costs.

[Economy](economy.csv), [clubs](teams_model.csv) and [positions](positions.csv) follow a separate renewal calculation for each year. Scale cap and new asks by 1.06^(year−2026), ending at $1,632.02M. Link installed PGID to SimTest POID and check surnames. Use installed affiliations, removing Decker from that save's club sample. SimTest contains 1,760 rostered, seven recalculated elite QBs and $8,407.57M player hits. Our matched 1,759 start at $8,404.77M, or 87.2% with median room $26M. TCP0 is zero. PCSA matches PSA+PSB at PCON−PCYL exactly in the matched sample. Retain each remaining scheduled charge. Renewal waves start with 659, 398 and 369 expirations. After expiry keep a constant role, price at signing with service advancing to the maximum and apply terms 4/3/2/1 at 90+/80+/70+/rest. Annual charge factor is 1 + .08 × (zero-based deal year − (term−1)/2). This preserves contract totals and allows backloading. Repeat by slot. This isolates turnover timing without forecasting actual identities, trades, regression, bidding or cuts. No retrospective repricing.

| curve | scenario | year | use_pct | use_p10 | use_p90 | median_room_M | over_cap | under5pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| installed | recalc | 2027 | 90.41 | 67.65 | 105.89 | 13.45 | 7 | 17 |
| installed | recalc | 2055 | 65.02 | 50.49 | 76.01 | 535.80 | 0 | 0 |
| installed | central | 2027 | 88.62 | 65.85 | 102.65 | 19.62 | 7 | 12 |
| installed | central | 2055 | 57.90 | 45.13 | 68.03 | 659.84 | 0 | 0 |
| VetMid | recalc | 2027 | 92.64 | 68.83 | 109.09 | 8.21 | 12 | 19 |
| VetMid | recalc | 2055 | 83.24 | 58.40 | 100.88 | 208.76 | 4 | 7 |
| VetMid | central | 2027 | 90.24 | 66.66 | 105.32 | 13.66 | 9 | 17 |
| VetMid | central | 2055 | 72.23 | 49.77 | 90.19 | 409.59 | 0 | 0 |

In 2027 central installed terms expose 14 of 66 expiring 85+ players on teams above cap if all retained, versus 19 of 87 under recomputed grades. VetMid exposes 24 versus 41. These are candidates for release or movement. League-wide unsigned counts cannot be inferred. The prior control/full/mid replays actually left 1/20/10 unsigned non-specialists at 85+, including 0/12/5 at 90+. Three elite QBs were out in mid. Prescott was under contract at UFA opening. Do not assume every absence was a rejected bid. Single-digit to low-teens unsigned 85+ is a risk scenario for the experimental market, with no calibrated forecast for installed demand.

In [reserve stress](reserve.csv) replace seven cheapest slots per team with seven at the SimTest zero-year mean ($2.20M each at opening scale), plus 5% of cap for injuries, dead money and market flexibility. This conservative overlay can replace already cheap rookie slots. In 2027 17 installed and 19 VetMid central teams breach that budget. In 2055 zero and one do. At VetMid 2055 the nine-elite club uses 86.1%, the zero-elite club 41.7%, and a seven-elite team 92.7%. Team quality is a roster proxy. At +10% on all charges two central VetMid clubs exceed cap in 2055. The high case's 97.5% P90 before reserves argues against embracing 158 elites.

![Distributions by club](figures/teams.png)

### NFL comparison and QB bound

| group | NFL | installed central | installed recalc | VetMid central | VetMid recalc | opening |
| --- | --- | --- | --- | --- | --- | --- |
| QB | 8.29 | 3.32 | 3.53 | 7.17 | 8.19 | 9.60 |
| RB | 3.86 | 4.13 | 4.81 | 4.67 | 5.67 | 4.33 |
| WR | 9.00 | 6.96 | 7.25 | 9.08 | 9.43 | 9.84 |
| TE | 4.47 | 3.19 | 2.84 | 3.42 | 3.09 | 4.20 |
| OL | 15.71 | 10.14 | 10.75 | 12.70 | 13.93 | 16.85 |
| IDL | 8.45 | 6.47 | 8.24 | 7.35 | 9.72 | 9.67 |
| EDGE | 10.37 | 7.83 | 9.47 | 9.08 | 11.33 | 8.90 |
| LB | 5.76 | 6.36 | 7.88 | 7.12 | 9.04 | 8.16 |
| S | 5.43 | 3.48 | 4.16 | 4.14 | 5.33 | 6.18 |
| CB | 7.99 | 5.20 | 5.27 | 6.68 | 6.68 | 7.95 |
| K | 0.85 | 0.41 | 0.41 | 0.41 | 0.41 | 0.83 |
| P | 0.66 | 0.41 | 0.41 | 0.41 | 0.41 | 0.68 |

Percent of 32 base caps, player charges only. Opening uses matched PCSA. Other models show 2055 staggered hits. NFL comes from the December 2026 all-club [project transcription](../../Budgets/Negotiations.md) of [OTC](https://overthecap.com/positional-spending), [K](https://overthecap.com/position/kicker/2026) and [P](https://overthecap.com/position/punter/2026) at the [NFL base cap](https://operations.nfl.com/calendar-events/nfl-free-agency/nfl-salary-cap). Exclude LS, penalties and separate dead money. RB includes FB, OL includes C, EDGE uses both DE, IDL uses DT, LB includes OLB, S both safeties. Pool the front to mitigate rush-OLB ambiguity. NFL 24.58% versus central VetMid 23.56%. Snapshot dates, IR and contract structures differ. NFL total ~80.85% is a reference, never a mandatory floor.

![Spending shares](figures/payroll.png)

[QB sweep](qb_sweep.csv) fixes two at 95+, 14 at 85+ and redistributes the remaining 12 slots. Five and seven elite QBs cost 7.64% and 7.95% in VetMid replacement quotes. Nine reaches 8.25% and thirteen 8.86%. With installed prices even thirteen costs just 3.97%. These quotes are not current hits. The historical mid replay had 13 available but only ten signed, taking $504.79M in hits for those ten. Overall QB charges were 8.01% and heavily concentrated. Rookie timing matters. Use five to center on the original six Pro Bowl places with one slot of slack for an emerging player. Seven allows a strong generation and still sits below 8% in the expensive quote stress. Eight or nine merit review. There is no demonstrated insolvency threshold at seven. A repeat of eight 95+ QBs is a different, more expensive shape.

[Storage tests](limits.csv) check 4/5/7-year top QB offers each season at baseline and +10%. At 2055 even the experimental +10% five-year case is $1,777M total, $100M modeled bonus and $412M peak hit. Packed maxima ($M) are PTSA 2621.43, PCSA/PSBO 1310.71, PSA 655.35, PSB 327.67 and TEAM.TMSA 5242.87. The 32-bit unsigned cap fits. Seven years passes packed totals but crosses signed dollar arithmetic in 2055 or 2053 with +10%. A hypothetical $90M ceiling growing at 6% reaches ~$488M annually and seven years would exceed packed PTSA. Ceiling inflation, proration carryover, dead money and intermediate arithmetic require boundary tests. No blanket safety claim.

## Sustainability

[Checkpoint hashes](checkpoints.csv) cover every Reg save in FranchiseSim/Run-20261218-104021-9377. All have SEWT 25, SEWN 0, SEST 0. Club IDs 0–31 only. Exclude 1009 and inactive 1014. This is the older **8%** wide run with $14M opening offer ceiling. The [audit](../../../../Franchise/Budgets/Research/30-Year%20Audit/2026-12-18%20Wide%20vs%20Baseline%20Follow-up.md) also reports a diverging narrow run and about 70% room late in the wide career. Use it as a drift warning. It provides no direct observation of new 6% outcomes.

| year | n | mean | elite | qb90 | special90 | generated90 | maxed | 90+ % | low | high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026 | 1760 | 79.17 | 241 | 13 | 16 | 0 | 4 | 13.69 | 96 | 137 |
| 2030 | 1707 | 80.12 | 423 | 14 | 35 | 2 | 28 | 24.78 | 93 | 132 |
| 2035 | 1697 | 77.60 | 244 | 8 | 34 | 27 | 17 | 14.38 | 92 | 132 |
| 2040 | 1647 | 75.43 | 93 | 1 | 28 | 79 | 3 | 5.65 | 89 | 128 |
| 2045 | 1675 | 75.71 | 127 | 2 | 22 | 127 | 5 | 7.58 | 91 | 130 |
| 2050 | 1674 | 75.41 | 110 | 1 | 33 | 110 | 13 | 6.57 | 91 | 130 |
| 2055 | 1683 | 75.58 | 113 | 2 | 28 | 113 | 7 | 6.71 | 91 | 131 |

Use the same target rates throughout, scaled to observed roster sizes. The checkpoint envelope is 96–136 per 1,759 and four to seven QBs across the league. Also review 29–37 at 95+ and one to five 99s at opening size. [All 6,600 position and league band rows](sustainability.csv) include fixed counts, percentages, scaled expectations and review limits. Trigger investigation after two consecutive misses or immediately for major imbalances. Never rerate annually to hit them.

![Historical franchise](figures/drift.png)

Generated proxy means PYRP below elapsed seasons. Only two of 423 elites in year five qualify, implicating development of inherited players. All 113 qualify in 2055, but 22 are P, 18 WR and just one CB. LT/LG/C/RG/RT together have three. The global total hides severe drift. [Camp sample](camp.csv) covers 29 years. Round means 74.0/69.6/67.5/65.9/63.3/60.5/56.9, maxima 85/85/83/85/73/69/68. See [round by position](draft.csv). Round 8 is excluded. Compare camp and Week 1 before blaming generation.

[Age transitions](age.csv) match adjacent club rows by PGID, names and age +1. Mean surviving changes through age 23, 24–26, 27–29, 30–32, 33–35 and 36+ are +1.36/+1.22/+0.69/−0.20/−1.13/−1.49. Missing next-year club fractions are 25/12/3/6/37/57%. These combine releases, ID churn and retirement. Retirement-only rates remain unknown. [Depth](usage.csv) shows primary-position slot zero averaging 84.23 versus 72.55 elsewhere including unlisted players. Injury-table matches average 79.89 versus 76.75. Flags need duration validation. Starts, actual snaps, progression opportunity and injury are confounded. Track DCHT changes, snap leaders, INJY, generated traits, camp gains, progression/regression and retirement transitions separately, especially line skills and kick power.
## Rating a player

1. Freeze the comparison date and eligible pool. Within each season and position use fractional midrank (average ascending rank − 0.5)/N, reversing adverse metrics. [Performance check](nfl_seasons.csv) uses QB 200 attempts, HB 100 carries, WR 50 targets and TE 40 targets. QB blends 60% passing EPA divided by attempts plus sacks and 40% completion percentage over expectation, each ranked separately. Other roles use rushing EPA/carry or receiving EPA/target. Scheme, blocking, rushing QBs and role mix limit interpretation. Compare a separate lower-volume cohort as a sensitivity. Exclude below-threshold seasons from the main calculation.
2. For the latest three complete seasons use weights .50/.30/.20 times min(1,volume/(2×threshold)). Score = prior + Σ(weight × (percentile − prior))/(.25 + Σweight). Default prior .50. With no qualified work use camp position-round median OVR, pooling the round if fewer than ten observations. For early-career players use that OVR's positional midpoint CDF as prior until the first full season, then .50. Use round 7 as a broad undrafted fallback with ±7 OVR uncertainty. Rookie priors are a prospective rule. The historical check uses .50 for all qualifiers.
3. For FB, OL, defensive roles and blocking TE, pre-register equal-weight percentiles of role-specific success on charted assignments, with 300 relevant snaps minimum. Pair lead-block success and protection for FB, run and pass block wins for OL, pressure and run-stop rates for rushers, tackle success and coverage success for off-ball LB and DB. Compare like alignments. Require at least 50 graded opportunities per component. For K require 20 FG attempts and rank makes above expectation within distance buckets. For P require 40 punts and rank net above field-position expectation. Use the same weights, volume discount and shrinkage. If charting is missing, leave evidence unscored. Do not substitute snap count for quality.
4. Sort descending on unrounded score in the frozen role universe. Interpolate the descending integer target sequence at fractional rank, using equal midrank for ties. For a complete population percentile p use rank 0.5 + N(1−p), clipped to [1,N]. For a partial starter leaderboard use ordinal rank directly only as a sensitivity, preserving reserve slots. In [diagnostic.csv](diagnostic.csv), rank_position uses recomputed OVR with stored and PGID tie breaks for accounting. Central and range_min/max are that proxy ±3 (±5 rookies). PTSA/PSBO use $10k units, nominal AAV is PTSA/PCON converted to millions, FA blank. Separate rank and evidence ranges use [qualified ranks](nfl_ranks.csv), ±2 ranks if summed weight ≥.75 else ±5, then expand one OVR. These are review intervals. Unique exact name and role yielded 168 multi-season and 94 single-season matches, with identity and coverage uncertainty. Missing matches carry low confidence. Purdy leads the pass-only screen while Allen ranks fourth. Review rushing and situation before drawing conclusions.
5. Treat adjacent ranks sharing an interval as equivalent for review. At QB ranks five and six the grid gives 90 and 89, a VetMid difference near $3.60M at opening scale. Report both prices and preserve the evidence if that gap is uncomfortable. Avoid rounding percentiles or snapping to multiples of five. Minimize Σ((attribute−evidence mean)/uncertainty)² over supported integer ranges, freezing measured speed, power, size and independently established traits. Evaluate the unchanged project formula on each feasible vector. Prefer the lowest loss inside the review interval. If no feasible solution exists flag it and retain the evidence. Resolve equal losses by least absolute change then field order. Never write an independent Overall target.
6. Validate in quick-sim by within-season rank errors among 200+, 300+ and 350+ attempt cohorts, matching player IDs and checking starter changes. [QB research](../Research%20Notes.md) reports league completion near 56% and improved completion ranks in two candidates with inconsistent INT and Y/A effects. Do not chase modern raw totals or globally adjust awareness and throw power.

## Smallest decisive tests

* On a disposable future franchise, compare stored and native post-refresh ratings for all positions. Capture demands at 69/70, 79/80, 89/90 and 98/99, including minimum-bound K/P, an FB and a non-QB premium role. Read back actual bonus, year schedule and total after signing. Stress late seven-year QB deals separately.
* Once authorized, match current versus preferred with the same frozen installed curve, rosters, contract vintages and CPU settings through two renewal waves. Record pre-renewal, early bids, close, cuts and Week 1. Track 85+ unsigned, 90+ QBs, roster minima, penalties and room. Repeat only a failing market with a changed QB tail to isolate concentration.
* Carry matched 6% saves through year five and then 30 if opening economics pass. Capture every camp and Week 1 plus retirement lists. Repeat a second seed if directional drift persists. Investigate progression first for early surges, then class traits and position conversion for late imbalances. No quota enforcement.

## Reproduction

Run from this directory with Python 3.14 and the retained Research Environment/lib dependencies. Set PYTHONPATH to Research Environment/lib and MPLCONFIGDIR to the absolute Research Environment directory. Run python -B extract.py only to refresh inputs from the matching archives and saves, then python -B model.py, python -B evidence.py and python -B plots.py. Inputs and outputs stay here. The report records this snapshot. Recheck numbers before using it with newer files. [Sources](sources.csv), [camp metadata](camp_meta.csv), opening.csv, installed.csv, career.csv and raw NFL files preserve the sample. The source archive readers reside in Rosters. No game, roster, salary table or installer writes are part of this workflow.
