# CPU depth-chart refresh: Patch 6 investigation

> Development chronology. The released module is documented in the [feature guide](README.md); the canary and trace builds below are not installer payloads.

**Related native research:** [PIMP, stamina, injury and toughness](../../Database/Research/Rosters/Durability/README.md) recovers the importance calculator. PIMP does not read the depth-chart slot directly. It depends on stored Overall, actual club membership and position-group means. Injury and fatigue can change availability independently. A depth-only reorder may leave importance unchanged if the calculator inputs remain identical; exact refresh timing after a manual reorder remains an open runtime observation.

## Observed in saves (read-only)
- Before and after the Bears' manual Reorder, player records were unchanged. Five chart slots changed and eleven stored TEAM ratings refreshed; Bears OVR/OFF/DEF changed from 70/70/76 to 89/90/87.
- From preseason Week 1 to Week 2, only the Titans refreshed their team ratings. Their player membership and three chart slots also changed. This does not prove exactly what triggered their refresh.
- In `ovrsave`, the 32 head coaches split into 31 with `CFUC=0,CFRR=1` and one with `CFUC=1,CFRR=0` (TGID 24). A future mod must check ownership explicitly; it cannot assume that a preference flag always separates human and CPU teams.

## Native path located offline
Addresses are RVAs in the decoded local US Patch 6 snapshot. These are static findings, not an executed mod or trace.

1. The depth-chart menu dispatcher calls `257DA0` from `2580D1`. The selected team and table IDs are obtained from menu state. The wrapper calls `2EE600` and, only on success, calls `308E90` for that team. Do not call the menu wrapper from Franchise: its selected-team globals may be stale.
2. `2EE600` deletes the target team's existing rows from the supplied chart table then calls `2EDA00` for the native rebuild. Since the delete comes first, do not experiment with this helper in a release or on a valuable franchise. Establish failure/recovery behavior first.
3. `308E90` uses `308C00` to compute ratings from PLAY/DCHT and then updates TEAM by TGID. The update writes TRQB, TRRB, TWRR, TROL, TRDL, TRLB, TRDB, TROF, TRDE, TRST and TROV. These are exactly the fields refreshed in the Bears comparison.
4. Franchise's native batch wrapper `31FE00` selects head-coach rows from COCH filtered by team ID range and CFRR=1. Its `301410` worker fetches each TGID, calls the same rebuild and rating routines, and exits on error. The batch wrapper already has native callers in the franchise action code; it does **not** explicitly filter CFUC. Do not broaden this query globally.
5. `349420` is a candidate common week-advance routine. It processes the current week, increments the week via `348AA0`, and calls `348EA0` when the next week falls within the active phase. Direct callers include the sim/menu path and a multi-week path. A successful numeric week increment alone is insufficient: verify injuries/transactions are committed, and distinguish a real advance from a temporary UI/sim cursor move and a phase transition.

## Before deploying anything
- Confirm a shared point reached after successful franchise week advancement for both played and simulated games, including multi-week sim. Ignore failed/aborted advances and offseason processing.
- Start with diagnostics only, showing the phase/week, CPU and human team IDs, chart availability, and intended action. Use explicit CFUC=0 plus actual user-team ownership; fail closed if those disagree or if head-coach rows are missing or duplicated. Keep native settings/permissions intact.
- Verify native rebuild behavior when a roster cannot fill a required position, especially FB and specialist slots. Only enable live writes once it is clear how a failed rebuild can leave the original chart intact. Never edit .fra files directly.
- Use the main authorized test install, no scratch install, installer build or release. Test a disposable in-game franchise: baseline and one watched week; confirm all eligible CPU teams refresh once and a deliberately non-default human chart remains identical. Then verify Play, multi-week Sim, and a preseason-to-regular rollover. Preserve the user's existing saves.

CPU sampling was blocked by Windows permissions. The call-chain and SQL evidence above was recovered offline instead. No game executable, DLL, save or installer was modified for this investigation.


## Live logging-only test (2026-12-15)
- Loaded the existing preseason Week 2 checkpoint and simulated once without saving.
- Native caller 25D91A reached 349420 once; original returned 0 and advanced from internal preseason week 1 to 2.
- The clean post-advance read identified 31 eligible CPU teams, human TGID 24, and zero CPU opt-outs in this save. It only queried live data. No rebuild was requested.
- This validates the single-week Sim path and candidate enumeration for this save. Play, multi-week Sim, phase rollover, and failed-rebuild recovery still require validation before deployment.

