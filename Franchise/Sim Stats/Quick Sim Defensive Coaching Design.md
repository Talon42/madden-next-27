Quick Sim defensive coaching design
===================================

Question
--------

How can CDTR and CDTA produce distinct coaching behavior on the PC
Patch 6 Quick Sim path? This design is for franchise simulation. Played
games are deferred. Address references are hex virtual addresses
(VA), with image base 400000.

Recommendation
--------------

Keep CDTR as Run Focus / Pass Focus. Make it trade run stops for
pass resistance. Use CDTA as Contain / Pressure. Make it trade
more chances to pressure the QB for more yards allowed on deep
completions when the pressure misses. At 50 each slider must reproduce
the pinned parent exactly. Treat the scale as a preference index.

Test Run / Pass Focus first. Its two effects can be measured on clean
passes and called runs with existing engine counters and bounded
diagnostics. Test Pressure / Contain only as a paired pressure and
explosive-risk change. If the risk cannot be observed or balanced
without affecting other systems, defer that slider. The initial
numbers below are probe settings, pending calibration.

Native evidence
---------------

The installed mainapp.exe matches the prior Patch 6 study
(d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb).
The read-only installed log reports pocket base 223, the existing
late-down completion hook, the early HB gain adjustment, and a
separate offense run-call modifier. Installed MaddenMods.dll during
inspection was 159f921d8b868e9d2b8b1e952b78f182152041d88047918b121e6de9015ad29c.
The log and hash are observations of the test installation. Select
and pin the actual comparison parent before building anything.

State and native decision order

- At 40A896 the shared Quick Sim step invokes 4076B0 to select the
  offensive event, then dispatches pass via 40A7AA to 409400 and
  called run via 40A7B5 through 40A570 and 40A645 to 408650.
  Live context holds offense and defense indices in +4A64h and
  +4A68h, zero-based down in +4A6Ch, field in +4A84h, and yards to
  go in +4A88h. Use the current defending index for coach lookup.
  Team stride is 251Ch. Each team loads head coach COCH via COPS=0.
  CDTR is stored inverted at team+58h and CDTA directly at team+5Ch.
  See Defensive Strategy Research.md for scaling and the completed
  five-tier offline native selector probe.
- Quick Sim distinguishes possession, score, down, distance, clock,
  player roles, a depth estimate and a series of matchup gates.
  The front determines cached candidate pools during setup at
  4081FD and 40820C..4082E4. Team+84h carries the front flag.
  404BC0 chooses one pressure candidate from weighted defender
  pools before the play is known to be pressured (409423), and can
  be called again to assign deflection credit (409F7C). 404E20 and
  other branches around 40969C/409786 select defenders from
  separate pools by depth tier, front and a native draw. 40A570 uses
  down, distance and weighting tables to choose the offensive
  ball carrier. These are meaningful personnel and matchup models.
  A defender drawn from a safety or DB pool does not establish how
  many players rushed the QB or how the other defenders covered.
- No pre-outcome variable representing a rush count, blitz call,
  man/zone call, coverage shell, or eleven-man base/nickel/dime
  package was identified in the mapped Quick Sim path. Native
  selectors return individual role pointers. The defensive base
  front is real, and affects their available personnel. The sampled
  pressure player also has a statistical attribution role. Do
  not treat pool selection or pressure as a call probability.

Pass event

- Pocket gate 4094D5 compares U[0,255] with EDI. For valid in-range
  ratings, the threshold is pocket base + trunc((3*(99-TRDB)
  + QB_PAWR_scaled - A(defending_club_TROF))/12), minus 10 for more than 12 to go.
  QB PAWR is the hydrated +12h word clipped to 0..255. At 409473
  the defending team's +28h is TROF (that club's offense rating),
  while +30h is TRDB. This corrects the earlier TRDE description.
  The simulator's unusual TROF input remains native. A(p)=floor((255*p+99)/100).
  Stock pocket base 217 is the immediate in the LEA at 4094B5.
  The existing efficiency module sets it to 223 in the logged
  parent. A draw below threshold keeps the normal pass route.
  The 404BC0 candidate is chosen before the draw, but its individual
  skills feed pressure resolution rather than this initial gate.
