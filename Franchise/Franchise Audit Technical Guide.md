Franchise Audit Technical Guide
===============================

The Franchise Audit Checklist owns acceptance targets. This guide owns
measurement and investigation. Research owns provenance and each run
report owns actuals. Start with the relevant metric IDs, then check the
profile, year, phase, denominator and benchmark vintage.

Acceptance and drift calculations
---------------------------------
- v2.8.3 offline validation decision (2026-12-23): Before the next live 15-year progression tuning run, screen each candidate with matched 15-year and 30-year offline audits. Report both whole-run and mature-period results, five-year drift and uncertainty across credible draft/market scenarios. The 30-year offline result must clear the applicable modeled progression targets without unresolved sustained drift or important pool/slot failures; an isolated annual outlier is not a failure. Diagnose and refine a weak candidate before installing it. Forecasts are conditional estimates, not proof of native salaries, on-field stats, roster decisions, UI or 30-year release stability. Those require live checks; the 15-year live stability run follows an accepted offline screen, and final release validation remains a live 30-year run and manual checks. No numerical target changed.
- For an approved target use the original reference and unrounded limit.
  Relative tolerance: reference times (1 +/- tolerance/100). A tolerance
  in percentage points adds/subtracts that many points, not percent of
  the reference. Printed ranges in the checklist are rounded for display.
- Audit each available comparable period separately: Year 1, 2-5, 6-10,
  11-15, 16-25, 26-30. Use enough evidence for the requested period;
  record generated-player share. A passing mean cannot override a failing
  mature period. A hard violation fails immediately when confirmed.
- Whole-run summary: for every recurring seasonal measure with sufficient evidence, report the equal-weight arithmetic mean of all available complete comparable seasons (15 or 30 expected, including Year 1), with the actual season count, min/max and years outside the existing range. Normalize each annual count/rate first using its documented denominator; do not average the unequal-length period means. For a rate with a specifically mandated pooled denominator or rolling window retain that method; a full-run mean is supplementary. Mark partial runs as incomplete, not full-run passes.
- Drift: additionally use equal non-overlapping five-season blocks (Y1-5, Y6-10, Y11-15, then Y16-20, Y21-25, Y26-30); report earliest and latest complete block, change, and least-squares trend per five years using all annual observations for recurring rating counts, age, roster bands, cap usage and stats. Show whether the trend is rising/falling and toward/away from the target center. Flag sustained movement when three consecutive complete blocks move in the same direction and their first-to-last change is at least half the distance from the target center to the boundary approached; also flag repeated out-of-band comparable periods under the existing rule. Where a metric has no numeric center, show movement without imposing a new pass/fail cutoff. Treat this as a diagnostic, not a new tolerance or causal proof. Keep one-year outliers visible but do not retune solely for them unless a documented severe condition or hard violation applies.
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

Controlled prospective tuning workflow
--------------------------------------
Adopted after independent Sol review of SIM-034 (2026-12-23). This is an
experimental decision protocol, not a change to audit v2.8.3's acceptance
ranges. Trial65 is the provisional comparison parent, not release-approved.

1. Account for career flows by position group and age/service: rookie entry,
   club/FA status, rating-band crossings, time to first 90+, residence at
   90+/95+, downward transitions, market exits and right-censoring. Use the
   unchanged-position identity-matched annual transition denominator.
   Distinguish observed Week 1 rookies from unobserved pre-pick classes.
   Audit RAT-02 through RAT-08, PRG-02 through PRG-05, ROS-02. First test
   sensitivity of the exact compiled calculation on common actual inputs;
   measure final OVR/attribute and transition effects, not multiplier size.
2. Assess a candidate on 12 paired exploratory prospective paths. Same
   independent random draw within each parent/challenger pair; distinct
   draws across paths. Hold unseen archives out of fitting; realized-supply
   replay is explanatory, not prospective validation. Compare the existing
   model with the simpler age/OVR transition benchmark using equally
   weighted franchise/position outcomes, tolerance-normalized MAE, signed
   bias, predictive interval coverage/score and career flows where measured.
   Prefer the simpler model if >=10% lower validation error, or within 10%
   with comparable uncertainty, materially less complexity and no critical
   degradation. Limited current-regime data makes this provisional.
