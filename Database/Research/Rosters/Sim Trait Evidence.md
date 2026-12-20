# Quick-Simulation Trait Evidence

Controlled and observational research; no automatic rating formula is implied.

## League pace and coach philosophy baseline

All three 30-season careers (90 seasons, 24,480 games) have 544 regular-season BTES team-game rows per year. BTES.tspa is pass plays including sacks, BTES.tsra is rushing attempts. In 2026, 2040 and 2055 of the new run, all 1,632 team-game rows reconcile exactly to BOFF.gaat + gasa and BOFF.guat respectively. Do not add sacks again to tspa. This counts offensive plays, not special teams, penalties that nullify a play, or every snap. NFL comparison uses the same attempt + sack + carry definition from local NFLverse REG files 2022-25 (542 team-games in 2022; 544 otherwise).

| Per club/game | Stock 1 | Stock 2 | New 30 years | New late decade | NFL 2022-25 |
|---|---:|---:|---:|---:|---:|
| Offensive plays | 65.09 | 65.19 | 65.25 | 65.41 | 62.38 |
| Pass plays including sacks | 35.74 | 36.01 | 35.79 | 35.73 | 35.39 |
| Rush plays | 29.35 | 29.18 | 29.46 | 29.68 | 26.98 |
| Pass share (%) | 54.91 | 55.24 | 54.85 | 54.62 | 56.73 |
| Sacks | 2.94 | 2.96 | 3.03 | 3.01 | 2.44 |

Official NFL league standings scoring benchmark (regular season; total Points For reconciles to total Points Against for all 32 clubs):

| Season | Team games | Total points | Points/team/game |
|---|---:|---:|---:|
| 2022 | 542 | 11860 | 21.8819 |
| 2023 | 544 | 11842 | 21.7684 |
| 2024 | 544 | 12464 | 22.9118 |
| 2025 | 544 | 12519 | 23.0129 |

Equal-weight season mean 22.3937; pooled 48685 points / 2174 team-games = 22.3942. Sources: https://www.nfl.com/standings/league/2022/REG ; https://www.nfl.com/standings/league/2023/REG ; https://www.nfl.com/standings/league/2024/REG ; https://www.nfl.com/standings/league/2025/REG . Includes all points, not only offensive TDs. The earlier pace-only trial averaged 18.80 and passing candidate 21.28 points/team-game; the new target is 22.39.

The native sim has about 4.6% more plays than the NFL benchmark, not a shortage. Passing volume is nearly right; rushing volume is about 9.2% too high. The 10th/50th/90th percentile of team-game offensive plays is 55/65/76 in each career. League output needs a modest pace adjustment and material efficiency/turnover changes; do not simply multiply all season statistics.

Coach philosophy screen corresponds to COCH.COTR (offensive pass %), COTA (offensive aggression), CDTR (defensive pass %), CDTA (defensive aggression), CRBT (RB1/RB2 split), CDTY (base defensive alignment). The screenshot of J. Minter shows 53% run/47% pass, 50% defensive pass, 90% RB1, 3-4; matching Reg2026 row COTR=47, COTA=58, CDTR=50, CDTA=80, CRBT=90. Actual Minter team pass-play share 48.7%, 62.9 total plays/game. Match 32 opening head-coach COCH rows by TGID/COPS=0 to regular-season BTES results. Across 960 team-seasons in the new career COTR vs pass-play share Pearson r=.833; opening-season .880, late decade .763. COTR vs play volume -.085 overall, .073 at opening, .008 late. COTA vs play volume -.053 overall, .350 at opening, .044 late. Observations are not causal; compare same starting roster and coaching roles in a controlled sweep. In 2055, 26/32 head coaches have COTR=50 and 27/32 COTA=50; generated/retained coach profiles compress toward 50. Base coach creation and succession must also be considered.

Native follow-up: Database/Research/Coaches/Coach Aggression.md establishes the three quick-sim COTA gates and the separate played-game script context. The matched crossover is supporting evidence only. CDTA is loaded in both modes. The full stock played-game rule census contains no CDTA operand, and a quick-sim execution read is also unverified. The played COTA path selects situational play groups, including fourth-down, fake-kick and two-point choices.

