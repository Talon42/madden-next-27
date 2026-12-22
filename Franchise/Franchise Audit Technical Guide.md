Franchise Audit Technical Guide
===============================

The Franchise Audit Checklist owns acceptance targets. This guide owns
measurement and investigation. Research owns provenance and each run
report owns actuals. Start with the relevant metric IDs, then check the
profile, year, phase, denominator and benchmark vintage.

Acceptance and drift calculations
---------------------------------
- For an approved target use the original reference and unrounded limit.
  Relative tolerance: reference times (1 +/- tolerance/100). A tolerance
  in percentage points adds/subtracts that many points, not percent of
  the reference. Printed ranges in the checklist are rounded for display.
- Audit each available comparable period separately: Year 1, 2-5, 6-10,
  11-15, 16-25, 26-30. Use enough evidence for the requested period;
  record generated-player share. A passing mean cannot override a failing
  mature period. A hard violation fails immediately when confirmed.
- Flag drift when two consecutive comparable periods are outside the
  same approved band. Also flag three consecutive periods on the same
  side moving away from the target when the first-to-last distance
  increases by at least half the distance from target to that boundary.
  This is a review trigger, not a new tolerance. No such test for absent
  centers or insufficient samples. Use only recorded severe-season
  cutoffs; otherwise document and review the anomaly.
- For every row report acceptance separately from trend. Acceptance:
  Pass, Fail, Review, Not tested, or Not applicable. Trend: Stable,
  Toward target, Away from target, or Insufficient data. Monitor rows
  are diagnostic; Pending rows have no pass band. Sign-off requires
  applicable hard gates and mature targets to pass with required evidence
  and any material Review or Pending issue resolved or explicitly accepted.
- Suffixes split an existing metric (e.g. SIM-03a/b split SIM-03) without
  changing the underlying thresholds. Record the specific row in a report.
- RAT-07: use the same boundaries for overall and relevant supported
  0-99 attributes, by position and role. Normalize only when the game
  stores an attribute in different units, then document the conversion.
  Reconcile every distribution to its population. Keep club, FA and
  rookie populations separate, and show counts/shares for zero bins.
  The below-60 historical review band is aggregate; don't infer approved
  sub-band limits. The diagnostic limits come from the active ALL band
  rows of Database/Research/Rosters/Distribution/ratings.csv. Scale
  review envelopes to the population, not raw counts across years.

v2.2 starting tolerance notes
-----------------------------
These are living standards. Evaluate first, then change a limit only
with a recorded rationale. Do not widen a band simply to pass a run.

Ratings and team strength (RAT-07, TEAM-01)
- The measured 2026 opener is Reg2026 from Run-20261220-170913-27279,
  SHA256 fc27de23906431970f6f39de8440ac33f91ee0c9a0806bebe9a889f5615c371a.
  It contains 1,760 rostered clubs' players; include injuries and exclude
  signable free agents and prospects. It is distinct from the 1,759-player
  historical design shape. Keep existing approved 90+/95+/99 targets tied
  to that design denominator. Use the measured opener for the band drift
  screen and don't substitute the latest mature year's population as the
  reference just because it has more data.
- Week 1, same phase. Count all supported rating bins by position and
  role. For RAT-07 at 50-89 review absolute share difference exceeding
  max(2 points, 15% of opening share). Pool comparably; anchor strong
  and weak positions separately and investigate when the league mean
  hides a shortage. No automatic rating penalty for fringe players.
- For TEAM-01 use the stored overall after normal in-game refresh on
  all 32 clubs (TEAM.TROV). Baseline: 80/85/88 min/median/max and
  population SD 2.301; initial spread band is 75%-135% of opening SD.
  Score the exact 1.73-3.11 standard as stated. Report raw min/max and
  unit ratings. Do not widen the scale just to force a team into the 70s.

Draft supply and maturation (DRF-02, PRG-02, PRG-03)
- Treat entry recipes as pending; the mature target cannot tell us alone
  how strong a class should be on draft day. Track identities from the
  full pre-pick pool through signings, release and retirement.
