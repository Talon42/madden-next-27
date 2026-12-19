# Patch 6 Year 2 handoff

> Historical test handoff; use the [schedule guide](README.md) for current release behavior and acceptance checks.

## What the save establishes

The [archived Year 2 diagnostic](../../Database/Research/Schedule/audit_year_two.py) takes the path to an existing fixture folder. It does not create an install. It reads SchedulePreseason4.fra and the scratch stock.rollback and active DB_TEMPLATES archives. No writes. The saved MOIN pair is MPSA=7, MCSA=8. SEAI is at SEST=9, SEWT=10, SEWN=3, SEYR=SSYE=1. MOPT.OPBA=1. All 64 active games have results, 16 per week with each team appearing once each week. The four rounds are real. The earlier 34947C success is expected. At 348ADA reaching the week count with SEST 9 selects phase 10 and retains the last index. This is a valid handoff for four rounds.

## The separate action

Addresses are RVAs from the local Patch 6 code snapshot. 378E20 dispatches one-based action 8 via 378EBC, copying the 36-byte descriptor at RVA 4D9880. Its +1C callback is 379230. Phase 10 can be queued by 378A9A -> 378650, which sets MCSA=8. The save already has that action queued. It does not prove execution.

1. 379230 reads phase, writes MPSA=8/MCSA=31, then runs the OPBA pair 3036F0 and 303740, 30CA40, reads SEYR, calls 349770(1), then 329B30(0,8). Each can stop the action before generation. Check returns 3792B3, 3792CA, 3792DA, 379314 and 37932A.
2. 379338 calls 3786A0. MPSA 10/11 would queue action 9 and return early. Otherwise it sets MCSA=9, reads SEST, SEYR and SSYE, changes SEST 9 to 0 at 378742 and calls 348990(SSYE) at 378754. SSYE=1 selects native generation at 3726BD via 3489C9. Zero selects the template-only path.
3. 374D50 clears SCHD, calls 344960(0,0), which imports the SCHE seed via 342D60, then builds the matchups at 374C20. A null pointer at 374D87 produces 0x88, as can a failed delete/import. 374D13 requires exactly 256 pairings. 374DB1 and 374DB8 supply 256 and 17 to the solver at 374DDA. The writer 374430 runs only on solver success. Check 374DDF and 374DEE. Success continues through 3461D0 for counters and 3494D0 for week zero.

## First concrete seed mismatch

The opening canary replaces the same SEST=0, SESI=0 schedule used again as a working template. It preserves donor kickoff flags while replacing teams. The stock and scratch seeds have 256 and 272 regular rows respectively. The expanded seed still fits active capacity with postseason rows. Capacity alone does not explain the stall.

- The TEAM.TAth hosts are IDs 10 and 18 (Cowboys and Lions). Stock GFTG keys are week 11 hosts 10 and 18. Scratch has 23 and 18. ID 10 initially has a different home row that week, so the preliminary 37437B lookup can succeed. But applying the actual 374453 deletion (regular Sunday slots GDAT=3, GTOD 750 through 1097 inclusive, plus index 17 onward for regular games) leaves **zero** rows for (11,10). 374521 updates by week and home team. Check 374526. Code 0x17 is explicitly cleared at 374530, so distinguish lost assignments from a propagated failure.
- 374560 through 374706 attempts a GDAT=4 assignment in weeks 0 through 15. The stock seed has one per index. The expanded seed has none at 2, 3, 4, 8, 10, 12, 13. The first impossible day-4 update if attempted is index 2 at 3746EB. Inspect 3746F0, then 374868 where 0x17, 0x15 and 0x14 can be normalized. A missing row can corrupt the output without being the final error. Verify returned status and the resulting game count.
- The v9 file has exactly 24,000 caller records, the configured cap. Its final target=4 observer is independent of that cap. It cannot establish whether action 8 ran or the first live failing return.

## Scratch discriminator

Build with `./Build-CodeProbe.ps1 -YearTwo`. The separate Local/YearTwoProbe/GameplayFranchiseProbe.dll uses only the action trace, without the SQL cap or venue experiment. It was compiled and all 54 direct targets were checked against the code snapshot. No live run yet. With scratch closed, preserve its current Gameplay.dll separately and use the diagnostic as Gameplay.dll only there. Keep GameplayProbeBase.dll and FranchiseProbe.flag. Start a fresh process, load the disposable boundary, try the advance once without saving, then exit and restore the scratch DLL. Check YearTwoTrace.log for installed=0 first. It appends sessions. Arguments and EAX are hex. If 379240 never enters despite successful probe installation, inspect action dispatch before investigating the solver. A final unmatched enter identifies a possible hang. Check nested returns against the outer status, especially pointer return 374D87.

For a one-variable control retain the same four completed rounds and expanded capacity. Supply stock (0,0) seed slots only to the rollover import at 374D6D on a disposable build. Do not replay the modified opener as the generator seed. If stock succeeds, compare the two missing key groups independently. If 349770 or earlier fails, address that first. This control intentionally tests stock generation, not the final season format.

## Why four preseason games return

Year zero consumes the authored template. A later season with SEST=9 and nonzero year takes 3489B9 -> 35FE10 -> 35FC80. 35F770 builds a 32-byte descriptor. For 32 clubs the shift at 35F8C3 and division by two produce 64 games at +16 hex. 35F8EF adds four to the parity correction and 35F8F2 stores four weeks at +18 hex. +1C hex is 16 games per round. 35F815 and 35F8AA size and fill the weekly capacity array. 35F239 independently computes 4N for the opponent builder, halved at 35F249. 35F570, 35F59A, 35F5E4, 35F67E and 35F68C enforce home/away and total limits. 35FD5C and 35FD8D check preseason requests. The generic solver runs at 35FC98. 35FBAE bounds the insert loop by total games.

Do not change a single literal or truncate output. For three rounds supply 48 unique pairings, 3 x 16 capacities and 1/2 or 2/1 home splits, with 16 clubs each way. Prefer feeding a validated descriptor before the solver or replacing the preseason builder as a unit. The retry at 35F6EC can loop on inconsistent constraints. Verify the resulting SBRW=3, last index 2 and phase 10 on target 3. Test separately from the seed control.

For future regular seasons keep the stock 256-game solver isolated, then add 16 nonduplicate cross-conference pairings covering all 32 clubs before counter calculation. Use a separate stock-format seed and rebuild phase-relative indices once, avoiding a second shift of already expanded rows. Verify 272 results, one bye, 17 games each, 18 weeks, and two successive rollovers. Retain the existing postseason behavior. No year or installer changes.
