# Replacement Progression - Technical Reference (developer detail)

Historical Trial53 technical reference (not the current staged runtime): It retains Trial51 tuning with annual technical aging and seasonal kick-power writeback corrected. See the final Trial53 section for verified live parity and Experiment History for installation hashes. Trial47 below is historical.
Historical Trial47 runtime SHA-256: 44facceeed7868be973988be1bce95db761b6656c9fedc4283494ba250532650.
Exact x86/x64 parity: 8,640 vectors, Trial47 digest 907e31c465ee52c2, older digests unchanged. Candidate82 comparison matched 208,498 Book and 103,754 Age vectors. Full runtime regression suite passed; fresh long-run validation was pending at that stage.
Previous Trial43 runtime SHA-256: 20536A1881121538234DC1EDFB82FC391D6D68BA8FE3690B438FA9751A5C8C18
Trial45 combined runtime SHA256: 5981ff370cb8108202d01609f6159567d71ad955c91548c8f651f604da6249dd; prior presentation-only extension runtime 234430f3bcb5feddc8029218fb869b9d175cfeb831f5ab1abfb303335007839c (Trial45 baseline). Source verification below.
Scope: the NEW progression and aging engine, not the old PP/PLLO/PWRA/PYRA
tables. This reference retains historical formula and trial sections. Consult Replacement Tuning Guide.md and the latest Trial53 section for current values and behavior. It is a reference, not an input file. Editing this document does not change
the game. This revision rebalances positive skill shares and position-player learning; prior reliability fixes include checkpoint,
save recovery, cap accounting and deterministic random-stream behavior.
8,640 x86/x64 math vectors pass (Trial45 digest 58887cd2eedf71bd; Trials44/43/41 and earlier digests unchanged). Direct native replay exactly matches independent Trial44 rate-scaled reference on all 50,332 SIM-023 archived position-player states. Offline
forecasts complete; this candidate requires a new long live validation. Prior replacement runs completed.

## How development works (plain English)

A player has an individual learning tendency that evolves throughout his
career, not a predetermined potential ceiling. Two identical rookies can
develop in very different ways. Practice lets backups improve. Playing
opportunities help, and exceptional game performance can add a small
skill bonus. Athletic abilities decline separately with age while football
knowledge and technique can still improve. Good statistics do not guarantee
permanent rating gains, and elite skill growth gets progressively harder.

## Save compatibility and recovery (test build)

- Start a fresh franchise with player progression enabled. Restart Madden
  before starting a separate new test franchise; do not load legacy native
  or earlier NPRT001 experimental saves into the corrected runtime.
- Active save: MaddenNext27/Saves/Saved/Name.fra.
- Progression state: MaddenNext27/Saves/Progression/Name.fra.progression
  (NPRT002). Recovery pair: Name.fra.bak and Name.fra.progression.bak
  in that same Progression folder. Temporary publication and legacy
  backups also stay there; only the native .fra lives in Saved.
- In-game Save As (including overwrite) publishes the active development
  history, not the overwritten destination's history. Verified filesystem
  renames carry the old name's state and matching recovery files.
  Identical native bytes with competing states require an explicit rename
  notification; ambiguous cases fail closed rather than rerolling.
- Launch and file-name-change reconciliation removes orphaned generated
  files when the corresponding native .fra is deleted. It never deletes
  native franchises or unrelated files. A unique hash-matched rename is
  resolved first, before cleanup. Old valid colocated NPRT002 pairs migrate.
- Every overwrite preserves the preceding valid pair for recovery during
  publication. After successful Save As, backup lineage follows the source
  franchise or is cleared if no verified source generation exists.
- Copy both the native .fra and its .fra.progression when moving franchises
  between computers. The simulator requires the matching companion at the
  Training Camp seed and every checkpoint. Archived runs keep their
  companions in a Progression subfolder within each run.
- Missing, mismatched or ambiguous current state with no verified matching
  recovery is rejected. Do not test with an irreplaceable franchise.
  Native legacy saves cannot be converted automatically.



## 1. Quick reference: what to adjust first

All core controls are in Source/ReplacementModel.h, relative to this mod
folder. The routine name and exact existing expression identify each edit.
For offline projections, the selected shared C++ case is runtimePrime43 in
Replacement Engine/refine_final.py.

Lever                     Current value          Increase means
------------------------- ---------------------- -----------------------------
Career learning            24                    More skill growth everywhere
Learning variability       2.2                   Wider career outcomes
Average learning bias      -0.75                 More typical-player learning
Yearly random shock        1.0 SD                More year-to-year surprises
Career persistence         0.72                  More sustained high/low growth
QB learning floor          0.45                  Fewer stalled QB careers
Early-career pace          0.76 x position tau    Growth lasts longer
Rookie allocation          65% of normal year 1  More immediate rookie growth
Late-bloom opportunity     +0.035                More growth in pro years 4-7
Age learning penalty       0.13 after age 27     Faster decline in learning
Elite taper exponent       14                    LESS braking near elite OVR
Elite anticipation         0.055                 MORE braking before gains
Attribute headroom         14                    MORE braking near skill 99
Preseason practice         35%                   More growth before Week 1
Regular practice           15% per window        More growth without snaps
Game opportunity budget    40% total             More starter/backup separation
Proxy game credit          50% starter only      More OL/DL/LB/DB starter credit
Non-QB performance goal    1.90 / 0.95 proxy     Fewer exceptional +1 bonuses
QB performance divisor     2.0                   Smaller QB accuracy changes
Annual physical wear       1.15                  Faster physical deterioration

Important secondary effects:
  Learning budget: higher risks early elite inflation.
  Practice workload: higher can create too much backup depth.
  Game workload: higher can widen starter/reserve disparities.
  Variability: higher creates both more stars and more stalled careers.
  Elite exponent: higher weakens the brake and may inflate the 95+ band.
  Conditioning: higher can compress stamina differences.
  Wear: higher can shorten careers and thin veteran depth.
  Performance threshold: higher reduces the number of exceptional bonuses.


Use these controls separately from draft-class ratings, salaries and Quick
Sim. The earlier offline candidate was selected against RAT-02/03/04/05/07
and PRG-01/02/03/03b; do not infer approval from the projections alone.

