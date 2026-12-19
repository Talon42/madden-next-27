# Patch 6 schedule integration evidence

This is a development experiment, not a registered mod or installer input. The
existing game install, saves and installer are not part of the experiment.

## What is verified

- The canonical CSV yields 48 preseason and 272 regular games. Its division
  series, 8/9 home counts, one bye per team and divisional Week 18 pass.
- The new-franchise template in TERF member 3 has `SCHH` capacity 8,580,
  with 332 used rows (64 preseason, 256 regular, 12 postseason/Pro Bowl).
  The separate empty `SCHD` table has capacity **269**. Member 7 is a
  standalone 332-row schedule.
- In a fresh disposable stock franchise at regular-season Week 1, `SCHD`
  held **268 of 269** rows: all 256 regular games plus 12 placeholders.
  Thus dropping one preseason week does not free these slots. Keeping the
  stock single spare row needs **285 slots** (272 + 12 + 1). The serialized
  canary expands exactly 16 records without touching other TERF members.
- Native phase codes in the baseline: PRE=0, REG=25, playoff/Pro Bowl
  grouping 50/75/100/125/150. Weeks are zero-based. The first postseason
  placeholder is at week index 17. The canary gives regular-season group
  25 index 17, and shifts postseason placeholders one index later.
  This does not establish how the engine advances between phases.
- The stock REG Week 1 save contains `SEAI.SERW=17`, `SEAI.SEFP=17`,
  `SEAI.SNPW=4`, `SEAI.SNWP=4`. The member-3 default metadata is zeroed,
  so the game is setting these values independently of the schedule rows.
  Recheck all four in the canary and trace the engine's update before
  proposing a runtime change.
- The `SCHH` archive and stock `SCHH` save preserve template IDs. The
  active `SCHD` save instead uses the franchise's `TEAM.TGID`. Comparing
  all regular-season slots proved a stable 30/31 transposition in this
  stock setup. The tool derives the conversion instead of hardcoding it.
- `plan.py` has an engine-independent rollover prototype: retain the
  stock rotation, choose non-overlapping same-rank AFC/NFC opponents,
  alternate the hosting conference, and give each team one bye. Offline
  tests used the actual Patch 6 matchups and synthetic division ranks.
  This is not an in-game rollover test.

## Reproduce the canary

Create a disposable Patch 6 portable installation outside Installer_Source
with a new Saves directory. Save a fresh **stock** franchise at the start of
regular-season Week 1. Run from `Franchise/Schedule`, replacing the two paths
below with the disposable inputs. The scripts read those inputs and never
modify them, and canary output is restricted to a new file in this mod's
ignored `Local` directory.

```powershell
python -B validate.py
python -B native_probe.py '<scratch>/Saves/Saved/ScheduleStockReg.fra'
python -B test_schedule.py --stock-archive '<scratch>/data0/DB_TEMPLATES.dat' --disposable-save '<scratch>/Saves/Saved/ScheduleStockReg.fra'
python -B schedule_canary.py '<scratch>/data0/DB_TEMPLATES.dat' '<scratch>/Saves/Saved/ScheduleStockReg.fra' 'Local/DB_TEMPLATES-canary.dat'
```

Exit the scratch installation before applying the canary. Keep the exact
stock archive for rollback and replace only the scratch archive. Test a **new**
franchise, never an existing save. Restore the stock archive after the
experiment. This development utility must not be run by the installer and
its output must never be shared or checked into Git.

## Release blockers

Prove the native creation/rollover call paths, lifecycle ownership, phase
counters, and immediate schedule display. Verify Week 18 simulation and
playoff seeding plus at least two rollovers and a stock-save negative control.
Do not register the feature, declare a shipping manifest, or release the
archive canary as the solution. The project keeps the native start year.

## First live canary