- The normal branch chooses a receiver and pass-depth context,
  then a coverage participant and weighted matchup. At 409A33
  the completion calculation subtracts defensive TRDB from 99.
  Around 40995E/40998B it reads offensive and defensive PAWR
  respectively, alongside other hydrated QB, receiver and defender
  inputs. Red-zone terms already enter the threshold. At 409B15
  it compares EDI with U[0,99]. On success 409B3C calls 4056B0
  for completed gain. The existing release/test-family down/field
  hook owns that threshold comparison and also controls positive
  gain arithmetic at 406150. Gain goes to native field, score,
  penalties, tackle/turnover and player-stat resolution. 409B6E
  onward updates team pass plays/completions and QB attempts,
  completions and yards on the valid play path.
- Incompletion routes to a separate interception gate at
  409DEB..409DF9. It is conditional on failure to complete.
  409F33 adds a separate deflection constant to that threshold
  after the missed INT, then uses another U[0,255] draw. Distinct
  routes credit INTs and passes defended (409E83/409EB3 and
  409F88/409F9B). Moving only completion changes the number of
  opportunities for missed-throw branches. Multiplying both INT
  and catch probabilities would count that exposure change twice.
- The pressured branch at 40A0D0 builds a QB/blocker/defender
  threshold from hydrated traits and field position. 40A323 draws
  U[0,255]; 40A332 branches to the sack when the draw misses the
  escape gate. The escape route has another U[0,255] decision,
  40A3BE/40A3C0, selecting a QB scramble (calls 408650 at 40A3CB)
  or a throwaway (40A3E8, QB attempt at 40A429). The sack path
  40A444..40A50C applies a loss and logs QB sacks taken, the selected
  defender's sack, the blocker charged and team sacks when the
  play counts. No normal completion remains inside this pressure
  branch. A change to pocket odds changes the opportunity count
  for sacks, scrambles and throwaways together. It can shift
  published pass/rush mix even with identical initial calls.

Run event

- 408650 first combines native team matchup/context (403AA0),
  blocker PRBK (hydrated player +26h) and defense TRDL (team+34h),
  plus the weighted ball carrier/tackling matchup. 40894F puts the
  normal-run threshold in EDI. At 408952 the routine looks up the
  offense QB. A QB ball-carrier match bypasses the stuffed-run draw.
  Otherwise 40896E/408970 compares U[0,255] with EDI. A failed
  draw goes to a short losing or zero gain (-U[0,2]-U[0,1]) and
  then native accounting at 409251. Normal runs include a
  signed initial gain draw at 408DDE..408E0B and separate tackle
  and breakaway resolution. The existing workload/rush gain
  modules already own later arithmetic. Their changes need not
  be duplicated for a run-defense preference.

Candidate design and exact seams
--------------------------------

Work in the native gate's outcome units. Let N be its draw size,
t its raw threshold for the named football outcome, p=t/N and
s=(slider-50)/50. Use this headroom-scaled adjustment as the
initial research candidate.

  adjusted_t = t + round_symmetric(k * s * t * (N-t) / N)

At 50 return the original value, including an out-of-range raw
threshold. At any tier leave native saturated thresholds (t<=0
or t>=N) alone. For the tested k values an interior threshold
stays interior. Use nearest whole tick, with half ties rounded
away from zero for the signed adjustment. This produces no new
certainty at an endpoint. A small rating gap can tie after draw
quantization, or be overtaken by a coach. For a fixed slider the
map is monotone. A large native rating-driven gap survives the
bounded adjustment even when the inferior defense is maximally
focused and the stronger defense is neutral.

An additive shift rewards every eligible matchup by the same
number of points and can turn a rare stop into a large relative
upgrade. A probability multiplier t*(1+k*s) is better near zero,
but moves a large baseline aggressively and can saturate at the
high end. A reciprocal odds multiplier M gives
p'=M*p/(1-p+M*p) and limits both extremes. For example at 10%,
53% and 90%, a +3.125 point additive shift gives 13.125%, 56.125%
and 93.125%, while multiplying odds by 1.125 gives about 11.11%,
55.92% and 91.01%. The proposed p*(1-p) headroom function is an
integer-friendly approximation with symmetric point changes at
equal distances from 50. Use k=1/16 for Run / Pass Focus and
k=1/8 for Pressure / Contain in the first test. Before rounding,
the maximum absolute moves are 1.5625 pass percentage points
or 4/256 run ticks from neutral for focus, and 8/256 ticks for
pressure. With rounding the pass maximum is 2/100. In all cases,
relative to the existing neutral gate, a quality advantage of
at least 5/256 run, 3/100 completion defense, or 9/256 pressure
counts strictly survives the other club's maximum favorable
coach adjustment at that same context. Test opposing endpoints
separately, since both coaches can move.