Trial 41: previous live checkpoint selected calibration 41. The base Trial25 curve is preserved, with the additional adjustments below.
Negative raw learning x3.5 through service 7; positive early brake up to
22% at service 0-2; service 3-8 positive raw learning ramps from x1 at
86 OVR to x3.8 at 91. WR/LT/LE/FS/P floor x1.35; TE/CB cap x1.35;
QB/C/MLB/ROLB/SS/K cap x1; 95+ cap x1.7. Native grade, elite taper,
aging and annual storage layout remain unchanged.

Trial41 additional gains are in BookGrade(): prime position multipliers 0.82-1.24 (see quick tuning guide), outside prime half difference from 1.0. Non-QB negative learning through service 7 multiplied by 1+0.65*clamp((85-OVR)/10,0,1). Prime non-QB positive taper adds up to 20% reduction from 90 to 95; service 0-2 adds up to 10% reduction from 78 to 88; all-career non-QB adds up to 40% reduction from 94 to 98. QB unchanged.

Trial43 (J3 position-only) inherits Trial41 and keeps negative allocation, aging, performance scoring, conditioning and K/P exactly unchanged. BookGrade applies J3PositiveScale and J3PositiveAllocation only when raw>0 and pos<19. In order: multiply by the additional position scale, 1-.10*clamp((OVR-85)/10,0,1) for service <=3, TE/CB additional 23%/15% brake across 88-95 OVR, then 1-.12*clamp((OVR-84)/9,0,1) for service <=2; finally apply the existing common taper and stochastic rounded skill allocation. See Quick Tuning Guide for values. Direct archived C++ replay of all 155,996 states from runs SIM-019/020/021 exactly matches the Python candidate and historical controls, with zero K/P differences from Trial41. This is held-input verification, not a live pass.

Trial45 inherits the Trial44 TE upper-rating taper. Trial45LearningScale() modifies ordinary learning before existing headroom and stochastic integer allocation; QB, TE and K/P are unchanged. It adds rating-dependent positive position multipliers, modest positive prime midrange and upper-range differentiation, and stronger negative learning for 75-79 OVR. It leaves the attribute shares, injury/athletic aging, performance scoring, exceptional credit and persistence unchanged. The Quick Tuning Guide lists the exact factors and ranges. The frozen-ledger baselines reconstructed 100,437 SIM-022/023 position-player states; native Trial45 exactly matches its separately rate-scaled formula for all 50,332 SIM-023 states including the candidate DT entry shift. The DT draft recipe was tested independently; it has no extra ordinary-learning position multiplier. These comparisons preserve observed rosters and performances, so the combined candidate still requires a fresh live sim.

Trial46 keeps the Trial45 skill allocations, ordinary/exceptional grades and previously verified calendar. It multiplies positive learning only: QB/HB/WR/TE/LT/LG/RG/RT/C/CB/FS/SS maximum +10/18/6/24/19.2/19.2/19.2/19.2/28/12/13.2/13.2%, full service0-2, half3-4, fade outside OVR65-73 to full, 84-91 to zero. Separately at 95-98 OVR, multiply positive learning by 1 + 5*clamp((OVR-94)/4,0,1), zero extra at99 and for specialists. Same positive soft ceiling and headroom math after both multipliers; no hidden potential or direct overall awards.

Trial46 changes the persistent physical wear mapping only for OL/WR/DE/LB/CB/S (original wear<.80 -> .75x, otherwise1.04x, clamp .35-1.65). This preserves a slow tail of about18% without new random state. Mobility slopes WR/DE .44, LB .40, CB .46, S .42; DE STR .37, LB .30, others base. OL PBK/RBK additional loss = wear * min(3,.45*max(entering age-30,0)), stochastic tags80/81. Existing age callback still handles nine physical attributes. After native annual return, ApplyAnnualBlocking preflights identity, pos/team/age/service and original PBK/RBK; writes only blocking, recomputed OVR/tendency; reads back all four fields and rolls back technical edits on failure. Poisoned annual state must reload last checkpoint, never replay aging. The native retirement caller sees updated OVR after the hook returns. AWR, durability, original retirement and all other positions' aging are unchanged. No new sidecar fields. See the Quick Tuning Guide for current rows.

## 2. How a career develops

There is no fixed potential rating or fixed ceiling for a player. Each player
gets a repeatable but evolving learning tendency. A high tendency can persist
across seasons, but a player can improve, plateau or decline. The hidden state
is deterministic for a saved franchise; it is not a visible Madden rating.

Source: Learning() and Start() in Source/ReplacementModel.h.

- Persistence: z = 0.72 * last year + sqrt(1 - 0.72^2) * new normal draw.
- Learning factor: clamp(-0.75 + 2.2*z + annual normal draw, -0.12, 4.0).
  QB minimum is 0.45. Other positions can have slightly negative learning.
  Increasing the bias toward zero raises average learning; widening the
  multiplier spreads good and bad career outcomes. Bounds are safety limits.
- Career timing: tau = 0.76 * base pace:
    HB:             2.0 (effective 1.520)
    QB, OL, K, P:   3.7 (effective 2.812)
    Other:          2.8 (effective 2.128)
  The fraction for service e is exp(-e/tau) - exp(-(e+1)/tau).
  Rookie year gets 65% of its normal fraction; the deferred 35% is added
  to year two. A larger tau spreads growth across more seasons, not more
  nominal lifetime budget.
- Late bloomers: add 0.035 (3.5% of nominal career pool before modifiers)
  for service 3-6, opening OVR below 85, learning state z > 0.5.
  This is an opportunity, not a guaranteed gain.
- Age: multiply by exp(-0.13 * max(0, age-27)). At 30, about 67.7% of
  the otherwise available learning remains. This is separate from aging.
- Annual learning rate = 24 * career fraction * age factor *
  individual factor * position multiplier. 24 is a raw attribute
  budget scale, NOT an OVR gain or a guarantee of 24 points per career.

## 3. Positional development

The same career formula applies to every position except the pace/floor noted
above. The multiplier adjusts for how much the selected traits contribute to
that position's native OVR formula; it also contains specific balance nudges.
Normal skill shares are defined in Allocation() in Source/ReplacementModel.h. Each row has a total of 100%; identical destinations in unchanged positions retain independent rounding and headroom checks. The separate stat-based bonuses are unaffected.