3. Finalists receive a fresh fixed bank of 32 prospective paths, expanded
   to 64 when sampling uncertainty can resolve a borderline decision.
   Report pooled full-run and mature-period results at 15 and 30 years,
   individual paths, equal five-year trends and sustained failures. As
   research screening criteria, seek >=75% individual-path clearance of
   each applicable core rating gate (RAT-02..05) at both horizons including
   the final five-year block, and >=50% joint clearance across all four
   core gates at both horizons. Report intervals for frequencies; inspect
   position misses, forced retention/trim, shortage and capacity events
   individually. Strong/weak stress cases are not random frequency samples.
   More model draws reduce sampling error; only unseen live tests and
   alternative model assumptions can reduce structural uncertainty.
4. Short-live experiment eligibility: predeclare falsifiable mechanism,
   primary transition metric and meaningful effect size; require meaningful
   direct compiled leverage, >=9/12 paired exploratory paths in the
   intended direction and no substantial unrelated guardrail deterioration.
   Conduct same-build A/A comparisons from identical verified checkpoints
   first. If native RNG cannot be synchronized, treat saves as experimental
   blocks, randomize branch order, repeat across independent states and
   estimate A/A noise. Do not claim same-seed causality. Six two-season
   pairs are a starting budget, adjusted to measured uncertainty. Pin
   game, database, receipt, save and companion hashes; archive immutable
   checkpoints, no user-save overwrite or artificial match correction.
5. Preserve draft recipes and FA768 during controlled progression tests.
   Collect full pre-pick classes when available and distinguish native
   generator versus observed selection/signing/camp outcomes. Investigate
   CAP-01/03/05, MKT-01/03/04, ROS-01/02 and INJ-02 separately: cohort
   headcount, matched veteran renewal/contract vintage and current-year
   hit, salary/cap growth, bonus/backload and concrete required-injury-fill
   affordability. Do not change bands or add reserve logic on descriptive
   evidence alone. Only advance to a new live 15-year trial after a
   candidate meets the existing audit criteria and research screening;
   live 30-year and manual acceptance remain unchanged (REL-01/02).
v2.2 starting tolerance notes
-----------------------------
These are living standards. Evaluate first, then change a limit only
with a recorded rationale. Do not widen a band simply to pass a run.

Ratings and team strength (RAT-07, TEAM-01)
- The measured 2026 opener is Reg2026 from Run-20261220-170913-27279,
  SHA256 fc27de23906431970f6f39de8440ac33f91ee0c9a0806bebe9a889f5615c371a.
  It contains 1,760 rostered clubs' players; include injuries and exclude
  signable free agents and prospects. It is distinct from the 1,759-player
  historical design shape. v2.6.0 splits position players (design 1695),
  kickers (32) and punters (32) into separate views; v2.6.1 makes the RAT-02/03/04 gates position-player-only, with K/P counts monitored independently.
  Normalize each group to its own design denominator; the combined 1759
  population remains a historical comparison only. Use the measured opener for the band drift
  screen and don't substitute the latest mature year's population as the
  reference just because it has more data.
- Week 1, same phase. Count all supported rating bins by position and
  role. For RAT-07 at 50-89 review absolute share difference exceeding
  max(2 points, 15% of opening share). Pool comparably; anchor strong
  and weak positions separately and investigate when the league mean
  hides a shortage. No automatic rating penalty for fringe players.
- v2.8.0: pool LT/RT, LG/RG, LE/RE and LOLB/ROLB for positional
  OVR/distribution reviews and use one common tuning profile per pair.
  Sum the existing reference count/min/max envelopes and both reference
  population sizes; each annual combined normalized count equals
  (actual paired count / actual paired room size) times the combined
  reference room size. Average annual normalized counts within each
  period. Show both natural-side counts/shares, age, skills and depth
  separately for diagnosis, not individual talent pass/fail. Keep
  actual positions for roster eligibility and all non-rating rules.
- For TEAM-01 use the stored overall after normal in-game refresh on
  all 32 clubs (TEAM.TROV). Baseline: 80/85/88 min/median/max and
  population SD 2.301; initial spread band is 75%-135% of opening SD.
  Score the exact 1.73-3.11 standard as stated. Report raw min/max and
  unit ratings. Do not widen the scale just to force a team into the 70s.

Draft supply and maturation (DRF-02, PRG-02, PRG-03)
- Treat entry recipes as pending; the mature target cannot tell us alone
  how strong a class should be on draft day. Track identities from the
  full pre-pick pool through signings, release and retirement.