Order of work: (1) identify native play/possession/clock generation and calibrate pace under fixed coach settings; (2) independently map and calibrate baseline completion, INT, sack, YPC, kicking and other event efficiencies; (3) controlled coach strategy sweeps for played and quick-sim paths (pass mix, offensive/defensive aggression, defensive alignment, RB1 split); (4) apply real-world team strategy profiles and retest joint pace, efficiency, distribution and workload. Pace and efficiency may still interact with play calling, run clock, turnovers, defensive pressure and pass depth. Keep roster and progression parameters frozen for these tests. Native quick-sim event callers and working stat/trait loading start points are documented in Durability/README.md; do not assume the played-game path uses the same coefficients. No new game edits from this baseline.



### QB-only rerating test (Dec 18, 2026)

Start from the designated install's Phase 5 test, not from Madden 27 raw attributes. Use the NFL QB Index full 2025 review and Week 15 2026 as editorial cross-checks, weighted by sustained vs short-term performance rather than directly converting ordinals, plus the existing Madden 27 translation for player traits. Assign editorial tiers to 58 QBs; for the other 50, take back half the Phase 5 awareness uplift rather than claiming player-level data we do not have. Preserve movement, throw power, native calculated tendency and stored tendency. Edit only awareness, throw accuracy, and initialize stored QB Overall from the unchanged legacy project formula. An in-game freshness check is still needed.

All 108 active roster/free-agent QB identities had exactly one copy on each archive side. Rehearsal and live readback verified 470 cells in 34 PLAY tables (DB_TEMPLATES entry 5 and DB_TEAMS club/free-agent entries). Club projected median 76 to 73; 90+ count 14 to 5. No other positions, salary data, depth charts, saves, DLLs or installer payloads changed. Player-level before/after evidence: Rosters/Working Data/QBRerateTrial.

Evidence: https://www.nfl.com/news/nfl-qb-rankings-index-week-15-2026-nfl-season and https://www.nfl.com/news/ranking-all-63-starting-quarterbacks-from-the-2025-nfl-season . Next: verify displayed and saved QB ratings at fresh franchise creation and Week 1, then keep all salary settings fixed for a matched offseason. Do not treat five as a hard quota or proof of improved cap balance.

### Awareness consumers: known versus unverified

PLAY.PAWR is separate from stored PLAY.POVR and PTEN. The decoded stock PORC QB row has Awareness weight 3.0 vs Throw Accuracy 4.0 and Throw Power 3.5; these are native table coefficients, not assumed sim coefficients. The project's separate legacy Overall estimator contributes about 4 projected QB Overall per 10 PAWR before rounding. Replaying the decoded tendency classifier with only PAWR set to 0, 20, 40, 60, 80, and 99 yielded no label changes across all 2,381 active player rows (108 QB). This verifies no observed tendency classification effect in that replay, not that all played-game behavior is independent.

Continuation of Engine and simulation findings: paired Reg and Post checkpoints in Run-20261218-104021-9377 for 2026, 2027, 2028, 2030, 2035, 2040, 2045, 2050, 2055. Require same PGID, POID, name and team, a unique eligible season PSOF row and >=200 attempts. N=314 player-seasons. Confirmed PSOF saat=attempts, sacm=completions and sain=INT. Within-season Awareness/completion correlation .44-.82; partial correlation after linear adjustment for THA, THP, ACC and SPD +.32 to +.81, positive all nine seasons. Awareness/INT rate partial was negative in eight of nine (one near zero and positive). This is not causation or proof of a direct sim read: derived Overall, playcalling, cast and selection/identity stability remain potential confounds. No direct CPU decision branch, human-controlled effect, pass error, or simulated stat coefficient was isolated.

To isolate: use two copies of a test save and vary only one QB's PAWR (for example 50 vs 90), retaining the same PTHA, PTHP, movement, teammates, playbook, opposition, sliders and stored POVR; verify in the saves whether the engine overwrote POVR. Compare replicated CPU-played matchups (target choice, time to throw, sacks, scrambles), controlled human-played throws as a separate path, and replicated quick sims (attempts, completion and INT rates). Do not compare one box score to infer code. If the game refreshes POVR, mark the direct vs Overall-mediated effect as unresolved until tested. External Madden 05 era strategy guide is qualitative: https://www.ogxbox.co.uk/media/com_eshop/attachments/Madden_NFL_2005_Strategy_Guide_Book.pdf#page=126 .

#### Baker Mayfield 50/70/90 quick-sim fixture