| Position  | Learning scale | Normal skill allocation           | Athletic decline onset |
| --------- | -------------- | --------------------------------- | ---------------------- |
| QB        | 0.935          | AWR 45%, THA 55%                  | 30                     |
| HB        | 1.600          | AWR 42%, BTK 30%, CAR 20%, CTH 8% | 26                     |
| WR        | 1.081          | AWR 40%, CTH 45%, BTK 10%, CAR 5% | 27                     |
| TE        | 0.961          | AWR 35%, CTH 40%, RBK 25%         | 29                     |
| LT/RT     | 1.014          | AWR 45%, PBK 32%, RBK 23%         | 30                     |
| LG/RG     | 1.077          | AWR 45%, PBK 32%, RBK 23%         | 31                     |
| C         | 1.077          | AWR 35%, PBK 30%, RBK 35%         | 31                     |
| LE/RE     | 1.011          | AWR 45%, TAK 55%                  | 28                     |
| DT        | 0.927          | AWR 45%, TAK 55%                  | 29                     |
| LOLB/ROLB | 0.906          | AWR 45%, TAK 55%                  | 28                     |
| MLB       | 0.455          | AWR 45%, TAK 55%                  | 28                     |
| CB        | 1.357          | AWR 65%, TAK 25%, CTH 10%         | 27                     |
| FS        | 0.927          | AWR 60%, TAK 23%, CTH 17%          | 28                     |
| SS        | 0.871          | AWR 60%, TAK 23%, CTH 17%          | 28                     |
| K         | 0.423          | AWR 35%, KAC 40%, KPW 25%                  | 32                     |
| P         | 0.478          | AWR 20%, KAC 45%, KPW 35%                  | 32                     |

Native trait indices (actual field order):
0 STR, 1 AGI, 2 SPD, 3 ACC, 4 AWR, 5 CTH, 6 CAR, 7 THP, 8 THA,
9 KPW (PKPR), 10 KAC (PKAC), 11 BTK (PBTK), 12 TAK, 13 PBK,
14 RBK, 15 JMP, 16 KR, 17 STA, 18 INJ.

Source for the exact scale is Source/ReplacementFit.inc (last number of
each row in native PPOS order, including the excluded FB slot). Do not
hand-edit the generated coefficient array. The reproducible source is
Tools/export_replacement_fit.py:
    scale = clip(0.39 / OVR_trait_impact, 0.35, 1.6) * position adjustment
    QB=1.2, CB=1.28, MLB=0.6, other=1.0
To tune one position, adjust that position's multiplier in the exporter
and the corresponding offline model, then regenerate the fit. For broader
changes, change the learning pool instead. The base OVR formula is not
changed by either adjustment.

## 4. When development is applied

Checkpoint      Cumulative work (practice plus game participation)
--------------- ---------------------------------------------------
Preseason W3    0.35
Regular W5      0.50 + up to 0.13333 game credit
Regular W11     0.65 + up to 0.26667 game credit across both windows
Regular W18     0.80 + up to 0.40000 total game credit
Playoffs        No additional practice budget; performance only, once
                per player at first supported completed playoff window

Work can reach 1.20 for a heavily used player with full individual credit.
A reserve receiving no game credit receives 0.80. OL and defensive
positions use team-opportunity proxies, so only their natural depth #1
starter gets up to half the game credit. Preseason does not award a bonus
for preseason box scores. The award is cumulative, so a later checkpoint
only applies the difference, not the entire accumulated gain again.

Source: Book() and Evidence::add() in Source/ReplacementModel.h.
Game credit c = min(1, summed game load / 4).
Per-game load = min(1, actual opportunity / position opportunity cap).

Opportunity definitions in Source/ReplacementProgression.cpp, Collect():
  QB 25 pass attempts; HB 12 carries; WR/TE 4 receiving opportunities
  (receptions + drops); OL 25 team passing plays (includes sacks); DL/LB/DB 30 opposing
  passing + rushing plays; K 2 field goal attempts; P 4 punts.
These are workload scaling caps, NOT statistical performance award targets.

## 5. Performance and the elite brake

The grade is quality above expectation for a player's position, opening
OVR, age, experience, depth role, playing opportunity and team/opponent
context. It is not a reward for raw stat volume or a fixed percentile tier.
Per-game quality is standardized, each input clipped to +/-2; the fitted
residual grade is also clipped to +/-2. The window grade is multiplied
by game credit and accumulated.

Stat evidence:
- QB: completion rate, yards/attempt, negative interceptions/attempt.
- HB: yards/carry and negative fumbles/opportunity.
- WR/TE: yards/reception and negative drop rate.
- OL: negative sacks allowed/team passing plays including sacks (proxy, no stat bonus).
- DL/LB/DB: sacks or passes defended per opposing passing play including sacks, and
  tackles for loss per opposing rushing attempt where used; proxy only.
- K/P: workload only, no individual stat bonus.

QB: cumulative score / 2, capped to [-2,+2], stochastically rounded to
THA changes. More positive score improves accuracy, poor play reduces it.
Other eligible positions: cumulative score >= 1.9 (individual positions)
or 0.95 (defensive proxy positions) can earn ONE point of the indicated
skill. The bonus can fall back to zero if subsequent evidence drops.
OL/K/P do not receive statistical awards. Do not tune fitted coefficients
as if they were old PP thresholds; refit from evidence when necessary.

The raw positive learning amount is slowed by the current opening OVR:
    multiplier = 1 - clamp((OVR + 0.055*raw - 50)/50, 0, 1)^14
Ignoring the small raw-amount anticipation term, the multiplier is:
    OVR          70     80     85     90     95     98     99
    Remaining   100%   99.9%  99.3%  95.6%  77.1%  43.5%  24.6%

This is not the probability of getting an award. It is a multiplier on
positive learning. Individual positive skill gains are also multiplied by
min(1, (100 - current trait)/14); at AWR 93 that is 50%. Negative changes
are not tapered. The physical decline and performance mechanisms remain
separate. All ratings are bounded at 0-99 and native OVR/tendency are
recalculated after a checkpoint.

## 6. Conditioning and aging

Source: Start() conditioning and Age() in Source/ReplacementModel.h.
Preseason conditioning:
    min(7, max(0, 80 - STA) * 0.28) * max(0, 1 - service/6)
It helps young, low-stamina players but does not boost already high STA.
E.g. rookie STA 65 -> roughly +4.2, rounded to an integer. The same
player in pro year four (service 3) gets roughly +2.1.