- Compare generated rostered players in PYRP 4-7 to opening rostered
  players at the same experience. Reg2026 baseline has 556; at least
  80/85/90/95 OVR are 276/150/62/15. For the survivor-quality check,
  use opening rates times the actual mature rostered count, not times
  257 incoming prospects. Equivalently compare per 100. Example: 200
  mature rostered players imply about 22 rated 90+, not 11 or a fixed cap.
- Pool at least three comparable native draft cohorts from the same
  build; select one Week 1 observation per player per experience year
  and report each cohort's results too. Do not let more checkpoints from
  one class dominate: give comparable classes equal weight for the
  maturity verdict. Report both pooled player-season counts and number
  of distinct people. Check by position; for small rooms merge more
  cohorts and qualify the evidence rather than imposing exact quotas.
  The PRG-03 ranges apply to the combined mature population. Compare
  each position to its own reference distribution; do not apply the
  league thresholds uniformly. Report original-entrant survival and attrition separately so good
  survivor quality can't hide too few surviving starters. If full-pool
  IDs are unavailable, don't claim a full original-class survival rate.

Free-agent supply (MKT-02)
- A position means a single natural game position, not every 80+ player
  league-wide and not all offensive linemen or all defensive backs added
  together. Count healthy signable 80+ players in each eligible group;
  exclude K/P, unsigned rookies/draft prospects and inactive IDs.
  Track 90+ and previously cut players separately. Use the same group
  and definitions at Week 1 after cuts as at camp.
- Three or four at one position prompt review; five or more at camp
  holds sign-off until confirmed. Fail if that position still has five
  or more at Week 1. If resolved, document the camp spike and whether
  players signed or just became ineligible. One elite QB unsigned is
  still worth investigating. Check league cap space, roster demand,
  AI usage, injuries and recent cuts before changing prices.

Individual production and health (PLY-01 to 03, INJ-01)
- Pool at least five comparable full regular seasons. For player
  milestones evaluate the annual mean using the larger of 1.5 players
  or 25% of the NFL anchor as tolerance, with a floor of zero. Use
  exact arithmetic, not the display-rounded endpoints. Don't score
  single seasons or force rare milestone quotas. Kicking/returns are
  separate until workload and the rules eras are aligned.
- Use healthy natural opening-week starters and match NFL eligibility
  (opening snap leaders), 17-game opportunity and position. Apply the
  stated wide ranges to league-level all-cause availability; require
  adequate longitudinal coverage. Report QB, RB, OL and other positions
  separately; position-specific thresholds and injury-only conclusions
  stay open until matched injury evidence exists. Do not reclassify
  benchings as injuries.

Defensive stats, fumbles and finance sampling (v2.3)
---------------------------------------------------
Team defense: pair each club's game with the opponent by season and
game ID, not just league totals. Use opponent points, pass and rush
yards and third-/fourth-down results for allowed yards and stops.
Keep total scoreboard points allowed separate from points surrendered
by the defensive unit when return scores matter. Compare team sacks
and defensive interceptions with the opponent's times sacked and picks
thrown. Defensive sacks/interceptions at league level are the other
side of SIM-05 and do not require separate inflation or duplicate votes.
For team dispersion use rates and per-team p10/median/p90. For players
use tackles (gdta), sacks (glsk), interceptions (gsin), passes defended
(gdpd), tackles for loss (gdtl), forced fumbles (glff) and recoveries
(glfr) in BDEF, and the corresponding PSDE totals. Compare equivalent
definitions, minimum opportunity and 17-game exposure.

Fumbles are recorded. BOFF.gufu/PSOF.sufu are player fumbles; keep them
distinct from team BTES.tsfl (lost), BTES.tsfu (total fumbles) and
BDEF.glff/glfr (forces/recoveries). Count by role and use appropriate
touches or plays for rates; do not infer player lost fumbles if the
table doesn't support attribution. Example: this trial's 2040 regular
season reconciled 769 BOFF fumbles to 769 team fumbles, 404 team fumbles
lost and 404 opponent recoveries in the team totals; defenders had 495
forced fumbles. These are recorded outcomes, not NFL target rates.
Exclude playoffs; investigate mismatches by game, including sacks,
returns and team-only events before declaring a counting error.
Draft note: the release spec always removes fullbacks. Expect zero
natural fullback prospects in every generated class sampled; internal
formation compatibility slots are not players. This is an acceptance
requirement, not proof a particular installer includes the feature.

