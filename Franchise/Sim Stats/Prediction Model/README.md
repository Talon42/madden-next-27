Sim-stat prediction model
=========================

An offline, roster-conditioned, one-season forecast for quick sim. It does
not run Madden, change the native event engine or alter progression. Use it
to identify statistical drift caused by evolving talent and coaching, and
to screen proposed interventions before spending game runs.

Current validated profile
-------------------------
Trial45-53 use the mature sim-stat configuration. Audit v2.8.1 SIM-01-09,
PLY-01-03, PLY-05 receiving usage. Training contains eight complete runs
(SIM-024..031), 120 seasons and 3,840 team-seasons. An additional two
older profile archives (SIM-022/023) are extracted for diagnostic
comparisons only. Trial54 Retry is strictly excluded from all fitting.

Inputs: verified Week 1 Reg save only. Native player attributes, natural
depth-chart roles, opening injuries/durability, roster depth, head-coach
pass/run/aggression/RB1 settings, and the actual opening schedule's
opponent strengths. No Post stats, actual games played, season-end role,
prior team IDs as predictors, season year, or future progression. The
same native sim profile is assumed for each predicted season.

Outputs: expected team and league season totals/rates and counts above
individual milestones. First estimate plays/game and pass/run split,
then opportunity-weighted completion, yardage, turnover and pressure rates,
scoring, downs and kicks. Individual milestone headcounts are separately
estimated from each room, coaching and opponent context; these are expected
counts, not simulated identities. League rates use their corresponding
predicted native opportunity denominator. Pass plays plus rush attempts
equal plays; sacks are part of dropbacks; attempts exclude sacks;
interceptions cannot exceed incompletions; net punt yards cannot exceed
gross; WR1500 cannot exceed WR1000. No hard cap/spending targets or NFL
audit targets affect fitting. Backup availability is inferred from the
opening roster, not secretly supplied from the season being predicted.

Method: standardized ridge regression with either football-specific feature
families or broad opening features. For each outcome, an inner whole-run
cross-validation chooses a conservative shrinkage candidate or a historical
average. No held-out run contributes to candidate selection or coefficients.
Outer evaluation has 120 whole-run-held-out seasons and a 75-season,
expanding-window chronological test (first three mature runs warm-up).
Compare to the training seasons' historical-average league outcome. Positive
skill is lower MAE, not an audit pass. See Validation.md for all results,
holdout method, Trial54 prospective checks and target bands.

Use
---
From Madden Mods root, Windows PowerShell, Python 3 with NumPy and the
existing Rosters/db_reader.py; no additional package install.

    $env:OPENBLAS_NUM_THREADS='1'
    python -B "Franchise/Sim Stats/Prediction Model/model.py" --backtest

First invocation extracts all 150 seasons from verified archive cohorts.
The cache is reused while run pins and journal checkpoint hashes match;
use extract.py --rebuild to re-hash actual saves and regenerate it.
Backtests.json records every held-out season, model/baseline prediction,
audit bands, MAE, bias, p90 absolute error, team scores and model selection.
Outputs stay in Sim Stats/Build Output/PredictionModel, not the game.

    python -B "Franchise/Sim Stats/Prediction Model/model.py" --predict "F:/Madden 05/FranchiseSim/Run-20261223-133000-Trial53/Reg2040.fra"

This produces Prediction.json with team/league estimates, historical
p90 absolute prediction errors from chronological tests, and the exact
selected estimators. Add --coach-pass-delta 2 to compare a +2-point uniform
pass preference scenario with the same roster/schedule control, clipped
to observed 50-65 support, recomputing league and scheduled-opponent
coach values. --coach-aggression-delta and --rb-share-delta work similarly.
Clipping and actual average shifts are reported. These are conditional
associations, not causal guarantees. Out-of-profile or larger global
native changes are not valid inputs to this fitted forecast.

    python -B "Franchise/Sim Stats/Prediction Model/lever_screen.py"
    python -B "Franchise/Sim Stats/Prediction Model/validate_retry.py" --through 2032

The first command uses the prediction's control forecast to screen a few
native mechanical levers. The second freezes current model predictions
from Retry Week 1 openings before decoding verified corresponding Posts;
no Trial54 rows are added to training. Increase --through only for
verified completed pairs. Never use partial games or a live .fra.