SimTest.fra regular-season Week 1 is the common starting save. Baker Mayfield (TB, QB1, PGID 306, POID 1504) holds stored 87 Overall, 87 accuracy, 94 power, speed 72 and acceleration 65. The three generated test copies differ only in his PLAY.PAWR plus required PLAY checksum; independent readable records and every other table agree. Seed and branch receipts are in Rosters/Working Data/AwarenessQuickSim/AWR-Fixture.json. Use prepare_awareness_quick_sim.py SimTest for dry verification or --apply to write the fixture set once. The same generator can prepare stratified Throw Power or Throw Accuracy arms separately, but those are not part of this test.

Run two rounds of Sim Season, reversing order in round 2 and reloading each unchanged Week 1 seed. Stop after 272 regular-season games and before playoffs. Check actual attempts, completions, INTs, sacks, yards per attempt, QB identity, role/injury, stored Overall, and identical regular-season score vectors within each arm before treating repeats as independent. If repeats are identical, use another common base state rather than counting deterministic duplicates.

Static trace lead: the earlier verified schedule batch at VA 0x745570 calls the per-match wrapper at 0x7454D0, then 0x7450C0 and 0x707C60. The archived game .data callback table supplies 0x7775D0 for the matchup branch; verify the active pointer live before tracing. PAWR/PTHA/PTHP tags also appear together in a batch setup field list, but that is not evidence of their use in a pass-outcome calculation. Separate game initialization, QB/depth read, roll inputs and stat output before claiming direct effects. No tracing DLL or live game component was installed.

#### Awareness six-run outcome

Six complete 272-game regular seasons from the same matchup grid (ignore mutable per-week game slot ordering). The two runs at each level had differing final scores in 272/272 (50), 271/272 (70), and 271/272 (90) games, so no repeat was a duplicate. Mayfield was still TB QB1 with no current injury row at each endpoint and throw power remained 94. This does not verify he had no midseason injury.

| Start PAWR | Completion % (R1, R2, pooled) | INT / 100 attempts (pooled) | Yards/attempt (pooled) | End OVR R1/R2 | End PAWR R1/R2 | End THA R1/R2 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 50 | 54.0 / 50.0 / 51.9 | 6.01 | 5.58 | 79 / 73 | 57 / 50 | 87 / 81 |
| 70 | 57.3 / 59.5 / 58.4 | 4.06 | 6.29 | 87 / 88 | 70 / 74 | 87 / 89 |
| 90 | 60.5 / 60.2 / 60.4 | 4.20 | 6.28 | 96 / 94 | 94 / 92 | 88 / 87 |

Pooled attempts/completions/INT by arm: 1098/570/66, 960/561/39, 1120/676/47. Completion rate rose in both rounds. Both higher arms beat 50 on INT rate in both rounds, but 70 vs 90 reversed between rounds and pooled yards/attempt were alike. This estimates the effect of starting PAWR on a season with progression, not an isolated per-play coefficient. Two repeats per arm and one QB do not establish a production curve or a hard threshold. Fix initial POVR for short causal probes, initialize derived POVR for production roster edits, and verify where the match routine consumes ratings before using this as calibration. Compare short single-match captures or native consumption, not more full seasons with changing ratings.

#### Baker quick-sim NFL calibration

Established-QB default: weight current/prior/second-prior season rates 50/30/20 when current sample is credible; reduce current weight for low attempts or interrupted roles. Prefer league-relative results rather than importing raw 2026 stat levels. NFL.com career rows through Dec 18 show Mayfield 2026 = 191/295, 1972 yards, 7 INT; 2025 = 343/543, 3693 yards, 11 INT; 2024 = 407/570, 4500 yards, 16 INT. Weighted target is 65.60% completion, 2.36 INT/100 attempts, and 6.96 yards/attempt. Current NFL league context from 32 official team rows: 8707/13649, 98140 yards, 311 INT (63.79%, 7.19 Y/A, 2.28 INT/100). This is a current snapshot comparator, not a separate league-normalization for each historical season.