1. CDTR, Run Focus to Pass Focus (first experiment)

   Derive s from the defending head coach. For the stuffed-run
   outcome use negative s, with t=256 minus the native normal-run
   threshold. Apply the mirrored change to EDI at 40896E after
   the native draw and before JL at 408970. Scope to the called-run
   route returning at 40A64A, with the stock QB bypass and the
   pressure scramble route outside this change. At CDTR=0 a
   naturally rare stop gains little or nothing. A saturated
   initial stuffed-run gate stays saturated. Continue to resolve
   downstream tackles and yards as before.

   For ordinary clean-pocket pass defense use positive s on
   noncompletion, with t=100 minus the existing completion
   threshold. Apply the mirrored change to EDI at 409B15 after
   all native and mod rating, down and field terms. Integrate
   within the existing completion hook, preserving its return
   paths and telemetry. High CDTR makes fewer throws complete
   and more non-QB called runs escape the stuffed branch. Low
   CDTR does the reverse. Leave conditional INT and deflection
   gates intact and measure their change in opportunities.
   For game decisions and personnel, this design uses the
   existing matchup and the opponent's chosen play, with no
   additional team-rating multiplier.

   Before recommending rollout, measure neutral gate saturation
   and how often a one-tick or larger response is even possible
   in each talent quartile. Require at least 25% of otherwise
   eligible calls in each middle quartile to change by one tick
   or more at an endpoint in the initial matched fixture sample.
   Report the bottom/top quartiles and typical 35..65 coach
   values as separate witnesses. This is a proposed screening rule
   for practical sensitivity, not an established audit target.
   If saturation makes the run side mostly inert, keep CDTR off
   while investigating the later existing tackle gate at
   408F4E. That gate affects repeat tackle/yard outcomes and
   would need an independent trace and control. Avoid raising
   the dose to force a saturated gate to respond or shipping the
   pass effect alone.

2. CDTA, Contain to Pressure (second experiment)

   Use positive s with t=256 minus the native clean-pocket
   threshold. Apply the resulting signed shift to pressure
   by mirroring it in the clean threshold after the existing
   distance adjustment and before the compare at 4094D5.
   4094D2 (stack cleanup, CMP/JGE) is a candidate guarded span.
   Compose with the existing pocket base rather than replacing it.
   Do not change pressure escape odds, sacks given pressure,
   receiver count, or pressure-player selection. A change in
   the pressure gate may still change credited runs, passing
   volume and the pool of attempts reaching other gates.

   In the 406150 completion-gain path apply a signed change
   of at most two yards on already-long (>15 after parent
   adjustments) completions outside the red zone, flooring
   eligible gains at 15 and leaving resolution at 4050B0 native.
   Tie this trial charge to the realized clean-pocket change on
   that event (zero if the draw-domain threshold did not move).
   A starting formula for the magnitude is nearest(abs(pressure
   tick move)/2), capped at two yards, with the sign of the
   move. Carry it in bounded per-event state and clear it at
   each event boundary. High CDTA pays yards to the offense on
   long completions, low CDTA gives up pressure in exchange
   for some containment. This charge is a starting hypothesis.
   Compare actual expected net yards, expected points or down
   success and 20+/40+ gains by skill and situation. Reduce the
   pressure dose or defer this lever if the charge cannot
   balance it without damaging quality rankings. The pressure
   outcome here is distinct from a blitz attempt.

3. Shared constraints

   Prefer one validated head-coach decode per team/game from
   the existing loader or a read-once cache. Nearest(100*A/255)
   recovers all 101 supported values. Use neutral on a missing
   or ambiguous coach, unsupported encoding, invalid side or
   unrecognized profile. Verify which neutral values are due to
   actual row data and which come from the loader fallback.
   Do not add RNG calls or modify the offensive selector.
   Branch differences can still change later draws. Compose
   all pieces of a tradeoff within the existing hook owners
   and fail closed together, including diagnostics. Preserve
   native ratings, depth chart, CDTY, playbook, QB bypass,
   role weights and credit rules. A separate OVR multiplier
   would reuse player quality already baked into these
   gates and introduce artificial cliffs.

Executed native arithmetic and calibrated examples
---------------------------------------------------