Jacob took the disposable 2026 franchise through the conference championships.
The `Schedule2026SB` snapshot confirms all 272 expected regular-season
matchups, no extras or missing games, and 17 completed decisions for each of
the 32 teams. All ten playoff games before the Super Bowl have results. The
Super Bowl row exists at native phase 125, week index 21 with two valid teams;
the current `SEAI` row agrees with that phase and week. The row is unplayed
and the user could not simulate/proceed. This is not a schedule-capacity or
missing-matchup failure.

`SEAI.SERW` and `SEAI.SEFP` did advance to 18 automatically on the canary.
`SEAI.SNPW` and `SEAI.SNWP` remained 4 even though `SCHH` contains only three
preseason rounds. Fix the advertised/advanced preseason length too; missing
fixtures in a fourth week are not the same as skipping that week.

The read-only `Build-CodeProbe.ps1` diagnostic targets recognized Patch 6
code references on a development copy. It writes only a local diagnostic log
and must not ship. The diagnostic requires the scratch-directory guard, its
explicit marker, and the preserved gameplay DLL under its scratch forwarding
name. The season rollover and ownership gates remain unverified.



## Super Bowl trace and remaining risk

The scratch SQL dispatcher trace attached successfully and the failed Sim
click reached the native phase/week lookup at return RVA `0x1AD8B7`. No
schedule simulation/update call was observed after the click. The lookup's
function (entry `0x1AD890`) is a **frontend state-mask builder**, not the
simulation entry point; do not patch its return or bypass the state check
based on this trace. It maps regular-season week index `w` to `2 << w` and
wildcard phase 50 to `0x40000`; these collide at regular index 17. This is
a confirmed compatibility hazard, but not proven to be the Super Bowl cause:
the Super Bowl phase 125 maps to `0x200000` and all earlier rounds did play.

Next discriminators: compare stock Super Bowl UI behavior for the same
user-controlled team status; then identify the parent callsite of the
state-mask lookup. Probe it around the Sim click before changing any engine
branch. Capture can be made from the existing scratch Super Bowl save,
without touching the save or rerunning the season. Keep the original game
start year and preserve existing saves, including the two stock controls.

Raw traces are local scratch artifacts. The trace is not a release change.



### Play versus Sim follow-up

The third query trace shows Sim reaches `25F970` and the scheduled-game
count query at return `25D970`, then shows the menu again without recording a
result. The earlier return `1AD8B7` belongs to the storyline/UI path; it is
not where simulation stops. The manual Play attempt also fails, after a
different sequence: select date/time, read the fixture's teams (`345139`),
then enter game-setup queries. Both paths therefore reach schedule code;
neither symptom justifies bypassing a button guard. A later read-only build
logs the integer week/slot inputs at these exact sites and captures the
downstream return paths. It is built but not deployed while Madden is open.



### Bound slots and neutral venue

The fourth trace records `SEWN=21`, `SGNM=0` at native game lookup
`0x345139`, and the sim's unplayed-count query reads week 21 with status 1.
The inputs agree with the actual Super Bowl row. The normal game setup gets
past the fixture lookup, and the teams/time are copied to GINF. A confirmed
scratch-only branch experiment at `0x345174` skipped the Super Bowl-specific
neutral venue override; Play and Sim still produced no result. Do not keep
or ship that branch change.

The remaining discriminator is a stock Super Bowl control in the same
portable build, with the stock archive, no venue canary, and an independent
disposable save. Compare the full launch/sim call path before changing
other branch conditions. In particular, the 18-week season's week index 21
is stock Pro Bowl territory but a valid Super Bowl index in the modified
schedule; phase-independent tests for that week remain suspect, not proven.


### Stock versus expanded Super Bowl control

Paired captures are preserved in the ignored Local directory, with the same
diagnostic and no neutral-venue override. The stock capture finds one game at
week 20; the expanded capture finds one game at week 21. Both reach the
week/slot fixture read, write the setup data to GINF, and reach the phase/week
query at return RVA 315758. The stock path then reaches 30E72B, writes the
sim score to GINF at 004305 and SCHD at 345386, drops the unplayed count to
zero, and advances to Pro Bowl (week 21, phase 150). The expanded path
returns to the unplayed count, still one. It reaches none of those
score writes or the phase advance. The archived expanded save has not
been edited and remains paired only with the expanded test archive.