Annual wear: 1.15 * individual wear * min(4, age slope * years past onset).
Individual wear = clamp(1 + 0.22 * career normal draw, 0.45, 1.6).
Age used is after the annual increment; onset age itself has zero loss.

Legacy Trial45 base slopes (Trial46 overrides affected groups above and in Quick Tuning Guide):

Trait                       Onset age                         Slope
--------------------------- --------------------------------- ------
SPD, AGI, ACC, JMP          NFLMobilityOnset[position]         HB 0.42; others 0.32
STR                         30                                0.22
THP                         QB 34; others 32                 0.27
KPW                         K/P 35; others 34                0.32
STA (FA) and INJ            28                                0.17
STA (club players)          30                                0.09*

* Club STA uses its own linear loss, replacing the ordinary wear formula.
  Trial46 adds only the OL PBK/RBK age-execution penalty described above;
  there is no automatic old-age penalty to AWR.
  Increasing onset delays regression; increasing slopes or 1.15 speeds it.

## Worked examples from the shared model

Historical synthetic fixed inputs (runtimeControl, seed 503, no guaranteed career path). Each row
uses the same actual runtime calculations through regular Week 18; the
overall column uses the offline native OVR estimator.

Scenario                     OVR start -> finish    Selected skills
---------------------------- ---------------------- --------------------
22-year-old rookie QB starts     73 -> 74           AWR 75->76; THA 75->76
Same QB sits behind veteran      73 -> 74           AWR 75->75; THA 75->76
24-year-old CB, neutral grade    83 -> 87           AWR 80->87; CTH 80->82
33-year-old HB, strong grade     99 -> 99           SPD 90->90 in season;
                                                   then SPD 88, OVR 98
                                                   after annual aging.

The QB outcomes differ even with identical talent and neutral performance
because practice and participation are separate. This one seed does not
establish average outcomes, and the artificial uniform ratings are not
real-life roster examples. The CB can improve without a box-score bonus;
the older HB can decline after a strong year.


## 7. Tuning workflow

1. Select the audit problem first, using the full OVR bands and season-period
   averages, not one position, one player or Year 15 alone.
2. Select the smallest meaningful control group. Too much early elite talent:
   learning budget, timing or elite taper. One weak/strong position: scale.
   Too few breakouts: late-bloom allowance, variance or evidence bonus.
   Careers too short/long: age onset and physical slopes.
3. For shared runtime experiments, rebuild Tools/Build-OfflineModel.ps1.
   The historical Python-only cases remain reproducible in refine_final.py;
   only mirror edits there if deliberately altering a historical comparison.
   Shared runtime cases call the exact C++ formulas, not a second copy.
   Preserve the same historical donor environments and seeds; the ratings
   model still approximates depth charts, game outcomes and player moves.
   Test the full 30-year projected distribution
   and compare with the named baseline before changing the live build.
4. With Madden closed, rebuild the complete test profile from Madden Mods:
       Gameplay/Build-Test.ps1 -Release -KickoffPersonnelTrial -FullbackUiTrial -FullbackSimTrial -FullbackDraftTrial -MarketDeadlineTrial -ReplacementProgressionTrial
   Use the dedicated test output and verify its hash against the installed
   shared MaddenMods.dll and build receipt. Preserve the predecessor DLL from Build Output/ReplacementProgressionTrial/Predecessor.
   Start a fresh franchise; do not mix saves from different candidate builds.
5. Verify the first checkpoint, save companion and annual rollover, then
   validate with a 15-year simulation; 30 years before franchise release.
   Follow Franchise/Franchise Audit Checklist.md and update the experiment
   history and findings. Do not change approved audit targets to fit a run.

Worked example (hypothetical; NOT applied):
   If every position is developing too quickly, change the Start() rate
   from 24*f to 22*f and rebuild Tools/Build-OfflineModel.ps1. The shared
   runtime projection automatically uses the changed value. This reduces the raw learning allocation by 8.3% before
   taper and rounding. It will not change stat grades, physical decline,
   draft entry ratings or salary rules. Compare all career cohorts and
   rating bands before deciding whether to deploy. Reverting the
   value and rebuilding restores the former tuning; a fresh save is required.

The new runtime uses compiled settings, not a user-editable .ini or
in-game slider. Native tables remain separately documented for rollback.
The replacement candidate's actual live checkpoint/save/load and long-run
behavior still require validation. Do not stage it until those pass.


## TE workload sensitivity screen

Run from the mod root: python -B "Franchise/Player Progression/Replacement Engine/te_workload_screen.py" --run "F:/Madden 05/FranchiseSim/Run-20261222-163314-27458"

Research-only; depends on NumPy, the existing Native Research joint_talent reader/OVR weights and the Trial43 shared OfflineModel.dll from Tools/Build-OfflineModel.ps1. Reads the 15 archived postseason progression sidecars and replays the exact C++ skill logic, then carries counterfactual trait deltas forward while retaining observed roster moves and independent rating changes. Aborts if the unchanged control does not reconstruct every state. Outputs early and late mean role counts, all OVR bands, skill means and exceptional performance awards to stdout. Workload/grade perturbations and positive-learning sensitivity curves are explicit in cases; they do not resimulate playing time or stats and are not live proof. See the franchise experiment history for the verified Trial43 comparison and its limits.

## Modern career transitions and composition prediction

Run from Madden Mods:

    python -B "Franchise/Player Progression/Replacement Engine/career_transition.py" --refresh
    python -B "Franchise/Player Progression/Replacement Engine/career_transition.py" --composition

The first command validates six complete modern archives and creates the
ignored Evidence Data/modern-career-transitions.npz cache (refresh when
archives change). Use --append instead of --refresh to atomically add new
archives to an existing exact-prefix cache without decoding old saves again.
The second runs conditional age/OVR forecasts and
fixed-slot sensitivity across whole-run holdouts. Requires NumPy, the
existing Native Research module and SIM-014 legacy evidence, and the
hash-pinned Trial48 OfflineModel.dll containing RP_AgeCal. Only actual
Post and projected annual aged OVR enter the retention predictors;
current observed incoming players are an exogenous supply assumption.
No native game simulated, contract negotiations or future veteran scores
in the inputs. Disappearance is not a retirement label. PRG-04 age
forecasts are for next-Reg club players who subsequently participate;
midseason entrants are outside the forecast comparison.

