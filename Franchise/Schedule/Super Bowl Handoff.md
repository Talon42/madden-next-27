# Super Bowl handoff for Dot

**First test the OTIW update.** The schedule expanded but this team/week table did not. Read-only comparison of the two scratch saves using native_probe.directory, read_table and Table.records gives the following results.

| Save | SCHD phase 125, slot 0 | OTIW matches for the two team IDs and week |
|---|---|---|
| ScheduleStockSB.fra | week 20, away 28, home 25 | 2 |
| Schedule2026SB.fra | week 21, away 25, home 21 | 0 |

Both OTIW tables are full at 672/672 with 32 rows at each zero-based index 0 through 20. SEWN has five bits, so 21 fits. The missing rows are confirmed. Whether a zero-match update returns a nonzero status is the outstanding question.

## Why the v6 logs miss the decisive operation

The captured 3156D0 code window in both v6 logs matches the local kickoff-before.text.bin snapshot byte for byte. The surrounding calls below come from that snapshot, with SQL checked in scratch mainapp.exe. Verify live bytes before instrumenting. All addresses are hexadecimal RVAs.

1. 307EF0 calls 315730. The SEAI query returns at 315758. After stack cleanup, [esp] holds phase and [esp+4] week. A zero flag, successful query and phase 125 allow the call at 31578D. The comparison with 0x7D is on phase, not week. Phase 150 skips this update.
2. 314C20 issues SQL at statement RVA 45E440 via 314C34, returning at 314C39. It zeroes OWIC, OWIM, OWIP, OWIT and OWEA in OTIW for either TGID and the current SEWN. CodeProbe.cpp RecordQuery excludes the reversed table literal WITO. This explains why the trace cannot show whether it ran.
3. EAX passes back to 307EF5. The nonzero branch at 307EFA goes to 307F6C, clears the output byte and returns. Success instead reaches 307F08, then 30EAE0 and, with a clear third argument, 30E6C0. That explains the stock-only 30E72B query.

## One discriminating run

Add WITO to the filter. Capture the two IDs and week at entry to 314C20 (EDX, ECX, EAX), the actual return code at 314C39, and EAX at 307EF5. Record the branch destination for both Play and Sim. Logging the SQL text alone misses the result.

- If expanded alone returns nonzero from the update, test a disposable new franchise with OTIW capacity **704** and 32 initialized week-21 rows, one per ordinary team. Find the native population loop and verify the rows exist after generation and rollover. Capacity alone cannot supply keys. Preserve all prior weeks. Never alias index 21 to 20, suppress all database errors or edit existing saves.
- If 314C39 is never reached, inspect the query status and flag at 315758. If 307EF5 returns zero, check the third argument at 30EAE0 and whether 30EAF4 executes. If it does, recheck trace coverage before attributing failure to OTIW.
- Require a recorded Super Bowl score, completed SCHD row, Pro Bowl at 22 and next-season generation. Phase 150 skips this particular update, so there is no evidence yet for adding a Pro Bowl row here.

## Comparable work

[NCAA 14 playoff editing](https://forums.operationsports.com/forums/forum/football/ea-sports-college-football-and-ncaa-football/ncaa-football/612125-ncaa-2014-four-team-playoff-guide-plus-more-modding/page191?postcount=1235) coordinates BOWL, SCHD and TSCH. [NCAA Dynasty Editor discussion](https://forums.operationsports.com/forums/forum/football/ea-sports-college-football-and-ncaa-football/ncaa-football/ncaa-football-rosters/555257-ncaa-dynasty-editor-v1/page9?page=7&pp=8&t=631299) flags conflicts from changing SCHD alone. [Madden 08 experiments](https://www.footballidiot.com/forum/viewtopic.php?start=40&t=22683) describe SCHD and SEAI changes. A [later schedule maker](https://www.footballidiot.com/forum/viewtopic.php?p=154908) combined two weeks and retained the post-Super Bowl Pro Bowl. These are precedents for checking companion tables, not proof of the Madden 05 cause.