This rules out an empty cursor, wrong fixture week/slot, and an advance
failure *after* recording a score. Do not change postseason weeks or remove
the Pro Bowl based on the comparison. The remaining boundary is between
native game setup and entry into the stock simulation path. Inspect the
setup result and the phase/flags used to dispatch simulation before writing
a targeted change. A new user-assisted test should test a specific proposed
fix, not just repeat the existing Sim capture.

### OTIW cause confirmed; postseason advance remains blocked

Patch 6 template member 3 has OTIW capacity 672, initially empty. The stock
and expanded Super Bowl saves contain 32 teams per week for indexes 0–20,
but no index 21 row. V7 records the week-21 update for teams 21 and 25
returning 23 at 314C39; the same value reaches 307EF5 and takes the
307EFA failure branch for both Play and Sim. The disposable 704-row
candidate adds one zero-initialized week-21 record per team. It preserves
all 672 source rows; the new save is named ScheduleOTIWSB. This makes both
paths return zero and lets Sim write the score and mark the schedule row
complete. No existing save was edited. This proves the gameplay/setup fix,
not the native creation or rollover path.

After Sim, advancement still returns to the Super Bowl menu with no
regular week/phase write to enter the Pro Bowl. The stock season completes
its between-week refresh and reaches 348AA0; the expanded fixture reaches
an additional OTIW SELECT at 30D3EB during the between-week refresh. Its
bound values and result are not captured in V7. Trace the post-game path
and its return to 349467 before assuming more rows are needed or touching
the Pro Bowl. A separately named postgame save will allow inspection
without re-running the successful Super Bowl test.

### OWFW repair passes the Super Bowl-to-Pro Bowl transition

V8 showed OTIW read success at 30D3EB, followed by a missing-key return
23 from OWFW (SQL token WFWO) at 30D40E during the between-week refresh.
The table lives in data0/StreamedData.db, not the franchise save. It has
21 tuning rows covering 0–20. A scratch-only, checksum-validated candidate
appends index 21 using the stock Super Bowl row's tuning values. After
installing it, V8 logs the two Super Bowl teams' OWFW lookup success,
349467 refresh success, and SEAI advancing to week 22, phase 150. The
Pro Bowl matchup is present at slot zero, but Pro Bowl play/sim still
returns before a score. In the observed Pro Bowl attempts, setup reaches
3775FD and not the 315730 update that failed in the Super Bowl. Do not
assume the Pro Bowl needs either a week-22 OTIW row or an OWFW row until
its actual failing operation is identified. Season rollover remains
unverified. No production files or prior saves changed.

### Pro Bowl sim and offseason entry confirmed

The failed Super Bowl-to-Pro Bowl attempt had already generated 52 players
and 88 depth-chart entries per all-star team while leaving the current
phase unchanged. The retried transition generated another 52 players
and 52 depth-chart entries per team. The 104 extra depth-chart rows are
byte-exact repeats. The 104 repeated all-star player keys differ only in
morale and jersey. Repeated transitions appear non-idempotent; a fresh
season under the combined fix must be verified to avoid this state.

Native setup copies the two teams' PLAY and DCHT rows into PLGA and DCGA
(SQL at 458388 and 458418). These hold 110 player rows and 182 depth-chart
rows, respectively. V9 setup returned 19 in the duplicate fixture and
again with only the player table deduplicated (280 depth-chart entries
remained). SchedulePBClean restores 104 players and 176 depth-chart rows
in a new scratch fixture; setup then returned 0 with ready=1, wrote the
Week 22 Pro Bowl score, and updated SEAI to phase 175 (offseason). No
need to enlarge PLGA/DCGA or remove the Pro Bowl. The original and
other scratch saves remain intact.

