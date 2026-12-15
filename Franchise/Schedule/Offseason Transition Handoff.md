# Offseason transition crash, 400-FA scratch integration

## Reproduction

- Disposable _FranchiseScheduleScratch only. Test roster 2,332 players (400 FAs),
  schedule/calendar canary and optional-FB archive plus its zero-divisor guard.
- On 2026-12-15 at 00:51 local, Jacob simmed the whole season. Log shows
  successful Conference, Super Bowl and Pro Bowl game setup and postgame refresh.
  Pro Bowl was week 22 (phase 150); advance to 23 returned 0.
- Game crashed after Stadium Improvement on Advancing to Off-season.
  No new franchise save or scratch autosave was produced. Do not overwrite
  older test saves or ask for a full season re-sim as the first step.

## Verified crash evidence

- Event 1000: scratch mainapp.exe PID 27152 / 0x6a10, AV 0xc0000005 (not
  the earlier FB 0xc0000094 fault), Windows Report ID
  acc67180-c277-40d7-a94c-b9b45a8df758.
- Keep local minidump only (mainapp.exe.27152.dmp). The exception thread
  stack begins with return RVA 15e224 and string RVA 41dc1c
  (advancing to / off-season). Its callers include 279491, 27f9ad, 2e4d71.
- At 15e21f the offseason UI calls RVA 2f1250, which tail-jumps via native
  callback slot E41DC4 (RVA A41DC4). The minidump captures that slot and the
  adjacent native callback vector E41DA8..E41DC8 all zero.
- RVA 2f1170 populates that vector from a native phase-action table.
  RVA 2f11d0 clears all nine slots. Many normal transitions clear and then
  repopulate it, so do not stub out the clear globally or hard-code one
  callback across franchise phases.
- The verbose SQL trace stops counting at 24,000 and did not capture phase
  table transitions at the end of this run. The dump locates the failed
  dispatch; it does not establish why the slot was absent or attribute
  that result to the roster expansion.

## Next isolated checks

- Use a copy of SchedulePBClean.fra (SEWN 22, SEWT 150, MPSA 10 / MCSA 9)
  as a fast stock-roster A/B through the Stadium Improvement route.
  Fresh2026PB.fra (SEWT 175, MPSA 9 / MCSA 12) is a later successful
  comparison point, not the same pre-crash state.
- Log current SEAI phase/week and MOIN MPSA/MCSA at the exact 15e21f dispatch
  and the latest native 2f1170/2f11d0 calls without the general SQL cap.
  Verify which phase should install the next callback before changing dispatch.
  Retest save/reload, postseason to offseason, and next-season generation.

## Stock-roster A/B (00:55)

SchedulePBClean advanced through the same dispatch without crashing in the
same scratch installation. The exact UI call observed year 0, week 22,
phase 175, MOIN stage 9/action 12 and a native handler at RVA 379B60.
This isolates a difference in runtime state between the two test paths;
it does not prove the 400-player count cleared the callback. The recovery
candidate can invoke that already-verified handler only when the callback
is null and the same expanded season marker, week, phase, stage, action,
native callback table entry and target bytes all match. No other handler
or phase is changed. Fresh-roster end-to-end verification is still required.

## Confirmed failing stage on 2026PB replay (08:56)

Stadium snapshot and 372AE0 return 0. At 3497DC, routine 36C6A0
returns 19. Parent 349770 returns 19 and dispatch remains stage 9/action
31 with no callback. The routine queries OPLP; when enabled it rebuilds
the PROR player-progression snapshot (36C430) and then continues native
processing. The candidate INSERT at 36C454 selects PLAY rows through
team ID 1009, including free agents and excluding the Pro Bowl teams.
The compact comparator has 2,009 matching PLAY rows; 2026PB has 2,332
against PROR capacity 2,200. The on-disk PROR count of 1,969 is from
before the DELETE/reinsert; it does not represent the upcoming insert.

Test only: 2026PBPROR.fra changes capacity to 4096 in a separate copy,
preserves the 1,969 existing PROR records, verifies CRCs and every other
table byte-for-byte, and leaves 2026PB unchanged. Runtime and archives
are unchanged for this A/B. If native advancement succeeds, expand the
empty PROR table in franchise template member 3 for fresh franchises
and verify progression and season rollover before installer integration.
Do not suppress the native failure or skip progression.

Reference for compatible franchise database editing (not evidence for
the capacity diagnosis): https://m-l.org/~greerga/madden/

## Live cap confirmed (09:04)

The expanded-save-only replay still failed. All four observers installed.
OPLP read and PROR DELETE returned 0. Native PROR INSERT at 36C454 passed
0, 1008, 1009, returned 19 and left exactly 2,200 rows per a read-only
count query. This confirms a live capacity limit and shows that the
save header change alone was insufficient. In scratch only, franchise
template member 3 now has the empty PROR capacity raised to 4,096.
All other DB tables and archive members remain byte-identical; the
diagnostic is still installed. Re-run 2026PBPROR with both capacities
expanded. Check for INSERT rc=0, 2,332 rows and native advancement.
No main installation or installer changes.

## Rollover verified (09:07)

Jacob replayed 2026PBPROR with the expanded scratch template and saved
2026PBFIX at Year 2 regular-season Week 1. Native PROR INSERT returned
0 with 2,332 rows; downstream progression and offseason preparation
returned 0 and native callback 379B60 registered (stage 9/action 12).
2026PBFIX has 2,332 unique PROR entries at capacity 4,096 and 744 current
free-agent rows after offseason transactions. The pre-Pro Bowl and
post-offseason PGIDs are not a verified stable identity crosswalk;
do not infer that every original individual remained unsigned from totals.
The Year 2 save has 272 regular-season matchups across all 18 weeks,
exactly 17 games and one bye per club, and no club double-booked. SCHH
retains three 16-game Year 1 preseason weeks. No installer changes.