Use --modern-market with refine_final.py to select replacement-era
retention/availability coefficients; outputs use refine-modern-* names
rather than overwriting legacy files. Both calibrated club and FA aging
now invoke RP_AgeCal for runtimePrimeNN. Role/market supply/donor
selection and contract proxies remain approximations from older runs.
The 15-year smoke paths with seed991/992 demonstrate that the revised
bridge and selection fit can run; they are not a held-out 15-year
forecast. The full run comparison is in Franchise Experiment History.

## Trial47 composition candidate

Trial47LearningScale adds the selected Candidate82 positive-learning curves; Trial47Mobility/Strength and Age() apply earlier, stronger position-specific losses. No new native callbacks, persistent fields or retirement logic. The existing guarded OL blocking batch writes the more aggressive PBK/RBK values and recomputes OVR/tendency. The current Quick Tuning Guide owns the user-readable values; the Experiment History records exact comparisons. Trial47 is test-only and not an installer promotion.


## Modern whole-career feedback model (SIM-027 calibration)

Run from Madden Mods:
    python -B "Franchise/Player Progression/Replacement Engine/feedback_league.py" --hold 5 --seed 1101 --known-seed --arms 48
    python -B "Franchise/Player Progression/Replacement Engine/feedback_league.py" --hold 4 --seed 1101 --known-seed --arms 47
    python -B "Franchise/Player Progression/Replacement Engine/feedback_league.py" --hold 3 --seed 1101 --known-seed --arms 46

Requires NumPy, career_transition.py's six-run cache (SIM-022 through
SIM-027), all six archived Reg/Post pairs and NPRT002 progression ledgers,
and the hash-pinned Trial48 offline C ABI. Use --library with an absolute
path to a compatible research-only candidate DLL and --arms with its
calibration IDs. The selected holdout archive is excluded from both
market-model fitting and workload/grade donor sampling. It supplies the
opening population, actual incoming rookie supply and roster-room sizes;
these are conditional scenarios, not predictions of future draft choices.

The model follows each player through preseason and the final cumulative
season award using the exact compiled Start/BookGrade/Age calculations.
It samples cumulative workload, grade, phase and participation jointly
from modern replacement-engine peers matched by position, skill, career
stage and depth. Reassign depth based on current ratings, simulate
retention and recruitment using the validated modern market head, then
advance age/service and introduce new entrants. Optional --known-seed
uses archived PGID/POID and actual franchise seed for a retrospective
control; omit it to stress-test stochastic career development. The
simulation RNG seed controls market and donor choices separately from
the actual game seed. Preseason source reconstruction begins from the
ledger base (conditioning may be applied again to STA); ages are a
participant proxy, not a full in-season roster census. Candidate output
lists all overall bands, period-normalized 90/95/99, complete-class
maturation averages and room-level 90+ percentages. No game process,
native stats simulation, actual contract demands or cap forecasting.

The preceding five-run dataset contained 145,025 verified player-season
transitions. On held-out Trial47, one-year modern retention Brier .0405
versus legacy .0557 and participant age MAE .0296 versus .1184 years.
Conditional normalized 90/95/99 MAE 1.58/1.05/.59 versus 4.84/2.34/.63.
The whole-career model is less exact but materially improved: known-seed
Trial47 late forecast134.82/42.20/8.40 vs actual139.53/47.53/9.42; known
Trial46 late forecast106.77/29.76/4.89 vs actual107.18/31.39/2.65. Earlier
native-era synthetic forecasts of Trial47 114.91-127.81/26.82-36.49/
2.82-5.24 missed the actual upper tail. No automatic release/pass verdict;
test on future independent franchises before trusting an out-of-sample
multi-decade forecast. See the experiment history for candidate decisions.


## Trial48 starter-to-elite candidate

Trial48LearningScale applies Candidate124 after Trial47LearningScale and before the existing OVR/trait saturation. It slows positive learning for young 75-91 OVR players, with maximum 26% reduction at80-85 in service0-3 (35% of that in service4), plus up to8% for RE/MLB at82-91 with 75-82 and91-97 ramps. All other behavior including annual Age(), specialist progression and state size remains unchanged. Exact compiled parity checked on both parent archives; fresh live test required. The modern feedback_league.py default is now pinned to Trial48; historical calibrations 43-47 remain supported.

## Trial48 archive update and matched backtest

The canonical cache now contains 174,030 transitions from six independent
15-year runs, with 29,005 transitions per run (14 annual transitions).
Use the following command from Madden Mods for paired historical validation:

    python -B "Franchise/Player Progression/Replacement Engine/career_transition.py" --compare-update

This compares the prior four-run training subset and updated five-run
subset on each of SIM-022 to SIM-026, excluding the entire evaluated run
from all training; SIM-027 is a sixth independent holdout trained only
on the five prior archives. Lower error is better. Mean across the same
five prior holdouts (prior / updated):

    Retention Brier                 .0429 / .0427
    Club participation Brier        .0708 / .0706
    Participant age MAE (years)      .0335 / .0322
    Normalized 90+ count MAE         1.6526 / 1.7458
    Normalized 95+ count MAE          .9247 / .9086
    Normalized 99 count MAE           .3814 / .3728
    Full-band mean absolute pp error  .2002 / .2010
    Positional 90+ pp error           .4009 / .3989
    Positional age MAE (years)        .1267 / .1284

One-year conditional errors are basically stable, with slight improvements
and slight degradations, not proof of exact long-run forecasting. Independent
SIM-027 holdout: retention Brier .0399, participant age MAE .0401, normalized
90/95/99 counts MAE1.77/.98/.61; full-band error .1988 pp, positional 90+
error .4077 pp and positional participant age MAE .1263 years. These use
observed prior Post rating/work and actual entrant supply, not future native
games. Trial47 full-career known-seed backtest with Trial48 available in the
training set moved late 90/95/99 from 134.82/42.20/8.40 to
138.30/43.84/8.20, versus actual 139.53/47.53/9.42. Preserve this as the
comparative evidence, not a promise of accuracy for individual positions.

Trial48 known-seed full-career holdout, all Trial48 donors and market rows
excluded: late normalized 90/95/99 103.17/28.81/2.26, actual
109.35/29.44/3.09. Mature class 80/85/90/95+ forecasts
52.77/28.09/11.46/3.50%, actual 53.75/29.23/11.87/3.99%.
Key positional shortages/surpluses matched; no claim of exact season
outcomes. These full-career backtests are conditional on archived rookie
supply and room sizes, with one known-seed market/donor path each.