Finance depth: use Years 1, 5 and 15 for tuning. Include Year 30 for
applicable cap, payroll, and contracts. The simulator stops at the
final Post checkpoint before another offseason; for owner accounting
use the last fully closed ledger (usually Year 29 in a 30-year run).
Verify which ledger is closed, state its actual year, and do not treat
the unclosed Year 30 ledger as a financial bug. If available, run the existing read-only finance summary for
cheap anomaly detection across all years. It does not require manual
contract reconciliation every year. At each selected checkpoint, scan
the 32 team totals, then choose 3 clubs with tight, middle and ample cap
room and about 8-12 representative contracts across the league. Prefer
matched positions/overall tiers across years, include a rookie or
minimum deal, a middle-tier veteran and a premium veteran, and cover
re-signing and UFA. Add an in-season or release/trade case if the change
touches it. Only expand to adjacent years/affected clubs on a failure,
breakpoint, suspected overflow or finance change. For owner annual
reconciliation use the selected year's closed ledger, or report the
latest actually closed ledger if the final Post save precedes close;
label that year and any remaining missing coverage.

Demands versus deals: compute a same-tier/reference ask using the
active SADP curve, current overall/position, service floor, phase,
and cumulative native SLIP growth. Confirm with a few actual screens
or valid demand records at early/mid/late checkpoints. Keep Expects,
wanted total/bonus/years, prefilled offers, actual offers and accepted
contracts separate. Check service floors and offer ceilings for the
active season, not the opening price on all deals. A change in player
ratings/role or competing bids is not pure inflation. Where interpolation
or negotiation effects are not verified, record Review rather than
claiming an exact predicted offer.

Pays versus cap: for selected signed deals compare nominal base pay,
prorated bonus, term, total and annual cash/cap schedule to accepted
terms, saved fields, payroll and the next season. Validate current
and future penalties on the sampled cut/trade. Market realism uses
signed AAV / contemporaneous cap and salary/bonus/term by role; the
same scale for cap room, ask and accepted AAV is useful for comparisons
but does not make the amounts interchangeable.

Owner expenses: at each selected closed year reconcile cash/ledger,
then compare corresponding quantities and unit prices on the sampled
clubs. Separate player cash costs, staff deals, scouting, stadium
maintenance/upgrades and other operations. Check a like-for-like cost
against its actual configured schedule and explain changes from payroll,
contract terms, purchases or upkeep changes. Review steep trends and
unexplained flatlines; don't apply 6% to every expense category.
Separate the one-time owner price modernization from annual cap and
salary-demand growth. If native escalation or a category is unknown,
record Not tested/Review and leave its numerical growth target open.

v2.4: Quick scan and consistent run reports
------------------------------------------
Do not turn failures into targets. Changing a target requires an
explicit recorded decision, reason, and checklist version update.
Keep the original target alongside any experimental setting in reports.

Annual pass over existing saves only: take one comparable Week 1
checkpoint per year for cap, team payroll, cap room, current/next
penalties, roster population by position and quality free agents.
Use the existing finance summary or save readers where the field is
supported. For owner cash, revenue and expenses use closed ledger
years only. Record the data coverage and phase; never substitute an
unclosed final-year ledger. Escalate surprising years for the detailed
matched-contract and expense checks; keep routine deep samples to
Years 1, 5 and 15 for tuning and include Year 30 for release.

Small-band RAT-07 watch: for a nonzero 2026 opening share below 5%,
multiply the observed period share by 1,760. Review if this equivalent
count is at least 1.5 times the opening count AND at least 10 higher
in two consecutive comparable periods. Example: 25 in the opener
needs at least 37.5 equivalent players. A zero baseline has no ratio;
report persistent appearances separately. This is a review trigger
in addition to the existing general tolerance, not a hard failure.
The 1,759 design denominator still applies to the scaled elite gates.

Keep three separate ratings views: the full generated pre-pick
class at entry, rostered generated players in pro years 4-7 with
attrition reported separately, and the whole mature league in
Years 15-30 with inherited/generated share. Year 15 is an initial
mature check, not evidence for Years 16-30. A good mature result
does not establish appropriate entry ratings or development.

