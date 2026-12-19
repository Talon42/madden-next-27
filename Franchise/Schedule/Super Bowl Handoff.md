# Super Bowl handoff for Dot

> Historical test handoff; use the [schedule guide](README.md) for current release behavior and acceptance checks.

**Initial hypothesis: missing OTIW rows.** The schedule expanded but this team/week table did not. Read-only comparison of the two scratch saves using native_probe.directory, read_table and Table.records gives the following results.

| Save | SCHD phase 125, slot 0 | OTIW matches for the two team IDs and week |
|---|---|---|
| ScheduleStockSB.fra | week 20, away 28, home 25 | 2 |
| Schedule2026SB.fra | week 21, away 25, home 21 | 0 |

Both OTIW tables are full at 672/672 with 32 rows at each zero-based index 0 through 20. SEWN has five bits, so 21 fits. The missing rows are confirmed. The opening trace had not yet verified the update return status.

## Why the v6 logs miss the decisive operation

The captured 3156D0 code window in both v6 logs matches the local kickoff-before.text.bin snapshot byte for byte. The surrounding calls below come from that snapshot, with SQL checked in scratch mainapp.exe. Verify live bytes before instrumenting. All addresses are hexadecimal RVAs.

1. 307EF0 calls 315730. The SEAI query returns at 315758. After stack cleanup, [esp] holds phase and [esp+4] week. A zero flag, successful query and phase 125 allow the call at 31578D. The comparison with 0x7D is on phase, not week. Phase 150 skips this update.
2. 314C20 issues SQL at statement RVA 45E440 via 314C34, returning at 314C39. It zeroes OWIC, OWIM, OWIP, OWIT and OWEA in OTIW for either TGID and the current SEWN. CodeProbe.cpp RecordQuery excludes the reversed table literal WITO. This explains why the trace cannot show whether it ran.
3. EAX passes back to 307EF5. The nonzero branch at 307EFA goes to 307F6C, clears the output byte and returns. Success instead reaches 307F08, then 30EAE0 and, with a clear third argument, 30E6C0. That explains the stock-only 30E72B query.

## Resolution

The expanded 704-row OTIW table supplied all 32 missing week-21 keys. Native Super Bowl Play and Sim worked in the expanded season. See [integration evidence](Integration%20Evidence.md) and the [schedule guide](README.md). Capacity without initialized keys would not resolve a missing-row problem; index aliasing was not used.

## Comparable work

[NCAA 14 playoff editing](https://forums.operationsports.com/forums/forum/football/ea-sports-college-football-and-ncaa-football/ncaa-football/612125-ncaa-2014-four-team-playoff-guide-plus-more-modding/page191?postcount=1235) coordinates BOWL, SCHD and TSCH. [NCAA Dynasty Editor discussion](https://forums.operationsports.com/forums/forum/football/ea-sports-college-football-and-ncaa-football/ncaa-football/ncaa-football-rosters/555257-ncaa-dynasty-editor-v1/page9?page=7&pp=8&t=631299) flags conflicts from changing SCHD alone. [Madden 08 experiments](https://www.footballidiot.com/forum/viewtopic.php?start=40&t=22683) describe SCHD and SEAI changes. A [later schedule maker](https://www.footballidiot.com/forum/viewtopic.php?p=154908) combined two weeks and retained the post-Super Bowl Pro Bowl. These are precedents for checking companion tables, not proof of the Madden 05 cause.