The existing offline research tool has an optional matchup mode.
It ran the original calculator instructions in isolation before
each native compare. Fixtures fix HB 95, QB PAWR 91, WR 85,
first and 10, midfield, an early run draw of 230, and synthetic
defenders/team ratings of 58/70/80/92 or extrema 0/99. Every
attribute for an individual actor is homogeneous within its
synthetic profile. Blocker/defender/QB lookup is stubbed.
For completion the probe adds the documented parent +9 base
and +4 early-field terms after the native arithmetic. For
pocket it adds +6 to reproduce base 223. This is an executed
check of actual gate calculation on synthetic actors, distinct
from a recorded native game or a measured league rate.

  Defense profile            58 weak   70     80    92 elite
  Blocker 50 raw run gate      261     227    200     166
  Neutral stuffed-run ticks      0      29     56      90
  Max Run Focus stuffed ticks    0      31     59      94
  Neutral completion gate       97      91     87      81
  Max Pass Focus completion     97      90     86      80
  Neutral pressure ticks        16      22     26      32
  Max Pressure ticks            18      25     29      36

Run/pressure denominators are 256. Completion denominator is 100.
With the same HB and a blocker at 93, all four run gates exceed
255 (469/435/408/375). This shows why 40896E may have too little
usable exposure in strong lineups. The later run resolution can
still stop or limit those rushes. The new design never changes
these native saturated outcomes. The worst and best extreme
witnesses also preserve the native endpoints and stronger
defender ordering. The exhaustive arithmetic check covers all
101 tiers, each possible threshold plus out-of-range witnesses,
monotone order, exact neutral, complementary symmetry and the
hard move bounds, for all three candidate gates.

For a second check grounded in archived rosters rather than
synthetic players, read the project's Focused Pressure Exact
Opening Arithmetic.json under Build Output/Comprehensive QB and
Tackle Research. Its "comp" arm has 16,320 matched game-side
opening roster/schedule calculations for each distance state
across 30 seasons. The source derives native EDI from each
opening QB and opponent TROF/TRDB at pocket base 223. It
does not contain actual in-game draws or event frequencies.
Here are representative points within four equal-frequency
groups ordered by native pressure opportunity (strong to weak).

  Normal <=12 to go (pressure counts out of 256)
  Clean gate        Contain 0     25     50     75   Pressure 100
       222              30       32     34     36        38
       224              28       30     32     34        36
       226              27       28     30     32        33
       229              24       25     27     29        30

  Long >12 to go (pressure counts out of 256)
  Clean gate        Contain 0     25     50     75   Pressure 100
       212              39       42     44     46        49
       214              38       40     42     44        46
       216              36       38     40     42        44
       219              33       35     37     39        41

At normal distance the low-pressure matchup moves from 10.55%
to 11.72% at maximum pressure, still below the high-pressure
matchup's neutral 13.28%. The modest adjacent gaps can move
relative to one another. At fixed 30% sack-given-pressure, a
three-tick shift represents about 0.35 percentage points more
sacks per called pass before penalties, escape assignment
and official dropback accounting. Do not treat it as a measured
game result or calibrate the pressure slider directly to sacks.

Pressure, sacks and takeaway design
-----------------------------------

Recommendation

Keep the existing headroom-scaled CDTA pressure shift and long-gain
cost. Let additional pressure create sack and strip-sack opportunities
through the native resolver. Leave the sack-given-pressure gate and
general fumble mechanics alone. If the requested slight increase in
interceptions is desired, test one separate, capped adjustment on
clean-pocket misses. A sack-specific ball-security adjustment is a
third diagnostic arm only. Its modeled increment is much smaller
than the fumble exposure already created by extra sacks.

Native dependencies

- At 4094D5 a pocket miss enters 40A0D0 instead of receiver and
  completion/INT selection. At 40A32B/40A332 the pressure resolver
  compares its existing 256-outcome draw against the trait and field
  dependent escape threshold. A failed escape selects a sack at
  40A444. A successful escape reaches the second draw and the
  40A3BE compare for scramble vs throwaway. Thus if P is pressure
  per called pass and S is sack given pressure before enforcement,
  sack opportunity is P*S. Leave S alone. Pressure exits do not
  reach the ordinary clean-pocket INT compare in this path.
- A clean-pocket throw first faces the completion gate at 409B15.
  On a miss it reaches the interception threshold calculated at
  409DEB and compared at 409DF7/409DF9. If P is pressure, C clean
  completion, and I interception given a clean miss, INT chance
  before enforcement is (1-P)*(1-C)*I. More pressure alone reduces
  that exposure, all else equal. The failed INT branch at 409F1D
  uses native EDI again plus a deflection constant at 409F33.
  An intercept adjustment must compare against a temporary
  threshold and preserve original EDI on the failed-INT branch.
  This leaves conditional deflection odds intact; the number of
  eligible deflection trials can still change.