1. Set up the audit
-------------------
- Record build and test scope: commit or diff, installer/runtime/bundle
    and database hashes, seed and opening roster, source year, save IDs,
    options, schedule, difficulty/sliders, control/delegation, run mode,
    active trials, known exceptions and benchmark versions. Do not mix
    saves or targets from different builds. Mark any intervention such
    as a manual hire, resumed run, code change, reseed or imported draft.
- Record the same baseline and candidate cohort. Freeze salary tables
    when tuning talent; hold roster/strategy fixed when testing sim logic;
    isolate incoming talent from progression. For disputed changes use
    independent runs or matched A/B replays; one season is not the verdict.
- Use a 15-year lean run for tuning and detecting mature-roster drift.
    Compare opening year, years 2-5 (renewal waves), 6-10 and 11-15
    (generated-player takeover; verify cohort shares). Before calling
    franchise done, run a clean 30-year career on the release-equivalent
    build; also report years 16-25 and 26-30. Keep the final Post save.
    A normal final Post checkpoint intentionally has no later offseason.
- Keep Camp, Reg and Post for each year. Also get targeted checkpoints
    only where needed: preseason W3 and regular W5/W11/W18 before/after
    awards; completed playoffs, owner close, before/after coach hiring;
    full pre-pick draft pool, draft results, re-sign, UFA entry/close,
    final cuts and Week 1. Capture opening Camp separately if the lean
    tool does not archive it. Keep the log from each game session used.
- Check continuity in the journal and save data: correct year and phase,
    all expected checkpoints, no stale or missing overwrites or mislabeled
    saves; verify hashes where available. Record where evidence is missing.
    Do not credit a rollover from a screen label alone. A save from
    Training Camp must actually contain the new year and Camp phase.

2. League and team Quick Sim
----------------------------
- All 32 clubs complete the intended 17 games (272 games, 544 team
    games) with byes, playoffs, Pro Bowl, schedule rollover and overtime
    behaving normally. Validate home/away balance, divisions, standings,
    seed/tiebreak and playoff eligibility, not just game count. Reconcile
    game scores and team offense/defense totals to player event totals
    and expected accounting identities; record legitimate exceptions.
- Pool regular-season rates with like denominators and report per-year
    trends plus team distributions (p10/median/p90, range and spread).
    Pass plays include sacks; completion, INT and YPA use attempts,
    sacks use dropbacks. Treat kneels/scrambles and gross vs net alike
    on both sides. Normalize shortened years to per-game or 17-game
    rates where valid; never pool playoffs into regular-season baselines.

For SIM-01 through SIM-10 use the checklist values. Pool raw numerators
and denominators; do not blindly average season percentages.

- Also track passing/rushing TDs and red-zone TD rate, fumbles, fourth-down and long FG volume;
    report FG make rates by distance, average attempts and blocks, punt
    returns/touchbacks, return volume and scores, turnovers, penalties,
    special teams, possession and scoring by quarter. Benchmarks and
    denominator notes: Franchise/Sim Stats/Technical Guide.md and
    Database/Research/Rosters/Sim Trait Evidence.md. If a metric lacks
    a matched reference, record REVIEW rather than inventing a limit.
- Check variation between clubs and years: team offense versus opposing
    defense, extremes, score margins, parity, win and playoff turnover,
    and pass/rush mixes. Check actual call shares against HC COTR and
    coordinator profiles; RB share against CRBT after isolating games
    with both primary backs available. Verify generated and retired-player
    coaches get valid profiles; defensive aggression remains 50 where
    that build specifies it. Quick Sim alone cannot certify played games.

3. Player production, usage and availability
---------------------------------------------
- Compare both totals and opportunity-adjusted distributions by position:
    QB att/cmp/yds/TD/INT/sacks, rushing and starter vs backup shares;
    RB attempts, yards, TDs, receiving and workload splits; WR/TE/RB
    targets if available, catches, yards, TDs, shares and concentration.
    For offense, include both mid-tier players and the top tail.