Madden arm-specific league completion rates 56.70/56.61/56.02%, Baker 51.91/58.44/60.36%; differences -4.79/+1.82/+4.34 points. Baker's INT rates differ from his Madden league by +1.94/-0.04/+0.18 per 100 attempts; his NFL relative reference is approximately +0.08. Low-to-mid 70s is a working range for this QB only; leave installed PAWR 74 unchanged. It is not an exact inverse fit, not a recommendation to fix league sim rates through roster, and not a shared curve for other QBs. Both low-AWR saves ended with Mayfield QB1 and 94%/99% of Tampa attempts. NFL evidence: https://www.nfl.com/players/baker-mayfield/stats/career and https://www.nfl.com/stats/team-stats/offense/passing/2026/reg/all .

#### Single-week Awareness gate

All three completed the same TB at CIN matchup, with one PPGA for Mayfield, still QB1. PAWR stayed at 50/70/90 respectively; stored POVR 87, THA 87, THP 94, movement and tendency did not change in any branch. AWR50: 23/44, 242 yards, 2 TD, 2 INT, 2 sacks (TB lost 21-35); AWR70: 21/29, 292 yards, 2 TD, 0 INT, 2 sacks (TB won 24-17); AWR90: 15/28, 110 yards, 1 TD, 1 INT, 4 sacks (TB won 27-20). Four-frame outcome measures (playing time, morale and streak/progression bookkeeping) are not treated as pregamed rating differences. The three different games are not a dose-response estimate; the gate only verifies player rating fields remained stable through a single simulated game and its save. Use this fixture for an observation-only trace of the matchup path; player-field reads need classification as initialization vs actual outcome use. No roster changes.

#### League-wide QB trait quick-sim outcome

Seed `4_QBTraits.fra` derived from `SimTest.fra`, with eight control teams and four per high/low treatment for PAWR, PTHP and PTHA. All 87 rostered QBs took their team's QB1 baseline ratings, stored POVR and PTEN before the one-trait treatment; within-team initial ratings match so backup substitution does not discard the treatment. Speed/acceleration were not independently tested. See `Rosters/Working Data/AwarenessQuickSim/LeagueQBTraits.json` for IDs and initial values.

`4_QBTraits1.fra` through `4_QBTraits3.fra` each completed the same 272 regular-season matchups and no played postseason game. Final scores differed in 271-272 matchups per pair of runs. Read year-zero PSOF for seed QB IDs (no identity or team changes), aggregate all edited QBs within team, and average team-season rates equally within each arm. Primary share averaged 79.3% overall (67.3% in low accuracy). Sensitivity including unedited QB replacements, including 180 Cooper Rush attempts in run 1, preserved the main conclusions. Exclude non-QB pass attempts and keep sacks per 100 dropbacks, not per 100 attempts.

| Trait | Mean starting high / low | Completion % high / low | INT / 100 high / low | Yards per attempt high / low | Sacks / 100 dropbacks high / low |
| --- | --- | --- | --- | --- | --- |
| Throw Accuracy | 98.50 / 73.75 | 60.68 / 52.26 | 3.48 / 4.55 | 6.61 / 5.29 | 8.55 / 8.61 |
| Awareness | 92.25 / 60.50 | 59.21 / 54.91 | 3.65 / 3.93 | 6.31 / 5.69 | 7.46 / 8.94 |
| Throw Power | 98.00 / 79.75 | 57.81 / 57.57 | 4.10 / 3.64 | 6.33 / 5.75 | 8.26 / 8.64 |
| Control | unchanged | 56.66 | 3.86 | 5.89 | 8.75 |

Accuracy led on completion rate, INT rate and Y/A in all three runs and all four OVR blocks. Awareness led on completions, Y/A and lower sacks in each run, but completion gains were much smaller in the two upper OVR blocks and INT results were mixed by block. Power led on Y/A by +0.50 to +0.63 across runs, with no consistent completion gain for edited QBs; higher INTs may be team-context or play-mix effects. Teams remained in their assigned arms across repeats, so repeats address sim variance, not residual team effects. End OVR diverged and roles changed: these are season outcomes, not direct per-play coefficients. For tuning, prioritize accuracy for completion and interception targets, use awareness as a secondary lever, and keep power anchored to arm strength. If a quantitative calibration is needed, swap high/low assignments within the same teams from Week 1 so each team serves as its own comparison. No installed roster or mod changes made by this analysis.


#### Rank-based QB rerate: paired season validation

Compared `SimTest_1.fra` and `SimTest_2.fra` (Week 1 seed `SimTest`) with `5_QBRank_1.fra` and `5_QBRank_2.fra` (same seed plus 28 QB edits; receipt `Rosters/Working Data/AwarenessQuickSim/QBRank-Preview.json`). Shelf roster not changed. All four completed the same 272 regular-season matchups by week/home/away before any postseason games. Every pair had 270-272 different final scores. Full-season effect includes lineup, progression and stochastic differences.