- 40A447 draws a yardage loss of 2..12 for a sack. 40A45C calls
  4050B0 with that loss, QB ball carrier and selected defender
  before the usual sack credit. 4050B0 can terminate early for
  enforcement, TD/safety or no carrier. Valid tackle resolution
  reaches the shared 85/100 gate at 40543F; failing skips both
  tackle credit and the fumble path. The contact gate 4054C4
  draws from 256 against 9 + 8*max(0,-gain), with a further
  +36 for native event codes 8/9/A. The second fumble gate
  405543 uses a 256-outcome draw against carrier ball security
  from PCAR (+16h in the hydrated player), scaled by position.
  QB retention is trunc(2*PCAR_scaled/3). A draw at or above
  retention loses possession of the ball locally (a fumble).
- 40555D/40556D count team/player fumbles (tsfu/gufu). The 65/100
  draw at 405589 awards forced-fumble attribution (glff).
  The separate 55/100 recovery draw at 4055B5 determines opponent
  recovery and writes tsfl, tsfr, glfr and team turnover/takeaway
  counts. Do not multiply lost fumbles by 65% again. A sack and a
  lost fumble can coexist. An INT and a lost fumble here are
  disjoint routes, so team takeaway risk is INT plus lost fumble,
  not INT plus sacks, loose balls or forced-fumble credits.
  Check native credited stat reconciliation on penalty and
  change-of-possession cases before interpreting box scores.

Candidate sequencing and scope

1. Pressure plus long-gain cost from the design above, by itself.
   The pressure shift raises sack exposure and can raise total
   fumbles by shifting carriers and losses. The expected fumble
   change is a weighted sum across sacks, scrambles and catches;
   it can be offset by fewer catch-fumble opportunities. Do not
   promise a universal net increase or use a blanket fumble bonus.
2. Test pressure plus long-gain cost against the same arm with an
   INT-only addition. On an eligible ordinary clean-pocket miss,
   reuse the original draw. Adjust I using the same centered
   headroom form with k=1/8 and cap either direction at two
   ticks out of 256. Preserve native saturation, exact 50
   bypass, draw sequence, and original register/state values on
   the miss and success continuations. 409DF7 is the compare
   seam, with fallthrough 409DFF and miss 409F1D. Compose after
   the current INT base and matchup work. Leave completion,
   ballhawk ratings, deflection thresholds and stat paths
   untouched. Keep CDTR at 50 first, then cross its endpoints
   because noncompletion exposure can compound both features.
3. If native exposure proves inadequate for the requested fumble
   signal, compare a further diagnostic arm with a sack-only
   PCAR gate shift. At 405543 compare against a temporary
   retention threshold, mirroring a favorable fumble shift with
   k=1/32 capped at two ticks. Require exact shared-handler
   return address 40A461, ordinary scrimmage, valid defending
   coach and native eligible sack carrier. Exclude throws,
   scrambles, called runs, catches, returns and special teams.
   Neither the common tackle/contact gate nor either
   attribution/recovery roll changes. Drop this arm if the
   lift is practically indistinguishable, costs too much scoring
   balance, or needs a wider/global modifier. No direct sack
   modifier in any arm.

Controlled offline illustration

The research probe ran 39 isolated native boundary checks for the
sack fumble contact/security and ordinary INT compares. It then
enumerated the conditional outcomes with exact fractions. The
pocket/completion thresholds 240/97 and 224/81 come from the
previous synthetic native fixture against the same QB PAWR 91
and WR 85. For this screen only, freeze sack given pressure at
32 or 74/256, INT given miss at 10 or 24/256, and scramble
given escape at 100/256. Use QB CAR 91 and WR CAR 75, catch gain
+8, scramble gain +3, and the 11 equally likely native sack
losses. Assume valid ordinary events (no +36 contact term),
no penalties, and all modeled carriers reaching the native
85% eligibility roll when their route calls for one. These are
deliberate sensitivity inputs for the same strong offense.
They are not sampled QB/coverage distributions or a season forecast.