Physical season rollover and the structure of the newly generated
schedule are separate checks. Entering the offseason is not proof of
either. Native first-season/rollover integration still needs verification.

### Year 2 rollover reaches postseason-to-preseason, not regular-season entry

SchedulePreseason4 confirms SEYR=1 and the active SCHD table contains 64
completed preseason rows across indexes 0–3, four per team. It is not an
empty or cosmetic fourth week. SCHD still uses the expanded capacity
285, and OTIW retains capacity 704 but starts empty. SEAI at the saved
boundary reads SEST=9, SEWT=10, SEWN=3, SBRW=4, SERW=0 and SEFP=31.
The user reports that moving into the regular season stalls. Do not
count SCHH's 544 regular-season rows as two generated schedules: they
all have SEYR=0 (the retained opening template plus archived results).

The native Year 2 preseason writes originate at 35FB93 using SQL at
478E60, followed by 35FBE3 and the season counters update at 3463DF.
The postgame advance call at 34947C returns success with target 4,
but no Year 2 regular fixtures exist in the saved active table.
That call may enter the post-preseason phase only; success does not
prove the separate regular-season generator ran. Locate its phase-10
entrypoint and result before changing the year rollover or schedule.
The production goals remain three actual preseason games and 17
regular-season games in 18 weeks with one bye per team, including
future seasons. The installer and all non-scratch saves remain intact.

### Year 2 paired seed control confirms why entry failed

Action 8 runs. The prerequisite actions, seed import, matchup construction,
and native solver succeed with the authored opening seed. The writer's
Thanksgiving update for week index 11/home team 10 and first missing
day-4 slot at index 2 return 0x17; neither is propagated. Replaying the
logged native deletion over the imported seed leaves exactly 42 rows.
After 243 successful inserts the active table is at its 285-row limit.
The next insert at 37494E returns 0x13; that propagates through 374DEE,
3726C2, 3489CE, 378759 and 37933D.

The control replaced only TERF member 7 with the same-length stock
schedule member, retaining member 3, its SCHD/OTIW capacities, and the
OWFW fix. Both Thanksgiving updates and all 16 day-4 updates succeed.
The pruning leaves 53 rows including 12 postseason fixtures; 215 new
inserts produce 268 total. The writer returns zero and the game opens
Year 2 Week 1. ScheduleYear2 verifies 256 regular games, 16 per team
across 17 weeks, exactly one bye each, no double-bookings, 12 native
postseason slots, and 32 initialized OTIW rows in the 704-row table.

The control is intentionally stock format, not the complete mod. Keep
the stock seed for rollover only; feed the authored opener separately.
Add the 17th regular game before counters and week initialization with
verified 272/18 and shifted native playoff slots. Separately supply a
coherent 48-game / three-week descriptor to the preseason path rather
than trimming a list built and sized for four. Neither action has been
shipped or validated end to end. Installer and live saves remain unchanged.

### Combined Year 2 calendar prototype: regular-season validation

Build-CodeProbe.ps1 -Calendar stages a separate disposable DLL, requires
the scratch directory and both FranchiseProbe.flag and
FranchiseCalendarCanary.flag. It preserves the stock rollover seed and
the existing OTIW/OWFW data. Both callsites passed native signature checks.
The combined DLL provides a dedicated three-round preseason descriptor
to the native writer, and separately extends the successfully written
stock regular schedule before native counters initialize.

The regular prototype is scoped to internal year 1 and uses TSDS ranks
from the known SchedulePBClean fixture, not production rank persistence.
It confirms the stock game counts, rejects already-existing matchups,
shifts all five native postseason phases, adds sixteen matchups, and
attempts rollback on insertion failure. SchedY2W18 proves it wrote 272
actual regular games, eighteen weeks, 17 games and one bye for all 32
teams, no double bookings, the Super Bowl at week index 21 and Pro Bowl
at index 22. The trace records both hooks installed and all 16 inserts.
The transitional donor's four completed preseason games are unchanged.
Native three-round generation is a separate pending check using the
same DLL with the earlier disposable Pro Bowl fixture.