The NFL reference is a weighted 2026 snapshot/2025/2024 within-season midrank by comparable workloads, not a raw target; season weights 50/30/20 before discounting low attempts. 100-199 attempts were ranked separately in the source. No direct matching of raw NFL and Madden passing numbers. Madden ranks use all rostered QBs with at least 200 attempts each run, with larger sample cutoffs applied to the matched evaluation as sensitivity. Analyze ranks with the actual number qualified and throw totals; quartile counts alone are mechanical unless tracking which players cross the line.

| Result | Control 1 | Control 2 | Candidate 1 | Candidate 2 |
| --- | ---: | ---: | ---: | ---: |
| QBs with 200+ attempts | 35 | 36 | 37 | 34 |
| QBs with 100-199 attempts | 4 | 3 | 6 | 6 |
| League QB completion % (diagnostic) | 56.05 | 57.12 | 56.45 | 55.87 |
| Mean absolute completion rank gap to NFL | 28.8 | 25.8 | 19.6 | 21.1 |
| Mean absolute lower-INT rank gap to NFL | 31.7 | 27.4 | 24.1 | 31.8 |
| Mean absolute Y/A rank gap to NFL | 27.3 | 22.7 | 26.1 | 20.6 |

Rank gaps are percentile points over the same 21 qualified NFL-matched QBs in all four runs, 18 edited. Completion rank gaps at 300+ attempts (15 QBs) were 27.3/25.9 versus 18.4/22.8, and at 350+ (10 QBs) 22.3/28.5 versus 18.2/23.0. Completion improved at each cutoff; INT and Y/A were not consistent enough to justify blanket adjustments. Goff completion percentile 61/88 to 91/99 versus NFL benchmark 91; Stroud and Lawrence looked less inflated, while Daniels still ranked low for completions. Nix is a Y/A outlier, which is not by itself evidence to lower THP. Cousins led Minnesota attempts all four times. Penix led Atlanta in one control and both candidates, so possible baseline churn, not a demonstrated candidate-only flip.

Retain Accuracy adjustments as a candidate for player-specific review rather than treating the four runs as production proof. AWR and THP should not be globally reset from these results. Engine-wide volume, rate levels and dispersion are separate tuning targets. No game files, contracts, salaries, or staging were changed.


See [Overall formula reference](Overall%20Formula.md) for the 21 position calculations, native PORC coefficients, and December 19 stock versus test-build checks.

### Specialist quick-sim traits (K/P) — December 19, 2026

`6_KPTraits.fra` is a matched Week 1 branch of `SimTest.fra`. Each position independently has 8 unchanged controls and 4 players per low/high arm for PKAC, PKPR and PAWR; assignment is stratified by starting OVR, prior traits, team and opponent strength. Each changed row has one trait changed and project-estimated POVR recomputed. No other tables changed. Three trials complete the same 272 regular-season matchups before playoffs; 271–272 final scores differ per pair. Two unchanged SimTest outcomes provide same-player baselines. All 64 specialists retained team and position. Receipt: `Rosters/Working Data/AwarenessQuickSim/SpecialistTraits.json`.

**Kickers:** Three trial seasons pooled, primary player only. FG by distance from BKIC/PSKI.

| Trait | Starting low/high | FG attempts low/high | FG% low/high | 1–29 yd FG% low/high | 30–39 | 40–49 | 50+ | PAT% low/high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Accuracy | 72/98 | 481/465 | 62.37/83.66 | 80.83/85.94 | 78.23/87.92 | 53.54/84.68 | 22.99/67.19 | 98.39/99.14 |
| Power | 78/99 | 431/458 | 71.23/78.60 | 86.00/87.39 | 90.00/83.70 | 59.09/79.03 | 38.60/56.25 | 99.42/98.79 |
| Awareness | 50/95 | 458/403 | 73.36/74.94 | 86.87/90.12 | 85.82/81.89 | 69.66/73.44 | 42.50/46.27 | 99.01/99.03 |
| Control | unchanged | 870 | 76.67 | 85.57 | 88.28 | 75.00 | 48.37 | 98.82 |