## Isolated native rebuild test (2026-12-15)
- On the confirmed one-week Sim path, allocated native temporary table 257 and cloned CPU team 0's chart structure. The chart clear and rebuild targeted only that temporary ID.
- The rebuild returned success: 88 proposed slots, the exact same slot keys, five changed assignments, and no off-team players. The temporary table was dropped successfully.
- The live CPU chart had exactly the same 88 assignments before and after this test. The human team was excluded, and no TEAM ratings or save files were changed by the probe.
- This proves the isolated proposal path for one real roster, not publication or rollback. A first writable design should require matching slot keys, validate each player, preserve chart and rating baselines, and verify rollback under a synthetic write failure before testing it in Madden. Skip the entire team on a mismatch rather than clearing the original chart.

## Fault-injection tests (2026-12-15)
- The write plan refuses mismatched/duplicate slots, stale baselines, and non-CPU ownership. It updates the existing slots instead of deleting rows.
- Sixteen synthetic cases covered failure before a write, an error after mutation, a partial rating write, and a silent no-op at each of four write positions. Every case restored the exact 11-field rating row and every original slot. A separate test correctly reported unverified recovery when restoration was forced to fail.
- The x86 helper and tests are staged under Local/CPUChartWriteProof-20261215. The game's adapter itself still needs to pass this sequence using temporary tables before live chart writes are enabled.

## In-game isolated rollback (2026-12-15)
- On the same one-week Sim path, Madden calculated an OVR of 89 from the proposed Bears chart; the original stored OVR was 70.
- The adapter published to temporary chart and TEAM copies, reversed a successful publish exactly, then deliberately reported a failure after the final write. The original chart and all 11 original ratings were recovered exactly in the temporary copies. Both copies were dropped and the permanent chart and TEAM rating row were unchanged.
- A separate development canary now stages validated proposals per eligible CPU club without deleting any permanent rows. It limits the first writable test to one known Sim advance within the same phase, confirms every human-controlled club is unchanged, skips mismatched slot sets and halts the pass after unverified rollback. Play, multi-week cycles, and phase transitions are not yet approved for writes.

## First writable Sim test (2026-12-15)
- Nine CPU teams updated; human TGID 24 retained every slot and rating. No rollback was required. Bears OVR 70 to 89 was confirmed live.
- Twenty-one temporary rebuilds returned status 19; one completed but produced a different set of slot keys. The safety checks skipped all 22 without touching their live charts.
- A likely cause of status 19 is that a one-team SQL clone has only enough row capacity for its original chart. A canary with a two-team seed (cleared before rebuilding) is staged. It records row counts even on failure to verify or disprove the capacity explanation. It still requires exact live slot keys, and does not broaden scope to the human team, played games, or phase transitions.

## Full-league one-week canary (2026-12-15)
- Increasing the temporary seed to 175 rows eliminated every status-19 rebuild error. All 31 CPU teams produced native proposals.
- Fit-to-existing-slots preserves each original position/depth key. For changed slot layouts it uses native order first and a valid nonduplicate incumbent where the game proposes fewer backups. It calculates the 11 ratings from the fitted chart, then publishes and verifies only existing slots and the team rating row.
- From preseason Week 2 to Week 3 via Sim: 31 applied, zero rejected, zero rollback or unsafe events, human team chart and ratings matched exactly. The Bears again rose from 70 to 89. The existing franchise save was not edited by the mod.
- This was a one-pass development DLL, not a release. Repeated advances, the played-game route, and phase boundaries still need testing before permanent enablement.

## Owner choice: User or CPU
- The in-game Coach Management switch changed CFRR from 0 to 1 in ovrsave1 while team 24 remained user-owned (CFUC=1). The previous one-pass build protected all user-owned teams regardless of CFRR.
- The preference-aware build distinguishes ownership from permission. A manually managed human team is protected; a human team with CPU depth charts is eligible on Sim. CPU teams continue to use their own reorder flag.
- Live Week 2 to Week 3 retest with the switch set to CPU: all 32 teams were applied, human-owned team 24 changed 10 assignments without changing its 84 slot keys, and its overall remained 90. There were no rejections or rollback events.
- Still a one-week development build. No installer change; continuous weekly, played-game, and phase-boundary behavior is not yet validated.