- Compare DL/LB/DB tackles, TFL, sacks, interceptions, passes defended,
    fumbles and positional allocation; OL sacks allowed and pancakes
    where game definitions are usable (no claimed direct NFL comparison
    without equivalent charting). Compare FG makes/attempts by distance,
    punt gross/net, kickoff and punt returns, return TDs, and K/P workload.
- Measure mean annual counts, yearly ranges and extreme-season frequency,
    not ceilings or quotas. Use PLY-01 through PLY-05 and verify an
    extreme can occur without being routine. Compare kickoff returns
    within the same kickoff-rule era.
- Check QB/RB/WR/TE and defender usage by depth and quality, including
    starter attempts and backup participation when a starter is unavailable.
    Check redistribution of former FB assignments to RB/TE, with no phantom
    carriers/receivers, duplicate player assignments or inflated totals.
- Compare 17-game availability for healthy opening starters by position,
    using matched role/age cohorts. Track injury-supported time missed,
    new injuries, IR placement/return, duration and depth substitution
    separately from all-cause games missed. Weekly snapshots are required
    for incidence/duration; end-of-year INJY is prevalence only. The INJ-01 reference is all-cause, not injury-only. See
    Database/Research/Rosters/Durability/Starter Availability.md for
    coverage and caveats. Do not add new positional injury mechanics.

4. Ratings, rosters and team strength
------------------------------------
- Compare the current, verified 2026 opener and multi-year rostered
    counts to the target, using the same phase and denominators. Club
    rosters include injured players; separate active/IR, signable FA,
    draft prospects and inactive IDs. Report actual counts and rates,
    role and position p10/median/p90, mean/SD, age, starts, rookie and
    prime cohorts, and movement across bands. Verify stored OVR against
    native refresh; distinguish genuine attribute changes from recalc.
Read the full-range OVR reference grid in checklist row RAT-07.
Use RAT-02 through RAT-05 for acceptance. Compare exact counts as rates
at the reference and actual headcounts. Equivalent single-season scaled
bounds: reference limits times actual/reference headcount, rounded inward.
For a period, use the total qualified player-seasons and total counts;
for RAT-05 use the period mean of the annual absolute QB counts. Pin the
post-reassignment 2026 baseline. Historical FB counts are not targets in
no-FB builds. See Database/Research/Rosters/Distribution/Study.md.

- Compare QB vs CB/S balance, WR/TE vs coverage, OL vs rushers, and
    kicker/punter tails across cohorts. Compare starter/depth profiles,
    key attribute percentiles, physical plausibility and gaps at the
    real depth slots (including CB/WR replacements). Don't evaluate
    median OVR alone or use base roster rookies as generated-player evidence.
    If the opening roster changed, rerun the deterministic converter from
    original source, validate by-position mobility baselines and recompute
    native derived fields after final assignment. See Rosters/RERATE.md.
- Confirm believable team OVR separation (weak clubs can rate in
    the 70s; elite ratings achievable without an implausible roster).
    Track offense/defense/special teams strength, OVR vs wins and the
    across-team spread; use actual lineup inputs, not averages alone.
- Inspect roster minimum and max rules at cuts and Week 1; flag a
    team below required active overall/positional minima, invalid or
    duplicated IDs, unhealthy starters and impossible lineup assignments.
    Track roster counts including IR separately. Don't enforce an
    artificial always-53 requirement or trigger mass releases on recovery.
    Check trades, cuts, FA signings, depth churn and specialist glut.

5. Draft, progression and careers
---------------------------------
- Capture native pre-pick pools in multiple early/middle/late seasons,
    including at least two generated-heavy years. Verify count and
    position mix, quality/rank bands, height/weight/speed archetypes,
    eligible age/identity, and continuity from scouting to pick/sign/camp.
    Match prospect IDs between PLAY and DRPL and across stages; verify the
    baseline 224 pick slots over seven rounds, accounting for pick trades.
    Apply DRF-01 to every generated class. Diagnostic planned allocation is +4 CB, +3 TE, +2 WR, +2 DT per class instead of FB.
    Camp counts signed/retained rookies, not all generated prospects.