High accuracy beats low overall and 50+ in all three runs; power beats low overall and at 40+ in all three. Longest FG is 56 for every pooled arm including low power, so this trial does not establish a power-dependent maximum legal range. Awareness FG effect reverses in one repeat; no reliable independent effect. Almost all FG attempts remain with the assigned kicker (99.37–100% mean per arm). Kickoffs may be handled by the punter; do not infer kickoff distance or touchbacks from the kicker's assigned traits without verifying actual role.

**Punters:** primary player only. Pooled counts and net/gross YPA from signed game stat reads.

| Trait | Starting low/high | Punts low/high | Gross yards low/high | Net yards low/high | Inside 20 % low/high | Touchback % low/high |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy | 72/98 | 1138/1116 | 42.88/43.98 | 33.19/34.32 | 33.04/33.33 | 10.98/13.80 |
| Power | 78/99 | 1001/1146 | 42.54/44.31 | 32.58/34.87 | 31.57/33.77 | 10.99/14.05 |
| Awareness | 50/95 | 1154/1089 | 43.13/43.67 | 33.97/34.58 | 32.41/33.61 | 12.91/11.75 |
| Control | unchanged | 2242 | 43.25 | 34.14 | 33.32 | 12.36 |

Power and accuracy improve gross/net in every repeat. Awareness shows small gross improvement but mixed net and placement, not sufficient for a strong placement adjustment. High accuracy does not consistently improve pinning inside 20 and increases touchbacks in these trials; field position and opportunity need control before inferring directional punt accuracy. Jake Bailey (low power) took 30.3% of his team's punts in one run; team-wide aggregate sensitivity also preserves power and accuracy direction. Prior same-team baselines support both (equal-weight team-season net change: accuracy +0.90 high / -0.73 low; power +0.92 high / -1.31 low).

Stat decoding: BKIC.gpny is stored as 12-bit signed net punt yards. Examples Jason Sanders -10 (raw 4086; trial 3), Ryan Rehkow -14 (raw 4082; baseline 2). Decode before summing; PSKI.spny then agrees exactly with every game total across all five runs. Do not misclassify the unsigned read as an in-game overflow. Other total fields reconcile too.

Progression: low PKAC started 72 and finished mean 79.0 (K) and 79.2 (P); high PKAC started 98 and ended 98.2/98.6. PKPR stayed at starting levels. AWR50/95 retained separation. This reveals a possible strong in-season accuracy normalization that deserves a progression-specific test, not a direct per-play coefficient. For rating calibration use distance-adjusted FG quality for K PKAC, distance/strength evidence for P PKPR, and placement plus net relative to field position for P PKAC. Keep awareness conservative; do not set it to achieve an arbitrary OVR. The observed effects include progression, OVR, team context, and lineup selection. Preserve independently evidenced traits and use rank-based NFL comparisons, not raw stat equivalence. The salary tables, live roster and installer remain unchanged.

### Historical quick-sim trait screening — both 30-year careers (December 19, 2026)

Matched pre-season ratings from each Reg checkpoint to regular-season BOFF/BDEF/BOLN/BKIC/BKPR game rows in the corresponding Post checkpoint. Matched identity (PGID, POID, names, age, team and position) for 100,825 of 101,301 opening club player-seasons across both careers: 60 seasons, 16,320 completed regular-season games (272 per year), 85,052 matched player-seasons with a recorded event. Excluded playoffs by SEWT and used opening ratings rather than post-progression ratings. The runs predate the new roster and salary configurations; this is a gameplay-trait study, not a new financial audit.

Each of the 20 base ratings plus stored OVR, height, weight and tendency was screened for 21 positions. Outcomes were normalized using within-run/year/position percentile ranks and residualized for opening age, depth, team offense/defense and opponents' average ratings. Opening injury rows were excluded. Require reasonable opportunity (e.g. QB 200+ attempts, HB 80+ carries, WR 25+ receptions, K 15+ attempts, P 30+ punts; defense/line 8+ weeks with a recorded event, not a snap-based filter). Separate reports for each run and 2026–2035 vs 2040–2055 check consistency. Correlations are adjusted rank associations, not isolation of one attribute, per-rating-point effects or independent causal coefficients.