No claim of release readiness: new-franchise 2026 injection, rank capture,
persistent franchise identification and multiple automatic rollovers are
not integrated or verified. Do not ship the prototype or edit old saves.

Y2Pre3 proves the native writer accepted the 48-row descriptor: each
round contains 16 games, all 32 teams appear once in each round, matchups
are unique and home splits are 16 clubs with two and 16 with one. The
preseason counter SBRW is 3. The user simulated those three rounds and
advanced with Y2Both. This independently proves 272 active games, 18
weeks, 17 per team, one bye, no double bookings and the same shifted
playoff fixtures. The game advances preseason at target 3. However the
regular-phase initialization reconstructs SNPW/SNWP from the stock seed
and resets those metadata fields to 4. A scratch-only counter fix is
built, not staged/verified, to read SBRW at regular generation, preserve
3 only when the expanded output succeeded, and reapply SNPW/SNWP after
native 3461D0. No existing save was changed. Live SHA before this fix:
0633B123CAA21D0007B32331F3C9C258CEE828C9E963791FEADE241C30646861.

Y2Count confirms the carryover fix live. Native action reads SBRW=3,
appends sixteen regular fixtures and returns zero updating SNPW/SNWP.
The new save is at Year 2 Week 1 with both preseason counters 3,
both regular counters 18, 272 regular fixtures, 17 games per team and
no double bookings. This finishes the staged Year 2 fixture experiment,
not the fresh-franchise and multi-year release requirements.

### Combined opening/rollover scratch build

The TERF archive retains native rollover seed member 7 byte-for-byte, and appends the authored 2026 seed as member 12. All 12 original members were re-read and verified unchanged from the single-variable stock-seed control. Only the year-zero import calls at 35FE42 and 3726B2 use member 12 and immediately restore the native member selector. The later schedule-generation call sites and postseason files remain unchanged from the prior scratch run. The x86 probe built with warnings treated as errors; neither the main installation nor any save was written. Runtime validation is still required. In particular, this development build still uses disposable fixture division ranks for its Year 2 extra matchups and must not ship.

### Correction: postseason limit is not a preseason counter

Fresh construction imported all 48 preseason and 272 regular-season 2026 matchups and naturally generated all 704 OTIW rows. Fresh2026off retained a 13-10 Super Bowl result but had SEAI phase 175 and week 21, while the Week 22 Pro Bowl remained unplayed. Native 348A40 sums SBRW + SERW + SNPW + SESW and passes the result as the exclusive bound to 348AA0. In this schedule those inputs must be 0 + 18 + 4 + 1 = 23; writing SNPW=3 incorrectly made target week 22 roll into offseason immediately. Removed the SNPW/SNWP override from both opening and later seasons. SBRW (3 in fresh preseason) and the 48 actual games are the preseason checks. The earlier Y2Count claim about SNPW/SNWP was incorrect. Do not resume full-season tests from the off-by-one save; use the pre-override Fresh2026W1 checkpoint. The main game and all saves remain unedited.

### Fresh-franchise postseason retest passed

Fresh2026PB, replayed from untouched Fresh2026W1 with the corrected probe, has all 272 final regular-season results and exactly 17 decisions for each of 32 teams. It recorded a 20–7 Super Bowl at week index 21 and a 38–10 Pro Bowl at week index 22, then entered native offseason phase 175 at week 22. No save repairs were used. OTIW populated all 704 rows. The 32 TEAM.TSDS ranks were still present in eight groups of four at offseason entry. The save also contains 272 completed year-zero regular-season rows in SCHH, distinct from the unplayed year-zero template rows. Earlier disposable Year 2 saves retained those completed rows, so an exact fingerprint of the finished 2026 matchups is a candidate for identifying modded franchises across restarts. The release still needs native rank capture before reset and a second natural rollover; the current scratch binary still has the old fixture rank list and is not a release build.