## Trial49 Candidate171

The paired OT, OG, DE and OLB raw learning curves use the arithmetic mean
of prior Trial48 curves evaluated at identical inputs, then apply the
selected tapered gains. Skill allocation and negative loss, annual age
tuning and deterministic identity logic are common within each pair.
Source/ReplacementModel.h Trial49Arm owns the selected constants.
Both sides of historical positional inputs remain natural positions in
the game; only talent tuning is shared. No new save fields or ABI.

The canonical career_transition/feedback_league training cache still
uses six completed Trial43-48 archives and the pinned Trial48 default
until Trial49 live evidence exists. For a Trial49 forecast use
--library with the absolute Trial49/OfflineModel.dll path and --arms 49.
Exact research parity: 206,816 Book vectors and 102,936 Age vectors;
this includes unchanged specialists and unaffected age groups. The
combined test runtime and receipt are installed; installer not staged.
See Experiment History for Candidate171 conditions and known misses.

## Trial49 archive update and multi-seed reporting

The canonical cache now includes seven complete archives (Trial43-49):
203,035 annual transitions. Trial49 offline bridge is pinned; historic
calibrations43-48 remain available. Use from Madden Mods:

    python -B "Franchise/Player Progression/Replacement Engine/career_transition.py" --append --cache-only
    python -B "Franchise/Player Progression/Replacement Engine/career_transition.py" --compare-update
    python -B "Franchise/Player Progression/Replacement Engine/feedback_league.py" --hold 6 --known-seed --arms 49 --seeds 1101 1102 1103

The first command validates the archive prefix and only appends new
verified transitions; the second holds each complete archive out.
The last runs multiple independent workload and market paths under
the same observed game seed and source rookie supply and roster room
sizes. AUDIT ENSEMBLE reports mean, sampled minimum and sampled maximum
for late global elite counts, participant age, combined positional90+
and all OVR bands. Counts normalize to v2.8.0 reference denominators,
except QB raw. Specialist exclusion and exact equal annual weighting
are verified. Sample ranges are not statistical confidence intervals.

Matched prior-six holdouts: age MAE .0335 -> .0325 years; normalized
90/95/99 count MAE1.7496/.9198/.4129 ->1.8263/.8870/.4395;
positional90 .4004 -> .4006 pp. Aggregate conditional accuracy remains
stable, not universally improved. Independent Trial49 whole-career
three-seed late90/95/99 ranges104.78-108.27/24.82-25.84/3.08-4.30
versus actual111.35/27.89/4.31. 95+ consistently underpredicted on this
source; do not raise live progression solely for model bias. See
Experiment History for full matched backtest and positional evidence.

## Trial50 Candidate219

See Franchise Experiment History for selected controls and matched holdout evidence. Source/ReplacementModel.h retains exact Trial49 behavior when requested; Trial50 compiles the selected age-specific curve only. The offline model adds elite_age_summary for PRG-05 (Week1 OVR ranking, not simulated game stats). Historical 49 bridge remains pinned. The archived Trial50 offline bridge and receipt are in Build Output/ReplacementProgressionTrial/Trial50.

## Trial50 archive and uncertainty-aware validation

Eight verified archives (Trial43-50) provide 232,040 annual transitions. The
cache is exact-prefix verified and Trial50 uses its own pinned offline bridge
for aging. Prior builds retain the original pinned bridge. From Madden Mods:

    python -B "Franchise/Player Progression/Replacement Engine/career_transition.py" --append --cache-only
    python -B "Franchise/Player Progression/Replacement Engine/career_transition.py" --compare-update
    python -B "Franchise/Player Progression/Replacement Engine/career_backtest.py" --conditional
    python -B "Franchise/Player Progression/Replacement Engine/career_backtest.py" --holds 7 6 5 --seeds 1101 1102
    python -B "Franchise/Player Progression/Replacement Engine/feedback_league.py" --holds 7 6 5 --arms 50 --known-seed --seeds 1101 1102

The career backtest holds complete archives out of both market and workload
training. --prior-limit selects the archive prefix for the earlier comparison;
--variants supports prior, updated, age-weight1, market and market-age.
Optional --output accepts an absolute path below F:/Madden 05 for a JSON result.
Retained evidence in Evidence Data: Trial50Backtest.json (3 source holds),
Trial50BacktestOlder.json (3 additional source holds),
Trial50BacktestMarket.json (3 source holds) and Trial50Conditional.json.
The latter is eight-fold one-year retention and participation validation.
These predict conditional outcomes given the observed actual supply/room
counts, not endogenous draft generation, prices or native game results.

For a multi-source forecast, --holds and --arms identify independent source
archives and the same candidate runtime; --age-weights defaults to 0 and 1,
original pools and additional age matching. Each path uses one donor mode,
not a blended individual award. Single source defaults to the original mode
to preserve historical comparisons. --market-mode interaction is optional
(age by talent, team, contract and position terms); it improves conditional
retention but is not the default because independent long-career evidence
is mixed. Inspect each SOURCE ENSEMBLE and the combined AUDIT ENSEMBLE;
sample minima/maxima are not confidence intervals. QB ELITE AGE ENSEMBLE
reports tie-weighted top10 mean age and under28/under30 shares. See Experiment
History for matched errors; no replacement-game logic changed.

## Sol review corrective model update

Role rooms must include archive ID: fit_roles accepts optional archive_ids.
The corrected feedback model always supplies the held-out training archive ID.
Donor OVR is observed Week1 (matching synthetic post-preseason OVR); both
preseason and Week1 are retained. Workload, score, stage, GP/GS, Post depth
and Post injury remain one sampled row. Unsigned synthetic seasons reset
role, GP/GS, current-season OVR delta and injury. Sampled Post injury informs
market selection; opening injury recovery and midseason FA signing remain
unmodeled. Participant age forecast is therefore Week1 club participants only,
not a complete PRG-04 value.

Market draws keyed by player UID/year/seed/event and open slot allow
reordered or differing player populations without shifting unrelated random
draws. Separate --market-seed, --workload-seed and --progression-seed override
the path seed; --known-seed pins historical replacement progression only.
No native quick-sim or draft RNG guarantee. Conditional room capacities and
natural-position available-pool counts are archived inputs; shortages and
forced restorations are diagnosed rather than inventing a new player.
Legacy joint_feedback.choose calls without paired_seed/pool_by_position
remain supported.