| Position/metric | Attribute | N pooled | Pooled r | Run 1 / Run 2 |
| --- | --- | ---: | ---: | --- |
| QB completion% | PTHA | 2039 | +0.43 | +0.43 / +0.43 |
| QB sack rate | PAWR | 2039 | -0.37 | -0.33 / -0.41 |
| QB rush attempts | PACC | 2039 | +0.48 | +0.49 / +0.48 |
| HB yards/carry | PACC | 3406 | +0.45 | +0.51 / +0.38 |
| HB fumbles/touch | PCAR | 3406 | -0.26 | -0.24 / -0.28 |
| HB broken tackles | PBTK | 3406 | +0.37 | +0.37 / +0.36 |
| FB yards/carry | PAGI | 1194 | +0.42 | +0.28 / +0.55 |
| WR drop rate | PCTH | 6192 | -0.36 | -0.38 / -0.35 |
| WR yards after catch/reception | PAWR | 6192 | +0.54 | +0.51 / +0.56 |
| WR yards after catch/reception | PACC | 6192 | +0.24 | +0.22 / +0.25 |
| TE receiving yards | PSPD | 1758 | +0.57 | +0.57 / +0.58 |
| TE yards after catch/reception | PAWR | 1758 | +0.52 | +0.48 / +0.55 |
| LT pancakes | PRBK | 1903 | +0.25 | +0.23 / +0.27 |
| C pancakes | PRBK | 1864 | +0.29 | +0.28 / +0.30 |
| LE sacks | PSTR | 2256 | +0.49 | +0.49 / +0.50 |
| RE sacks | PSTR | 1969 | +0.47 | +0.44 / +0.50 |
| DT sacks | PSTR | 3959 | +0.32 | +0.33 / +0.31 |
| DT tackles | PTAK | 3959 | +0.46 | +0.45 / +0.48 |
| LOLB tackles | PTAK | 2486 | +0.47 | +0.47 / +0.47 |
| MLB tackles | PTAK | 2685 | +0.39 | +0.39 / +0.39 |
| ROLB tackles | PTAK | 2988 | +0.59 | +0.58 / +0.60 |
| CB passes defended | PSPD | 5742 | +0.54 | +0.56 / +0.53 |
| FS interceptions | PSPD | 2653 | +0.34 | +0.34 / +0.35 |
| SS passes defended | PSPD | 3148 | +0.56 | +0.56 / +0.56 |
| K FG% | PKAC | 1894 | +0.10 | +0.13 / +0.08 |
| P gross yards/punt | PKPR | 1881 | +0.33 | +0.27 / +0.38 |

The adjusted rankings corroborate QB accuracy/awareness and specialist power/accuracy experiments, although the narrow natural range attenuates K accuracy effects. WR/TE awareness and YAC, HB acceleration, DL strength, and DB speed are priority mechanisms for rating calibration. OL pass-blocking versus sacks allowed and FB blocking are weak/unresolved with these box-score measures; not evidence of no effect. Negative seemingly unrelated associations can reflect archetype, skill collinearity, usage and scheme. Do not lower measured physical ratings or tune the global engine to fit these correlations. Defensive event counts lack snaps and coverage targets; role selection can influence outcomes. One player may appear in multiple seasons; do not treat all rows as independent experimental subjects.

Validation: sampled 2026/2040/2055 season attempts, completions, rush attempts, receptions and broken tackles agree exactly with game aggregates; signed negative rushing, receiving and YAC totals must decode with their field widths (e.g. raw season rush 16378 = -6, YAC 8191 = -1). No source saves edited. Reproducible script `Database/Research/Rosters/analyze_career_traits.py`; output `Rosters/Working Data/TraitOutcomeStudy/{player_seasons,checkpoints,association}.csv`. The association CSV contains 8,376 position/outcome/attribute/split measurements. This is a screening reference; use matched high/low or crossover tests selectively for counterintuitive relationships before assigning attribute formulas.

### Receiving and rushing opportunity — historical usage (December 19, 2026)

From the two-career TraitOutcomeStudy extract, keep 1,707 of 1,920 team-seasons with 100+ matched completions, receiving totals within 5% of matched completions and 150+ rushing attempts. Mean team share of receptions: WR 70.93%, TE 14.04%, HB 11.94%, FB 2.99%; rushes HB 84.74%, FB 8.35%, QB 4.52%, WR 1.49%, TE 0.87%. Shares use season counts from matched opening-roster players, not actual pass targets or snaps.