### Two natural rollovers with actual prior-season standings

The scratch probe captured all 32 TEAM.TSDS values before native year increment at 378411, requiring 17 decisions per team and a distinct team in each of eight sets of four. A new franchise is identified by exact completed year-zero 2026 matchups in SCHH; snapshots include results and season in a local identity key. No test rankings are compiled into this probe. Stock-format seeds still drive the native solver.
- FreshY2Pre: 48 games (16 in each of three weeks). After a full Madden process restart, FreshY2W1 verified that the persisted Year 1 snapshot was recovered, with 272 games, 17 per team, one bye, 16 equal-rank AFC-hosted additions, no nondivision repeats/doubleheaders, and the original playoff phase slots.
- FreshY3Pre: a distinct snapshot populated from actual Year 2 ranks. The save has all 272 completed Year 2 regular games and finals for all four Wild Card games, four Divisional games, both Conference Championships, Super Bowl and Pro Bowl. Year 3 generated 48 preseason games. FreshY3W1 confirmed 272 regular games, one bye and 17 games per team, 16 equal-rank NFC-hosted additions, 8/9 home splits, and native postseason boundaries. Year 3 identity used stable TGID values after franchise relocation changed a team name.
- No existing save file, main installation or installer was edited. These runs validate the scratch prototype, not installer integration. A stock-origin lifecycle control and release packaging still need separate validation.

### Stress test preseason kickoff times

StressTestTime (display year 2010, season index 6) contains 20 games at 22:00, 10 at 23:00, 3 at 21:00, and 15 unresolved 11-bit GTOD values (2047). Year 2 and Year 3 scratch preseasons already showed the same pattern. The stock-writer control SchedulePreseason4 had valid 19:00–23:00 values, concentrated at 19:00/20:00 with no 2047 values. The error is in the scratch descriptor, not year math or the regular-season solver: native 35FAE4–35FAEA indexes the descriptor's +0x0c array by home team solver index; the prototype supplied three bytes instead of 32. Native 35F950–35F98D resolves those values from TEAM.SGID to STAD.CYID to CITY.CTIZ. Corrected the prototype to provide all 32 active stadium timezone categories using the same lookups and to reject unknown categories rather than passing invalid data to the writer. Source and compiled output only: do not swap the running DLL or rewrite saved calendars during the stress test.

### Regular-season television slot feasibility

Patch 6 stock schedule data already uses Thursday (GDAT 0), Saturday (2), Sunday (3), and Monday (4). It stores Sunday/Saturday 20:30 as GTOD 1230 and Dallas Thanksgiving 16:15 as 975. Thursday and Monday 20:30 plus Saturday 16:15 can be represented by pairing the same day field and minute field; in-game sorting, Play Week/select/sim, and flags remain to be tested with the expanded density. Do not change the native seed slot pattern before the solver. Apply a post-generation timing pass only to the 272 regular-season games. Preserve the matchup, team IDs, game counts, postseason flags and all existing saves. Assign each slot to a distinct matchup, bring surplus special slots back to ordinary Sunday times, and leave at most one Sunday night game. Use Thursday night, Monday night (weeks 1–17), Sunday night (weeks 1–18), two Saturday games (weeks 16–18), and two extra Thanksgiving games for 60 distinct featured games. At least 13 games were available in each observed week, so game counts alone do not constrain this pattern.