Reproduce:

    python -B "Franchise/Player Progression/Replacement Engine/test_market_selection.py"
    python -B "Franchise/Player Progression/Replacement Engine/selection_validation.py" --unit-only
    python -B "Franchise/Player Progression/Replacement Engine/career_backtest.py" --conditional
    python -B "Franchise/Player Progression/Replacement Engine/selection_validation.py" --holds 7 6 5 --seeds 1101 1102 --age-weights 0 1

Evidence: Trial50ParticipationCorrected.json and Trial50CorrectedSelection.json
in Evidence Data. Earlier Trial50 backtest JSON remains unchanged. The newer
career_backtest modes 'prior'/'updated' compare archive prefixes using the
corrected architecture; old results remain the actual historical baseline.
Selection validation measures realized synthetic roster retention, exit from
observed pool, free agency, forced club/pool restoration and trims by groups.
Do not label exits retirement, or inferred club age full PRG-04. The 12 career
paths improved ensemble global, positional and full-band errors modestly,
but not QB elite age. Further model complexity requires separate holdout
testing; no progression runtime modifications.

## Career workload and team QB competition

Use workload_feedback.py and workload_backtest.py for the maintained offline
model. The source row's workload tuple is still sampled jointly and passed to
the unchanged compiled progression implementation. Archive, composite UID,
year, position and age isolate prior experience; unsigned/missing seasons do
not silently carry forward a prior workload. Independent, persistent,
qb_rooms, joint, calibrated and calibrated_joint are explicit profiles.
QB rooms sample a complete 17-start outcome tuple from peer rooms with a
similar OVR gap, absolute OVR and age. No in-season FA signing model; nonstandard
room size falls back to the independent player-donor path. No change to team
assignment, actual game signing logic, progression or retirement.

Recommended CLI: --workload-mode qb_rooms for one source, and
--workload-modes qb_rooms joint with --age-weights 0 1 for multi-source
scenarios. These are the new CLI defaults; simulate() retains explicit
independent default for historic callers; pass workload_mode when screening.
Compare one historical calibration per matching library; never choose a
different scenario just because it passes franchise targets. Reproduce with:

    python -B workload_backtest.py --holds 7 6 5 --seeds 1101 1102 --output <F-root JSON path>
    python -B workload_backtest.py --modes calibrated calibrated_joint --output <F-root JSON path>
    python -B workload_backtest.py --modes qb_rooms joint --age-weight 1 --output <F-root JSON path>
    python -B workload_backtest.py --assignment-only --output <F-root JSON path>

See the four Trial50 workload/destination JSON results in Evidence Data and
the experiment history for forecast errors. QB destination preference is
research-only: held-out loss is marginally better overall, worse on SIM-029.
The selected 24-path ensemble improves positional and QB count forecasts but
still underpredicts the latest QB top-ten age. These are conditional historical
supply and known replacement-seed tests, not new draft RNG or cap predictions.

## Prospective draft classes

draft_supply.py samples whole observed rookie-year blocks, not the raw
257-prospect draft pool. It preserves observed attributes, position mix,
draft-team placement and available rookies. Historical class validation
only uses earlier compatible archives. Trial45-49 Test8 is compatible;
Trial50 Test9 modifies the upper QB intervals. A conservative trait mapping
transports observed Test8 rookies to Test9 and rejects mapped values above
85 by retaining the former observed row. No changes to the live database.

Use --draft-mode block1, block3 or whole; observed remains the default for
historical mechanism replay. Class seeds are independently controllable
with --draft-seed, default workload seed+50000. Prospective modes forbid
--known-seed because that reveals the archive's future replacement seed.
For a new candidate targeting the current Test9 recipe, use
--draft-include-current --draft-recipe test9; --draft-source-mode exact
uses only actual Test9 archives (Trial50 and Trial51) as a sensitivity, mixed uses earlier
mapped Test8 plus actual Test9. Explicitly update the recipe model if
draft parameters change again. Do not treat include-current scenarios as
independent historical prediction validation.

The tested default uses continuity-aware delta pool for mixed blocks,
absolute donor shape for whole-archive or observed paths. Source quotas
are still supplied, not endogenously simulated. This eliminated mixed
block FA count shortages in 24 paired paths; forced restoration and
unfilled target counts are diagnostics rather than manufactured players.

Reproduce from Replacement Engine:

    python -B draft_supply_backtest.py --output <F-root JSON path>
    python -B draft_supply_backtest.py --modes block1 block3 --pool-mode delta --output <F-root JSON path>
    python -B feedback_league.py --hold 7 --arms 50 --seed 8117 --progression-seed 10567619998847123481 --draft-mode block3 --draft-include-current --draft-source-mode exact --workload-mode qb_rooms

Evidence Data/Trial50DraftSupplyBacktest.json and Trial50DraftDeltaPoolBacktest.json.
Use paired actual-supply and independent class scenarios to rank candidate
directions, never read scenario ranges as precise predictions or audit
passes. No full native draft-pick, retirement, injury or salary simulation.

## Trial51 technical aging persistence and archive calibration

Nine verified archives (Trial43-51) now supply 261,045 transition rows,
27,675 entrant rows and 216,667 roster observations. The Trial51 bridge is
hash-pinned. Original Trial50/51 annual hook wrote physical traits and OL
blocking only; non-native QB THA, WR CTH and defender TAK were calculated
but not persisted. technical_age_backtest.py matches Post rows to next
Reg ledger-base values, preserving the original raw checkpoints. Both
Trial50 and Trial51 confirm this. Historical model replays now restore
CTH/THA/BTK/TAK after the age bridge to match what actually happened;
legacy calibrations remain unchanged. Rebuilt aging inputs only (1,587
Trial50 and 1,858 Trial51 aged OVR rows); all other cached fields identical.

    python -B technical_age_backtest.py --hold 7 8

The forward-looking corrected-hook model passes persist_technical_age=True
to feedback_league.simulate; historical default remains actual persistence.
The runtime candidate extends the guarded post-annual OL batch to CTH,
THA, BTK, TAK, PBK, RBK; validates identity, age, old values, decline
direction, recomputed overall/tendency and readback with rollback. Native
physical writeback and awareness remain untouched. The full shared build and existing tests pass, and the Trial52 live rollover
matched 38,912 individual traits and all 2,048 player overalls exactly. See Experiment
History for candidate comparison and TechnicalAgingPersistence.json.