Per 100 called passes, pressure plus capped INT arm
(ordinary incomplete below includes deflections)

  Defense CDTA  Sack  Scram Throwaway Catch Other inc  INT Loose  Lost  Take
  Weak       0  .684  1.869   2.916 91.695    2.736  .100 .754  .415  .514
  Weak      25  .732  2.003   3.124 91.316    2.725  .099 .757  .416  .515
  Weak      50  .781  2.136   3.333 90.938    2.703  .110 .760  .418  .528
  Weak      75  .830  2.270   3.541 90.559    2.680  .120 .762  .419  .540
  Weak     100  .879  2.403   3.749 90.180    2.669  .120 .765  .421  .541
  Strong     0 3.162  3.037   4.738 72.141   15.468 1.454 .833  .458 1.912
  Strong    25 3.387  3.254   5.077 71.508   15.266 1.507 .849  .467 1.974
  Strong    50 3.613  3.471   5.415 70.875   15.066 1.559 .866  .476 2.035
  Strong    75 3.839  3.688   5.754 70.242   14.868 1.609 .883  .486 2.095
  Strong   100 4.065  3.905   6.092 69.609   14.670 1.658 .900  .495 2.153

Loose/Lost overlap catches, scrambles and sacks. Take=INT+Lost
with rounding after addition. No pressure fumble was added on a
throwaway. Without the INT lever, strong-defense INTs decrease
from 1.559 to 1.531 and takeaways from 2.035 to 2.026 at maximum
aggression despite the extra fumbles. With the INT lever they
rise to 1.658 and 2.153. Turning on the extra sack-only PCAR
arm lifts the strong maximum from .900 to .907 loose balls
and from 2.153 to 2.157 takeaways. Weak max with both arms is
.879 sacks and .542 takeaways, below strong neutral's 3.613 and
2.035. Integer rounding and smaller clean exposure can cause
plateaus or slight step reversals in narrow intervals, particularly
when conditional I moves by less than one draw tick. Use the
whole response and statistical uncertainty, without forcing
strict game-outcome monotonicity.

The controlled screen isolates opportunity and turnover costs.
It cannot validate the long-completion yardage charge because
it fixes completion gain at +8. Measure the distribution of
eligible long gains and the effect on explosive yards, points
and expected points where available. If extra disruption plus
takeaways comes with an across-the-board improvement, reduce
the direct INT dose or CDTA pressure dose before increasing the
long-gain charge. Preserve a meaningful containment style and
the native rank separation by holding offense fixed.

Additional acceptance for 15/30-year evaluation

- Prove exact neutral 50/50 against the pinned parent through
  branch eligibility, draw count, score/accounting and short
  save/reload checkpoints. Test all five tiers, both sides,
  fumble/INT boundary draws, nullified plays, saturations,
  end-zone exclusions, flags, and shared handler caller routing.
  Compare the three arms separately with the long-gain companion
  active. Freeze native injury, progression and staffing policies.
- Use matched fixtures and blocks by native pressure, sack-given-
  pressure, PCAR and clean-miss strength, down/distance and field
  position. Check both long-arm gains and good/poor defenses vs
  elite/susceptible quarterbacks. Report every event per called
  pass and official sack/dropback and INT/attempt definitions.
  Measure total fumbles, sack fumbles, forced credits, lost
  fumbles, recoveries, and INT+lost, with paired intervals and
  percentiles by player role. Require native team/player stat
  reconciliation and stable conditional sack-given-pressure,
  recovery and force-credit probabilities after context matching.
- Apply the accepted SIM-05a/b, DEF-01/02/03 and PLY-03 sack,
  INT, passes-defended and fumble checks alongside pace, yards,
  points, explosives and progression checks above. SIM-12 is
  pending. Use lost fumbles versus loose balls and recovery with
  a matched parent, never a new audit band. As an initial targeted
  review trigger, flag more than +0.15 takeaways per 100 called
  passes versus neutral in a matched high-aggression arm or clear
  season drift, and explain whether exposure or direct INT odds
  drives it before proceeding. Verify that weak/max generally
  remains below elite/neutral against the same offense. Report
  Year 1, periods, equal-season full-run means, worst tails and
  sustained drift across matched 15- and 30-year runs. Account for
  award/progression feedback from defender takeaways and sacks.

From the repository root reproduce the isolated branch checks and
three-variant screen, with no game or save writes.

  python -B "Franchise/Sim Stats/inspect_defensive_turnovers.py"

Interpreting the alternatives
-----------------------------