- Compare projected and actual picks with known post-scouting ratings
    by round. Top picks should generally be strong with occasional
    meaningful misses; track p10/p50/p90, elite supply and late gems.
    Do not treat an imperfect projection as a career bust or enforce
    uniform incoming OVR. Report trades/skipped picks, unsigned
    prospects, rookie deal/floor/cap and year-1 role versus round.
- Track generated cohorts at entry, years 2-4, prime and decline.
    Separate incoming scarcity, awards, injuries, cuts and retirement.
    Inspect peak age, time to starter/85/90, attrition, p10/median/p90
    of yearly change and sustained oversupply/shortage by position.
- Verify awards exactly at the aligned checkpoints (preseason W3,
    regular W5/W11/W18 and the documented playoffs), with no extra
    W17 award. Check performance scoring/thresholds/attribute packages,
    cumulative gains across checkpoints, native OVR refresh, ordinary
    seasons without inflated gains, legitimate regression and separate aging.
    Check older productive players can remain effective, and rule out
    scouting, game stats or draft input as the cause before retuning.
    See Franchise/Player Progression/Technical Guide.md and
    Database/Research/Progression/Native.md.

6. Contracts, cap and owner finances
------------------------------------
- Use CAP-01/02 for cap, growth, offer limits, floors and RFA tiers.
    Confirm native rounding and check re-sign, tags, tenders and rookie
    pool pricing against the pinned profile. No retroactive repricing. Check game store/display with signed,
    zero, near-threshold and billion-dollar inputs; show $2.13B rather
    than $2132.21M without changing the value.
- Reconcile base salary, prorated bonus, cap charge, roster payroll,
    current/next dead money, cap space and prior/next-year obligations.
    At settled checkpoints, team payroll = sum of active cap charges
    + current penalties once; cap room = league cap - team payroll.
    Include re-sign, UFA, in-season signings, tags/RFA, rookie deals,
    trades/releases, incentives only if supported, and over-cap response.
    Check per-year totals and for wrap, truncation, resets or wrong units.
- By position and quality tier, compare newly signed cash AAV, base/
    bonus/term, first-year cap hit, cap share and spread at floor/mid/top.
    Compare cap-share denominators to the same NFL benchmark and separate
    rookie deals, existing contracts, re-signs, UFA and in-season deals.
    Avoid judging salary curves by names or absolute nominal late-year
    dollars, or confusing offer prefill with asking price or final deal.
- For CAP-05, divide the sum of all rostered player cap hits and verified
    current-year dead money (counted once) by the combined cap of the 32
    clubs. Use Week 1 and report each season plus the rolling arithmetic
    mean of three consecutive valid seasons. A single-season miss is
    for review only. With fewer than three valid seasons, report annual
    usage but mark the rolling target Not tested. Do not fill gaps with
    a cached team total if CAP-03 does not reconcile. Report player-only
    payroll separately. This is cap accounting, not cash spending or
    average annual contract value. Treat rookie pay as a separate input.
- Check cap utilization and room by club/year (median, p10/p90, tails,
    over cap, under 5% room, dead money, payroll by position). Track
    85+/90+ unsigned before/after UFA, cuts and Week 1, duration and
    in-season deal discount. Explain team need, price, ratings supply or
    cap compliance before changing salary bands. Elite QBs repeatedly
    unsigned or cut solely to sign roster filler are a review trigger.
- Reconcile owner cash independently of player cap: prior cash + real
    income - booked expenses = closing cash, with documented adjustments
    and storage precision. Sample all teams by year: shared revenue,
    attendance/ticket and other sales, staff/scouting/player expenses,
    stadium upgrades/upkeep/debt, losses, negative balances and recurring
    insolvency. Recheck first year, renewal waves and highest years.
    Shared revenue uses the outgoing year's cap and $50K owner units;
    player pay fields often use $10K units. Do not compare the last Post
    save's unclosed ledger to a closed year. The selected price uplift
    of 70.06% was one-time, not 6% annual owner inflation. Sources:
    Franchise/Budgets/README.md, Franchise/Budgets/Technical Guide.md,
    Database/Research/Budgets/OwnerAccounting.md and Negotiations.md.