Anchor the schedule calendar to 2026 plus season index without changing Madden's displayed start year. Use fourth Thursday of November and regular-season Week 1 in the Labor Day week (use official Week 1 if known). The computed Thanksgiving week is 12 for season-calendar 2026–2029 and 13 for 2030–2031. In 2026.csv the actual Week 12 home opponents are Chicago at Detroit and Philadelphia at Dallas. Preserve those matchups rather than randomizing them. All eight completed stress seasons have Detroit and Dallas at home in Week 12; test host anchors on the calculated week first and, if needed, swap the whole native host round with the actual Thanksgiving round before slot assignment. For example, the second Week 13 case in the stress sample has neither host in Week 13. A whole-round swap preserves each opponent and total byes but shifts their week numbers, so revalidate both rounds, dates, and any bye constraints before commit. Never force a lone home fixture into an occupied date. Do not change Year 1 calendar matchups to satisfy the timing layer.

Official reference: https://www.nfl.com/schedules/2026/by-week/week-12 .

### Christmas tripleheader

Offline holiday_slots.py schedules 13:00, 16:15 and 20:00 Eastern on the actual December 25 in the projected schedule year, preserving Madden's displayed year and choosing only matchups already in that week. Year 1 uses Packers at Bears, Bills at Broncos and Rams at Seahawks. It passed against the 2026 CSV and the eight completed seasons in StressTest. The regular-season television pass is not installed. Reserve the Christmas slots first; when on Thu/Sun/Mon, the 20:00 game occupies that night's primetime assignment. When Christmas is Saturday, its 16:15 and 20:00 games occupy the normal Saturday afternoon and night slots (the 13:00 game is the holiday addition). Test native Tuesday/Wednesday (not present in the stock schedule sample) for display and simulation before enabling those exact days.

### Minimum rest for TV and holiday games

The offline broadcast_slots.py planner enforces at least 96 elapsed hours between consecutive regular-season kickoffs for each team, using calendar timestamps with Eastern fall-back accounted for. It rejected the explicit 72-hour Monday-to-Thursday case and generated valid, 272-game plans for all eight completed stress-fixture seasons with no matchup changes. It treats rest as a hard constraint and returns no plan if it cannot satisfy both the required TV slots and the rest floor. The test suite also covers Christmas on all seven weekdays, the exact three Christmas times and Thanksgiving host protection. The planner is not hooked into game generation.

### Consolidated scratch build

The native BroadcastPlan.h planner compiled with /W4 /WX and generated all 272 games with a 96-hour minimum and the Thanksgiving/Christmas slots on each of eight actual completed stress fixtures. BroadcastPrototype.inl connects it to both new-franchise and later regular-season generation before the native schedule summary. It uses the existing 18 rounds, checks every unplayed regular-season native row, leaves postseason rows alone, and writes only an entire feasible plan with readback; use the rollback log if a write was rejected. It preserves per-game special metadata and orders regular slots by kickoff. The disposable DLL includes the 32-entry preseason timezone fix, validated standings capture, and the combined TV, holiday and rest changes. The new broadcast flag is scratch-only; no release/installer or existing save was changed. Runtime checks still needed: generated year-zero Phase 25, Week 12 tripleheader, Week 16 Christmas, Tuesday/Wednesday lifecycle in later seasons, and later-season preseason time ranges. Do not start long simulation until the first new week-one save confirms that the runtime actually applied the plan.

### Published NFL kickoff windows (scratch)

Published Eastern slots replace the initial requested approximations: Monday/Thursday 20:15, Sunday night 20:20, Sunday daytime 13:00 or 16:05/16:25, Saturdays in Weeks 16–18 16:30/20:00, Thanksgiving 13:00/16:30/20:20, Christmas 13:00/16:30/20:15. Only a Wednesday Christmas may force a subsequent Sunday 16:30 kickoff after the normal windows fail the 96-hour constraint. No separate international slot or venue overrides. All eight archived stress calendars and Python unit tests pass the updated planner. The isolated time-only postseason pass writes 11 native placeholders (four Wild Card, four Divisional, two Conference, one Super Bowl) before dependent summaries only when they are still unplayed. No GSTA, bracket, team, Pro Bowl or advancement changes. Native time pass and UI are not yet verified in-game; do not assume the fixture-only test verifies arbitrary weekdays in Madden.