## Trial53 complete persistence and start-of-season parity gate

Trial53 retains Trial51-52 tuning formulas and the corrected annual hook.
The seasonal write also includes PKPR; all 11 development write fields
plus overall/tendency are independently verified, with a guard rejecting
unsupported future skill changes. Historical cal43-52 forecasts reproduce
the absent KPW write; historical cal50-51 also reproduce missing annual
technical changes. No-write starting overall residuals are preserved.
The offline model now samples verified native seasonal PINJ changes with its
workload donor. Native injury timing, workloads, draft selection and roster
market remain empirical approximations. Full live save checks are mandatory for any new
progression build, even if the C++ formula and bridge match.

    python -B live_progression_parity.py --season <save> <ledger> <year-index> --cal 53 --require-sync
    python -B live_progression_parity.py --annual <before-save> <before-ledger> <after-save> <year-index> --cal 53 --require-sync

For a resumed old seed, add --before-season <old-save> <old-ledger> to
account for already-existing offsets. See Evidence Data/Trial53AnnualParity.json
and Trial53SeasonParity.json; source and installation hashes in Experiment History.

## Native seasonal injury rating erosion (offline)

feedback_league.py records matched Week1-to-Post PINJ change alongside
each workload donor. All nine archives provided 231,598 verified donors
with 11,594 losses (5.0%), average -0.08586 points per player-season.
The default --injury-mode joint keeps the same donor season's GP/GS,
work, grade, depth and injury outcome and applies its observed PINJ
delta once before annual aging. Values are clipped 0-99. No change to
the native game executable, annual hook, award math, or injury rates.
Unsigned players are not assigned synthetic injuries. Missing endpoints
are marked unknown, not invented; all current donor endpoints verified.

    python -B injury_feedback_backtest.py --holds 6 7 8 --career --output <F-root JSON path>

Three chronological holdouts estimate loss rate 4.97% vs actual4.99%,
mean loss -0.08357 vs actual -0.08368. Joint Trial51 career late mean PINJ
57.95 vs actual58.02, improved from58.35 with legacy off; OVR outcomes
are identical with fixed other inputs. --injury-mode off reproduces the
old no-seasonal-loss behavior; conditioned adds a 0.10-weight for current
PINJ distance but is not promoted because GP/injury errors worsened.
Evidence Data/Trial53InjuryFeedback.json. The model does not simulate
individual injury events, native preseason injury losses or actual team
injury decisions. The live parity gate still treats PINJ as independent
native change, not a progression award field.

## Trial53 archive ingestion and positional audit normalization

The current feedback model uses ten verified archives (Trial43-51 and Trial53), totaling 290,050 transitions, 30,773 entrant observations and 240,506 roster observations. Trial53 uses exact Test9 recipe and corrected technical/PKPR persistence. Register new completed archive in career_transition.py and draft_supply.py; append via career_transition.py --append --cache-only. Positional design scales are derived from Database/Research/Rosters/Distribution/ratings.csv, with explicit 1,759 overall and 1,695 position-player population guards. Historical material above remains tied to its original archive count. Independent Trial53 validation (exclude its entire archive from fitting): career_backtest.py --holds 9 --prior-limit 9 --seeds 1101 1102 --variants prior. For the older-run before/after ingestion comparison use --holds 8  --prior-limit 9 --variants prior updated. Results and candidate screen in Evidence Data/Trial54CandidateScreen.json. Use paired prospective class scenarios, not a single deterministic forecast; no native runtime or install changed.

## Trial54 test calibration

Calibration 54 is the validated offline candidate57 (WR 1.06, TE .88, DT 1.20, CB .76), with unchanged Trial53 aging and writeback. The pinned bridge is Trial54/OfflineModel.dll; historical calibration dispatch remains separate. Use --cal 54 --require-sync for its live checkpoint parity. Trial54 runner history includes a failed QB shortage before the fresh unchanged retry. See Experiment History for the exact hashes and evidence.

## Trial54 archive and robust Trial55 candidate screening

Current evidence cache uses eleven complete archives (319,055 transitions). Trial54 independent holdout: career_backtest.py --holds 10 --prior-limit 10 --seeds 1101 1102 --variants prior. Older comparison: --holds 9 --prior-limit 10 --variants prior updated. Workload test --holds 10 9 --seeds 1101 --modes independent qb_rooms joint calibrated_joint: calibrated_joint improves elite-count MAE but not every metric. Use a multi-mode ensemble with weak/strong archived exact-recipe class supplies, prospective block3 scenarios and calibrated workload crosscheck. See Trial55CandidateScreen.json, Experiment History and exact selected candidate for reproducibility. Trial54 remains live at the offline screening boundary.

## Trial55 live calibration

Calibration55 selected arm55; pinned Trial55/OfflineModel.dll. Use --cal 55 --require-sync for seasonal and annual comparisons. Verified on the isolated franchise06 season and immediate offseason age rollover: no unexplained mismatches. See Experiment History; no QB roster logic changes.

## Trial65 and controlled research tools

Trial65 is the current test-only comparison parent, with exact installed
runtime/bridge/database pins in Build Output/ReplacementProgressionTrial/
Trial65/Installation.json. Completed Reg/Post 2026-2040; all 30 checkpoints
passed strict live writeback parity. Trial55 is the latest immediate annual
live parity evidence; unchanged annual code and compiled exact vectors
also passed for 65. See SIM-034 for audit and cap intervention. The pinned
12-run training cache remains unchanged; Trial65 is a chronological holdout.

Run from Replacement Engine:

    python -B career_flows.py --self-test
    python -B career_flows.py --trials 53 54 55 65
    python -B prospective_validation.py --help
    python -B population_benchmark.py --help

career_flows.py produces archived identity-based flow/career/development
reports and compiled fixed-input leverage diagnostics under Build Output/
ReplacementProgressionTrial/Career Flows. Prospective Validation.md documents
12-path paired screening, independent 32/64 finalists, conditional holdout,
statistical benchmark and cache re-freeze rules; no game or audit target
changes. See the Franchise Audit Technical Guide's controlled prospective
tuning workflow, Simulator matched two-season harness, and Salary and Cap
Model/Veteran Contract Diagnostics.md for the complete testing sequence.