7. Staffing, playable modes and release smoke tests
----------------------------------------------------
- Count one coach per club/role (4 roles, 32 clubs) in next Camp/Reg.
    Separate fully manual user vacancies from CPU/delegated vacancies
    via OWNR.CFUC/OFSI. Track retirements, transfers, replacements,
    duplications, zero/invalid contracts, salary/term and generated
    identities. Log successful fallback separately from normal hiring;
    verify hires persist. Test no available coach for both CPU and
    manual user control; no forced hire on a manual team.
- On the release build, exercise a fresh franchise and supported
    existing saves, load/reload/resume, owner and non-owner where
    supported, user and CPU hiring, lineup/IR prompts, training camp,
    franchise team management, depth chart/formation subs, contract
    screens, coaching sliders, scheduling, year label, career stats/
    awards, edit player and late-year rollover. Verify the actual
    installer/package and runtime markers; local test success is not
    proof a release build contains the feature.
- Verify the permanent fullback removal in roster positions and menu lists,
    no FB minimum or Pro Bowl ballots, valid offense and special teams
    formations (including onside and substitutions), correct returner
    and backup blocking order, and full-pool draft / Quick Sim checks
    above. Play representative games and validate active participants.
    Cross-reference Fullback Removal/README.md and Playbooks/Technical
    Guide.md. Do not claim lean saves cover these in-game checks.

Additional diagnostic definitions
---------------------------------
- Draft and development: separate observed advance checkpoints from
  inferred change. Group actual picks by round and position, track entry
  percentiles and shares reaching each grade at fixed career ages, and
  report peak/exit counts and the still-active cohort. Track retirement,
  cuts and missing IDs separately. Use multi-cohort results, not just a
  current cross-section; early starts may reflect opportunity, not talent.
- Team strength and parity: use a consistent opening rating snapshot
  and compare offense/defense/special teams across clubs. Report team
  OVR vs regular-season win rate, playoff retention, repeat champions
  and consecutive losing seasons; filter for league schedule/cohort
  changes. These are diagnostics until TEAM-01/SIM-11 are calibrated.
- Owner health: compute operating profit/revenue each year by club;
  report share of loss-making clubs, longest consecutive losses, negative
  cash and cash/annual expenses, staff/scouting and player expenses as a
  share of revenue, plus cost and upkeep vs club cash flow. Compare nominal
  and cap- or revenue-normalized values; report distribution, not just
  league total. A balanced ledger alone does not establish a healthy economy.
- Severity: when a row has insufficient coverage (such as missing
  pre-draft pools or missing injury logs), distinguish Not tested from
  observed failure. Do not infer lost trips, injuries or hires from
  missing log entries after a restart.

8. Run report format
--------------------
Default to a brief chat verdict: what passed, what drifted, and the
next useful test. Use the checklist internally; do not create a saved
report unless requested. The two tables below are the optional format
for a saved report. Store it with the run, not in the checklist.

Required header for a saved report: exact checklist standard version
and build identifier, plus seed, season range, retained checkpoints,
control settings, sources, limitations and actual evidence coverage.

Period comparison:
    ID | Original target | Y1 | Y2-5 | Y6-10 | Y11-15 | Y16-25 | Y26-30
    RAT-05 | 4-7 elite QBs | 5 | 5 | 6 | 7 | 8 | Not tested

Findings:
    ID | Verdict | Trend | First period or year | Evidence | Next check
    RAT-05 | Fail | Away | Y16-25 | Week 1 saves | Break out draft cohorts

This is an illustrative row, not a run result. Use actual measured
values and sample sizes; state per-season vs pooled values, normalized
headcount and numerator/denominator. Keep record of approved exceptions.
A 15-year report marks later windows Not tested. A healthy career
average never overrides a failing mature period. Report cheap annual
exceptions rather than listing 30 years of values in the summary.

Read-only tools: Franchise/Simulator/README.md and Technical Guide.md
(lean run, strict offseason audit and finance summary);
Franchise/Budgets/Tools/README.md (ledger and market);
Database/Research/Draft Class/TECHNICAL.md (pool and picks);
Database/Research/Rosters/Distribution/Study.md (full rating grid);
Database/Research/Coaches/TECHNICAL.md (staffing and coach profiles).
Use the current documented data readers. Do not install, stage, modify
or discard evidence as part of a checklist run.