### Calendar year presentation (scratch opt-in)

The authored calendar is already 2026 plus the internal season index. The user approved making schedule presentation match it, without editing the ongoing stress save. Year calendar calls are separately guarded: look for the 16 unplayed year-zero Week 18 source rows in SCHH and two exact 2026 matchups before replacing the 2004-based date or season text. The stock save has no such regular rows and falls through to native unchanged. The regular-season date anchor is the Thursday after Labor Day, as in the broadcast planner; preseason keeps its native August anchor in the modern year. No SEAI/SEYR/SSYE, draft age, historic stats, contracts or save bytes are modified. In older modded scratch saves carrying the authored calendar the schedule display can use the modern year too, without rewriting the save. Test the current-year label, Week 16 Friday Dec 25 and Year 2 progression in the game; this pass compiled but is not visually verified.

### Week 18 batch sim: player-award reserve

On the 2028 Christmas Monday schedule, Week 16 contains three Monday games.
Sim Season requests the correct inclusive raw week 17 (display Week 18).
The final Week 17 Monday score is committed, but its native award writer
returns 19 when AWPL contains 85 of 85 rows. The batch then stops before
fetching Week 18. Sim Week completes it, and expanding only the saved table
does not work: the loader reinstates the original template capacity.

The verified fix changes only DB_TEMPLATES.dat member 3 AWPL capacity, 85 to
133. The extra 48 empty 76-byte slots preserve TERF member alignment. The
2028 replay reached Wild Card with 272 completed games and 90 of 133 award
slots used, including Monday awards in Weeks 17 and 18. No schedule or
runtime patch goes with this fix. Database installer staging merges it into
the usual single-owner archive delta after CSV edits.

### Rollover standings index

The standings key, schedule, division order and 128-byte standings payload are unchanged. Fresh installs start with no standings file. At the first completed-season capture, Gameplay creates one Saves/ScheduleRanks.bin and appends fixed CRC-protected records to it. There is no migration, import, cleanup or fallback to the discarded per-season root files. No save schema change or installer bundle data is involved. Keep the generated index with Saves for existing franchises on the new build.

Local validation covers repeat captures, immutable season keys, recovery after a partial append, and lookup with obsolete root-only snapshots present. A live rollover on the new runtime remains to be tested.

### Player stats card year (19 December)

Team Management displayed 2008 Stats in Camp2030. Label by NFL season start (2026 throughout postseason in January/February 2027), not calendar year of game. A first candidate redirected VM command 0x80000009 at RVA 0x24ee8a (stats-base return); it compiled but did not change the card in TestSim.fra. Rejected and fully removed. The live schedule log showed correct 2030 on the other calendar paths, confirming the issue is independent of save age or season index.

Second live inspection found ASCII `%d Stats` at VA 0x81d884, unique immediate reference VA 0x55bdcd. Exact caller at RVA 0x15bdbd loads selected season byte, adds 2004, supplies the format, length and destination, and calls bounded formatter RVA 0x28f3d0 at RVA 0x15bdd3. Hook only this call; preserve the shared base-year VM command, stats lookup, native year/index arithmetic and all saved records. Guard the exact 30-byte call block and format literal, then translate 2004..2033 to 2026..2055 only for authored franchises using the existing calendar predicate. Complete runtime compiled and passed all prior regressions. Test and installer stage now pin Gameplay 1.7.4 SHA-256 1C97E96C745E69BBFA0B4D5BE5154DEF7F3BF3D9392E3FDFAE7203305F4ADDE2; all four selection profiles verified, zero roster cells changed from the prior stage. Live acceptance: Jacob confirmed the corrected card in the existing 2030 TestSim franchise. Runtime log independently recorded three `legacy=2008 display=2030` calls. Current and staged DLL SHA-256 matched. No save changes or installer rebuild.