- DRF-03 paired-position parity: compare DRPB.PPER and PDRP recipes
  first. For at least three full pre-pick classes, count on both sides
  before selections; compare entry OVR and attributes, rounds,
  signings, depth, cumulative opportunities and progression for like
  entry rating/experience. If only Week1 saves exist, count observed
  drafted entrants (PYRP=0, PDRO1-7, including signable FA) and label
  that selected/retained cohort, not a full pre-pick generator audit.
  Do not force identical realized counts or tune one side in isolation.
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
  PRG-03 applies to position players only (539 in the measured opener;
  264/142/60/14 at 80/85/90/95+, exact rates 264/539, 142/539,
  60/539, 14/539 times 100 with +/-5/5/3/2 percentage points).
  K (7: 6/6/1/1) and P (10: 6/2/1/0) are separate diagnostic cohorts;
  do not impose the position-player range on them. Historical combined
  rates are comparators only. Compare each natural position to its own
  reference distribution; do not apply league thresholds uniformly. Report original-entrant survival and attrition separately so good
  survivor quality can't hide too few surviving starters. If full-pool
  IDs are unavailable, don't claim a full original-class survival rate.

Participant age (PRG-04)
  - Use annual regular-season participants, not all rostered players:
    NFLverse PFR ID joined to players_nflverse.csv birth_date; count one
    player with positive total offense/defense/special-teams snaps in
    REG games in snap_counts_2021.csv through snap_counts_2025.csv.
    Age is integer age on September 1 of that season. Use each player's
    dominant position in that season (sum maximum offense/defense/ST
    snaps per game by position; ties retain first encountered label).
    T/OT -> OT; G/OG -> OG; HB/RB -> HB; DE -> DE; DT/NT -> DT;
    FS/SS/S -> S. Generic OL, DL and DB labels use the player metadata
    only if it resolves a specific OT/OG/C, DE/DT/NT, or CB/S group.
    Exclude unresolved groups, FB and LS from the comparative sample.
    Source: Rosters/Working Data/CareerStats (NFLverse snap counts
    and player metadata); 10,303 mapped position-player seasons,
    214 K seasons, 188 P seasons. Use equal annual mean weight, not
    playing-time-weighted age or the age of all active/injured players.
  - Madden: use the Post checkpoint PSNG.sgmp >0 for the matching
    SEYR (zero-based franchise season index, e.g. 2036 = 10), matched
    on PGID to a unique player (exclude Pro Bowl duplicates). Prefer
    Week 1 PAGE for matched players; for a midseason entrant use same
    season age if verified (no offseason rollover). Group natural
    position as in the checklist; separately report LT/RT, LG/RG,
    LE/RE, all three LB slots and FS/SS so differences are visible.
    Include participants even if they ended the year injured, released
    or inactive; never count a missing identity as retirement. Note
    unmatched records and any age or role mapping ambiguity.
  - Use equal weight for the five annual means in each complete period;
    for ten-year periods evaluate each five-year subwindow separately.
    Show each group's sample/count and its own goal, pass/fail, trend
    and annual outliers; no averaging away a failing group. For short
    periods use Not tested and report available annual diagnostics.
    Keep age 30+/33+, service 8+, first-renewal retention, career exit
    proxies, all-club-player age and starters separate as diagnostics.
    Retirement requires native evidence; disappearance is not proof.
    Age targets are population outcomes, not individual retirement
    triggers or targets for altering ratings irrespective of performance.

Elite and top-rated age (PRG-05)
  - Use distinct active club-rostered PLAY records at Reg Week 1;
    retain injured club players, exclude free agents and inactive IDs.
    Use PAGE and POVR from the same checkpoint; report 90+ and 95+
    separately, plus top 10 by OVR even when fewer than 10 are elite.
    At a top-10 cutoff tie use fractional weights for the remaining
    places; when fewer than 10 players exist use the available count.
  - Use RAT-05 pooled OT/OG/DE/OLB and separate other positions, with
    natural-side diagnostics; keep K/P independent. Show N, mean,
    median and age-band shares each season. Average nonempty annual
    cohorts equally by period; show empty cohorts explicitly, never
    treat their age as zero. Flag small samples and incomplete periods.
  - First crossing: match player identity across checkpoints, account
    for reused PGID, and report age/service at first observed 90+;
    exclude already-elite opener players from entry-to-elite analysis.
    Separate generated entrants and opening-roster survivors.
  - Compare OVR cohorts to the same 2026 base-roster cohorts. NFL
    performance cohorts must have comparable eligibility, roles and
    age-date definitions; use the 2021-25 reference where available.
    For QB, select top 10 qualified by season passer rating (14 attempts
    per scheduled game), regular-season BOFF (SEWT 25), joined to
    Week 1 PAGE or verified same-season age for midseason entrants.
    NFL reference from CareerStats/stats_player_reg_2021 through 2025
    and players_nflverse.csv, using age on September 1. Calculate
    passer rating from attempts, completions, yards, TD and INT with
    standard clipped formula, using fractional ties at the cutoff.
    For other roles use validated comparable performance/honors
    measures; label unsupported references Not tested. No numeric
    elite-age pass/fail range until targets are separately approved.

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