Native lever identifiability
----------------------------
SIM-022 pre-adaptive, SIM-023 adaptive Test6, SIM-024..031 mature. Their
runtime pins are recorded and checked. Trial44 -> Trial45 changed
conditional INT offset 0->2, red-zone completion penalty 8->5,
failed-completion PD bonus 100->96, ordinary fourth-down intercept85->81,
QB rush selector10->11 simultaneously, with injury/roster changes.
The five numeric variables have only one independent cross-profile
contrast (centered design rank 1/5). The current eight training runs have
no variation in any of those global levers (rank 0). Thus no fitted
per-lever causal coefficient is identified. Progression and roster
variation is informative but is not a randomized sim-engine intervention.

Current known constants: base completion additive 52, clean pocket225
(pressures chosen by a 256-way comparison), ordinary rush shared-path
half-yard bonus from terminal draw parity, clock center6/draw limit11.
Mechanical tests can establish the gate's raw step, clipping bounds,
conditional event probabilities and the exact native assignment draw
under a fixed roster; cannot estimate changes in opportunity frequency,
other branches, clock, scoring, substitutions or career development
without a controlled game run. See Technical Guide.md and native patch
tests; lever_screen.py produces explicit directional calculations and
isolates historical finite-difference priors from learned model output.

Recommended next independent game experiments (not implemented)
--------------------------------------------------------------
1. Late YPC is the highest priority. In the old identical-opening
   matched tests, half-yard YPC 4.402/4.310 vs ordinary full-yard
   4.872/4.889. That is about +1.05 YPC per added shared-path yard,
   not a guaranteed modern slope. Screen +0.25 and +0.50 yard;
   replay two independent seasons per arm from the same mature roster.
   Guard RB1k count, rush/pass share, PPG, total plays and QB rushing.
2. If mature sacks are still low, clean-pocket225->224 lowers the raw
   clean probability by 1/256 = .391 points before clipping. Legacy
   observed sack slopes ~0.25-.38 points/tick are confounded by other
   tweaks. Test only that operand, measure sacks, YPA, QB stats and
   positional squeeze; no assumed causal range.
3. Coach pass share: native documented +25 slider crossover yielded
   +23 actual pass-share points. Our bounded fitted +2 example is
   independently observable in roster data, but still needs paired
   modern validation and WR/HB/TE usage guardrails.
4. INT offset1/3 only if persistent target miss: +/-1 conditional
   tick is 1/256 changes in the failure branch, not total INT%; at
   65% completions approximately +/-0.137 total percentage points
   before clipping. Verify PD, drops, scoring and 5 INT leaders.
5. Preserve passing, clock and down attempts unless sustained drift.
   Pace 6/11 yields mean +1 sec in ordinary nonclipped branch;
   fourth baseline intercept81 yields 68/55/42/29/16/3% at 1-6 yd
   before coach adjustment. The branch math is exact, but seasonwide
   frequency of such events is not. Test one bounded lever only if a
   later roster-conditioned forecast justifies it.

For each paired candidate, use at least two exact saved opening cohorts
(early and mature); at least two independent simulations per arm where
feasible, same archive/profile for control and variant, freeze all other
native and draft/progression/salary settings, log complete hashes and
save Reg/Post. Estimate paired differences and error bars, add measured
counterfactuals before learning new lever slopes, and validate against a
held-out opener. No native source, game, installer or audit-target changes
are part of this project.

Maintenance
-----------
extract.py: verified archive read/cache and feature/outcome builder.
model.py: maintained fit, grouped backtest, single-season prediction and
  conditional coach scenario. Future career model can call predict()
  after constructing the same opening feature dictionary from its
  generated roster, coach state, schedule and opening availability.
validate_retry.py: maintained independent prospective audit of Trial54
  (explicit hash guard and unchanged training archive list).
lever_screen.py: maintained arithmetic/directional screen; no native edits.
report.py: generates compact Validation.md from backtest/holdout results.
Tests: live extraction reproduces every SIM/PLY audit metric in Trial53;
  forecast outputs have structural constraints and held-out validation.
Feature assumptions remain approximate: actual season-end injuries, in-season
trades, workload identity, coaches changing midyear, detailed game state,
stochastic breakout tails and long-run feedback not simulated. Do not
promote this to a 15-year joint sim/progression model until independent
one-season and controlled lever response validation justify it.