## Regular-season Sim and Play canary
- The first Week 1 walkthrough reached kickoff with manual depth charts, but the only log entry was startup. The probe validated the pregame entry yet attached to the old week-advance routine. These runs did not validate pregame or perform the intended writes.
- Corrected the build to use one entry-point constant for both the byte check and attachment. It now logs the first 48 observed entries before filtering so a missed caller is distinguishable from a missed hook. Retained the original write gates. Fault-injection tests still pass. Regular-season Sim and Play are pending live verification.
- Corrected live canary, regular-season Week 1 with manual depth charts: the first Sim matchup (caller 3454FE) applied all 31 CPU teams before native setup. Team 24 stayed exact; no rejections, rollback, or unsafe results. Remaining simulated matchups were already ready.
- The Play request for the user's Week 1 matchup entered the same pregame check (caller 25FB42) and was already ready; a subsequent 378907 call was observed and left read-only. User reached kickoff. This confirms Sim-first and same-week Play deduplication, not a fresh-week Play-first write or the midweek injury/roster refresh. Archived trace: Local/RosterWeekTrace-20261215-Week1-SimThenPlay.log.
- Same-process Week 1 reload with the human team's Coach Management setting changed to CPU: Sim refreshed participating CPU teams as they appeared rather than resetting the weekly cache. The subsequent Play request (25FB42, slot 10) refreshed the opponent and delegated human team 24 before native setup. Six assignments changed on team 24, retaining all 83 slot keys and OVR 90, with no rejection or rollback. The player reached kickoff. Cache reset across same-week saves, fresh-week Play-first, and midweek injury/roster changes remain open. Archived trace: Local/RosterWeekTrace-20261215-Week1-CPUDelegation.log.

## Same-week reload follow-up
- Before a pending matchup, compare the current week's schedule slots and observe completion progress. If a previously completed matchup becomes pending again or the matchups themselves change, discard the fingerprints and run one fresh league pass before native setup. Normal Sim progression does not trigger a reset. Losing eligibility invalidates a team's cached readiness without affecting manual charts.
- This is state-based detection, not a load hook. An identical save loaded before any completion is observed cannot be distinguished; matchup fingerprint checks remain active in that case. Synthetic coverage passes for normal progression, rewind, mismatched schedules, failed reads, and week/phase/year transitions. Installed as a development build only; live reload not yet verified.
- Live verification: loaded the Week 1 save, simulated the league and user game, exited without saving, reloaded the original save in the same process, simulated the league again and played the user game to kickoff. The trace shows exactly one initial league pass and one reload pass before native Sim setup. Both applied all 31 CPU teams, preserved the manual chart and ratings exactly, and reported zero rejections or rollbacks. Play skipped a redundant pass. Archived trace: Local/RosterWeekTrace-20261215-Week1-ReloadVerified.log.
- CPU-vs-CPU follow-up, Week 1 slot 3: in the same process the reload triggered a single league pass on the Sim route, applied all 31 CPU teams with no rejection or rollback, and preserved the manual team. Opening the CPU matchup then entered Play (25FB42), reported both teams already ready and reached kickoff. This verifies CPU-vs-CPU coverage after the league pass, not a Play-first league pass.
- Full regular-season live regression: reloaded Week 1 with the franchise team set to User and simulated through all Week 18 matchups. One 31-team pass per week (one reload pass plus 17 weekly passes), with 247 already-ready checks. Eight same-week changes led to single-team checks; five published changes and three had no lineup/rating difference. No rejections, rollback or unsafe results; manual chart and ratings were verified unchanged on every pass. The combined fingerprint does not identify which inputs caused those eight changes. Archived trace: Local/RosterWeekTrace-20261215-Weeks1to18.log.

## Default-roster team ratings

The RatingsCapture dev build verified the baseline using the player counts
and all eleven pre-refresh TEAM ratings for each of the 32 clubs, then called
the native calculator against the current default PLAY/DCHT without writing
game tables. All 32 passed. Chicago calculated 89 overall, 90 offense,
87 defense and 85 special teams. Only TEAM rating bits and their checksums
were changed in template member 5 and each club member; the matching editable
roster was updated. Installed and read back in MaddenNext27. The temporary
capture is removed, so no reordering is needed to see the corrected defaults.
Salaries, player ratings, depth charts, franchise saves, and installer unchanged.