Punting rate measurement (SIM-09b/c)
------------------------------------
- Divide summed regular-season BKIC.gpya (gross) and gpny (net) by BTES.tspu. Decode gpny as signed 12-bit: 4095 = -1, 4089 = -7, 4054 = -42. Unsigned interpretation of negative punts can inflate net average. Trial48 verified against actual saved negative values; older unsigned results should not be taken as exact net rates.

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
For RAT-02/03/04, scale the position-player group to 1,695 and each of K and P to 32. Retain the combined 1,759 figures as historical context.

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
Use RAT-02 through RAT-05 for position-player acceptance. Compare each group separately:
position players, K, P. Show combined counts only for context. Equivalent
single-season scaled bounds: reference limits times that group's actual/
reference headcount, rounded inward. Independent roster legality and
specialist extra-player checks remain separate. K/P OVR counts are monitor-only; require production, age/retention or availability evidence before tuning specialists. Do not use excess K/P to
hide position-player deficits or tune unrelated player groups.
v2.7.1 RAT-04: normalized 99 OVR position-player acceptance range is
  3-7 per season (preferred 3-5). Apply the existing period rate and
  report annual fluctuations; 6-7 is allowed, not a separate target.
  Historical design center 3 and prior 1-5 range are retained as history,
  not current acceptance criteria. Do not expand other elite thresholds or
  compensate with specialists.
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
    Franchise/Player Progression/Native Research/Native.md.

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
- For MKT-05, extract signed original term (PCON), remaining term (PCYL), 
  position, player identity, signing route, prior use and signed cap/pay 
  schedule. A fresh deal requires coherent native first-year pay and 
  PCON=PCYL at the transaction checkpoint; do not count a surviving 
  Week 1 contract each year as a new deal. Preserve exact source and 
  route/position mapping. Distinguish drafted, undrafted, re-sign/extension, 
  RFA/tender, UFA/street FA and in-season deal cohorts; trades carry contracts.
  Compare equivalent event cohorts to the v2.8.4 original-term reference bands 
  (1/2/3/4+; exact lengths separately), full-run equal-season and pooled 
  percentages, rolling three-season pools, and annual counts. Report 
  Week 1 stock and remaining years separately. Sparse/unmatched route-role 
  cohorts and partial NFL roster coverage are descriptive. Record actual 
  asks, offered terms, accepted schedules and ownership eligibility from 
  verified traces rather than assuming rejected choices from endpoint saves.
  No quota or new hard release gate. See the canonical target table and 
  NFL Contract Benchmarks/Veteran Follow-up/WorkingData/Term Study report.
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

Native IR adjustment (CAP-03/CAP-05, measurement clarification)
-----------------------------------------------------------------
The native payroll calculation 700CE0 excludes players with INJY.INIR
set who are still members of the same club (753390) and includes TCP0
once. Audit both gross roster charges and the effective native charges:
effective = sum(club PCSA) - sum(verified same-club IR PCSA) + TCP0.
Use effective payroll for native cap compliance and CAP-05; record the
gross and IR exemption separately for realism review. Do not silently
exclude ordinary injured players or an injury reference whose current
PLAY.TGID differs. Flag the unmatched reference and any residual as
a separate transaction anomaly. This is a verified native measurement
clarification, not a new cap-usage tolerance or a policy approval.
For an injury retirement follow the retiring player's current team,
contract slot and injury row, and compare the signed roster with the
before/after cached TMSA. See SIM-020 CAP-03 follow-up in Franchise
Experiment History.md for the native path and known stale-row case.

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
    ID | Original target | Full run | Y1 | Y2-5 | Y6-10 | Y11-15 | Y16-25 | Y26-30 | Trend
    RAT-05 | 4-7 elite QBs | 6.0 | 5 | 5 | 6 | 7 | Not tested | Not tested | Rising

Findings:
    ID | Verdict | Trend | First period or year | Evidence | Next check
    RAT-05 | Review | Rising toward upper boundary | Y11-15 | Week 1 saves | Break out draft cohorts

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