| Role | Mean receptions | Mean team reception share | Mean carries (HB only) |
| --- | ---: | ---: | ---: |
| WR1 | 69.8 | 23.3% | — |
| WR2 | 63.1 | 21.1% | — |
| WR3 | 41.3 | 13.7% | — |
| TE1 | 34.6 | 11.4% | — |
| TE2 | 7.3 | 2.4% | — |
| HB1 | 24.6 | 8.1% | 253.9 |
| HB2 | 9.8 | 3.2% | 141.3 |

Among position rooms where the unique opening highest-OVR player and opening depth leader disagree (exclude ties, require nonzero outcomes):

| Metric | Discordant rooms | Highest OVR led | Opening depth leader led |
| --- | ---: | ---: | ---: |
| WR receptions | 352 | 61.1% | 32.7% |
| TE receptions | 120 | 90.0% | 9.2% |
| HB receptions | 224 | 85.3% | 13.8% |
| HB rushing attempts | 228 | 31.6% | 67.1% |

Within opening depth slots 0–2 and 12+ weeks with observed stat events, adjusting ranks for team/opponent strength/event weeks, WR catching correlates +0.37 with team reception share, OVR +0.37 (4,519 cases). TE speed +0.51 and OVR +0.35 (1,367); HB speed +0.34, catching +0.21 and OVR +0.32 (2,946). HB rushing share OVR +0.44 within depth, carrying +0.18. The selection on stat-event weeks is not independent of the outcome. Starting depth charts may change during season, and receptions combine allocation and success. No causal proof that the quick-sim routine uses stored OVR directly; actual route/target/snap counts unavailable. This supports an engine-versus-ratings distinction: don't use distorted ratings to compensate for role allocations; future sim-engine work can address opportunity distribution independently. Read-only analysis, no game changes.

### Offensive-line unit versus rushing and sacks — historical careers

Use the same 60-season player/event extract. Strict sample: 326 team-seasons with all five natural OL positions explicitly first on opening depth chart, no opening injury, and matched starting QB/HB sufficient workload; broad sensitivity: 1,083 team-seasons, using first available natural-position lineman by opening depth (then OVR), one at LT/LG/C/RG/RT. Broad proxy is not a verified actual five-man lineup. Require QB1 200+ attempts, HB1 80+ carries, matched team receiving/completion coverage within 5%, total HB carries 150+ and team attempts 200+. Normalize ranks by run/year; adjust rushing for HB movement, tackle-breaking, awareness, HB share, opposing defense (also QB acceleration for all rushers); sacks for QB awareness, accuracy, acceleration, QB share and opposing defense.

| Five-man average | Team YPC r (strict / proxy) | HB YPC r (strict / proxy) | Sacks/dropback r (strict / proxy) |
| --- | --- | --- | --- |
| Overall | +0.268 / +0.293 | +0.101 / +0.133 | -0.113 / -0.117 |
| Run blocking | +0.263 / +0.305 | +0.146 / +0.182 | -0.027 / -0.100 |
| Pass blocking | +0.232 / +0.215 | +0.027 / +0.082 | -0.079 / -0.092 |
| Awareness | +0.192 / +0.201 | +0.044 / +0.033 | -0.092 / -0.065 |
| Strength | -0.133 / -0.077 | -0.138 / -0.020 | +0.109 / +0.041 |

Unadjusted within-run/year quartiles (broad proxy): bottom vs top average OVR 72.15 vs 81.98, team YPC 3.090 vs 3.376, HB YPC 3.276 vs 3.450, sacks/100 dropbacks 8.455 vs 7.769. Bottom/top average run blocking 79.14 vs 88.67: team YPC 3.055 vs 3.364, HB YPC 3.244 vs 3.467. Average run blocking is a stronger predictor of team rushing than minimum run blocking (+0.305 vs +0.186 proxy). For sacks mean PPBK -0.092 vs min PPBK -0.069. Built-in TROL also correlates +0.318 with team YPC and -0.121 with sack rate; this doesn't establish which field the native sim reads. Correlated traits and season-long lineup changes confound direct interpretation. QB awareness independently predicts lower sack rate in the larger separate QB study. These findings support prioritizing run and pass blocking evidence in OL calibration; do not lower strength just because it is weakly negatively associated with YPC, and do not compensate for the sim engine by inflating ratings. Reproduction: `analyze_career_ol.py` (default strict; --proxy broad).