- Zone / Man for CDTR plus an aggression or late-down slider would
  require independent actual coverage categories or a calibrated
  causal coverage-mode model. Completion, depth and individual
  coverage matchups are present. Named coverage calls are absent
  from the trace. A stronger completion penalty alone cannot
  identify man or zone. A synthetic man/zone mode would need
  matchup-specific responses (route depth, personnel and coverage
  strength) and charted examples independent of offensive play
  calling. Defer it. Retain Run / Pass Focus with CDTA as the
  single pressure tradeoff.
- Blitz % on either slider would require a separate pre-outcome
  model that records whether a blitz was called, defines its
  denominator and applies separate outcome models on blitz and
  non-blitz events. A minimal synthetic tag without its own
  football consequences would simply relabel a pressure draw.
  A later credible model would sample a call on eligible dropbacks,
  distinguish scripted extra rushers from successful pressure and
  expose attempted blitzes, pressure on each call type and
  ultimate outcomes. It would also need separate roles or
  consequences for personnel and protection. A literal 65% means
  approximately 65 of 100 eligible calls in aggregate only under
  a literal calibrated call model. It does not mean this at 65
  on either proposed intensity slider.
- A late-down aggression lever could apply the same pressure/risk
  tradeoff only to third/fourth and long, but that is a sparse
  slice with an existing heavy completion adjustment. It raises
  the chance of attributing weak effects to native late-down
  behavior. Changing the role-pool weights on late downs could
  redistribute sacks/tackles while leaving overall pressure
  unchanged. That would be a separate personnel allocation
  experiment with player development implications. It would not
  establish a package call.
- Real defense tendencies provide scale context, not a conversion
  function. NFL Next Gen Stats reports blitz, pressure on blitzes,
  pressure without blitzes, coverage and personnel separately.
  Minnesota's 40.6% blitz rate led the league in 2024 in the
  club's Next Gen Stats review. That example makes 65% a poor
  default for an all-situations pro-defense tendency even if a
  future gameplay representation can technically support it.
  Start coach ratings in a narrow 35..65 band only after proving
  a dose response, with neutral 50 for undocumented coaches.
  Keep 0 and 100 for diagnostic extremes. The proposed working
  band is an engineering choice, not an NFL charting percentile.

  NFL Next Gen Trends: https://www.nfl.com/stats/ngs/trends
  Vikings 2024 Next Gen Stats:
  https://www.vikings.com/news/defense-performance-improvement-next-gen-stats-offseason-2025

Coach data and validation
-------------------------

Begin with a neutral feature baseline independent of the existing
legacy CDTR data. The retained 2026 opening run had head-coach CDTR
43..58 and CDTA all 50. Do not silently reinterpret those saved
values as new coaching strength. Research arms should set both
factors explicitly in disposable saves and, if later adopted,
version/opt in the new semantics and document how old saves behave.
Keep coordinators, ratings, roster priorities, CDTY and playbook
separate. After calibration, use independently assigned stable
coach deviations around 50. Where charting exists, shrink estimates
for opponent, down, score and small samples. Never assign aggression
from sacks, since roster quality also creates sacks. The existing
CoachPersonalityPatch.h provides an example for stable coach-based
draws outside the game's RNG, including retired-player and
fictional paths. Measure the mean and tail of both new-coach
distributions after turnover to avoid league drift. Keep generated
coaches at 50 until creation, succession and bounds are verified.

Candidate test sequence after separate authorization

1. Offline native fixture and deterministic arithmetic. Pin
   mainapp, current module signatures/profile, database and save
   pair. Exhaust every draw at every tier, both team sides and
   all supported coach encodings. Cover stale/missing coach,
   invalid selectors, thresholds outside draw range, field & down
   boundaries and native front types. Confirm the CDTR run gate
   excludes scrambles and its normal pass gate cannot change the
   pressure path. Confirm CDTA always changes pressure and tail
   exposure in the intended directions. Compare event IDs, random
   draw counts and native terminal outputs byte-for-byte at 50/50.
   Keep the existing tools and inspect the mocked paths in
   inspect_defensive_strategy.py before using its RNG stubs for
   any outcome claims.
2. Name the comparison parent "Defensive Sliders Neutral Control"
   and record the actual accepted parent receipt before testing.
   Match neutral reloads first and establish variance. In a fresh
   disposable Week 1 pair, screen 0/100 first and then
   0/25/50/75/100 one variable at a time with the other fixed at
   50. Arrange alternate home/away, fronts, and multiple skill
   and style matchups. Verify exact save diffs and active runtime
   seams. Freeze opponent COTR/COTA, both playbooks, CDTY, coaching
   staff quality, opening roster and injuries. Use matched seeds
   where controllable and blocked independent replicates otherwise.
   A factorial 25-pair map follows only after both single-axis
   responses hold. Use high/high and crossed corners to detect
   interaction and whether any loadout offers a blanket advantage.
   Rank qualification: cross pre-treatment native threshold
   quartiles with independent offense and defense quality quartiles
   (rushing line/HB versus front-seven; QB/receivers/protection
   versus pass defense), both fronts, and hand-built 0/99 and
   realistic elite/weak matchups. Classify within matched
   down/distance/field/score blocks before changing any slider.
   Same-slider effects must preserve native order with ties
   allowed. Compare weak/max to elite/neutral against the same
   offense, then elite/neutral versus elite/max and adjacent
   quartiles. Require no reversals on frozen gate comparisons
   with native gaps beyond the documented hard bounds. For full
   runs, report paired rank reversal rates and uncertainty, raw
   and adjusted gate histograms, saturation and actual nonzero
   dose by quartile. Require a weak defense at maximum focus to
   remain below an elite neutral defense in the matched aggregate
   run-stop and rush-efficiency comparisons when the parent has
   clear separation. If that fails or the parent lacks a reliable
   quality separation, cancel promotion and diagnose the cause.
   Permit credible near-ties to move. Look for a pressure benefit
   conditional on matchups rather than across mismatched schedules.
   Reject any broad concentration of benefits in the lowest
   quartile, sustained overload of elite defensive stat tails,
   or a style that improves both run and pass results across
   matchup groups at no visible cost.
3. Observe called runs and passes before resolution, all eligibility
   counts, stuff/run gain, clean/pressure and conditional escape,
   scramble, throwaway, sack, completion, INT, deflection, and
   gain distribution, with down/distance, role and formation flag.
   Break out pressure sacks per pressure event and per dropback.
   Keep pass/rush call rates distinct from credited attempts.
   Reconcile SCHD/BTES with BOFF/BDEF/BOLN, plus scoring and health.
   Report team differentials, 20+/40+ yard plays, third/fourth
   conversions, red-zone scoring, points, defensive EPA or success
   rate where available, and uncertainty for between-arm changes.
   Compare both fixed-opening and observed lineups to expose
   availability feedback. Reject any result that requires manually
   rewriting credited player stats or progression.
4. Before promotion, run paired league-wide 15/30-year offline
   audits using the accepted base as comparison parent and multiple
   plausible roster/coach-succession paths. Check annual, whole-run,
   mature-period and five-year drift under the existing audit.
   Use SIM-01 through SIM-08, SIM-10d, DEF-01/02/03, PLY-01/02/03,
   INJ-01/02, and RUN-01. Watch career/progression gates PRG-01
   through PRG-04 and corresponding RAT distributions. Stat-based
   development and awards can change through legitimate altered
   stats even when progression code is identical. Compare role
   distribution by position and regular-season performance
   triggers, opening/late quality, cohort maturity, injury and
   health. Hold progression formulas, injury policy, roster/draft/
   cap inputs and their current approved targets fixed. Offline
   projections do not replace authorized live short-run parity,
   15-year stability and final 30-year native validation.

Evidence and reproduction
-------------------------

Read alongside Defensive Strategy Research.md and Technical Guide.md.
From the repository root run the bounded matchup research probe.

  python -B "Franchise/Sim Stats/inspect_defensive_strategy.py" --matchup

Run from Franchise/Player Progression/Native Research using the
existing hash-checked native.py.

  python -B -c "from native import *; d(0x409400,0x185); d(0x409A22,0x100); d(0x409DD0,0x60); d(0x40A2D0,0x240)"
  python -B -c "from native import *; d(0x408650,0x180); d(0x408926,0x80); d(0x408DCA,0x55); d(0x404BC0,0xEC); d(0x404E20,0x108); cc(0x4056B0,0x408650)"
  python -B -c "from native import *; d(0x406142,0x55); print(sql(0x80A8D0))"

Existing runtime seam owners are Source/EfficiencyPatch.h,
Source/EfficiencyTrial.cpp, Source/PassingPatch.h,
Source/PassingTrial.cpp and Source/AllocationTrial.cpp. The present
work is a static and offline design review. It did not change code,
data, game files, saves or staging, and did not launch Madden.

