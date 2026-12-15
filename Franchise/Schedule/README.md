# Schedule · Madden NFL 2005 PC

Current status: the scratch schedule, 2026/2027 labels, postseason and the modern roster rollover have verified results. See [Installer Merge](Installer%20Merge.md) for the isolated candidate, ownership and release checks.

The experiments below are historical and do not describe the release workflow.


**Start at New Franchise.** Generate the 2026 matchups in memory during creation, before the first schedule display, simulation or save. The player should never need to import a file, edit a save or reload to activate the schedule. Leave pre-existing franchises unchanged, including at rollover.

[2026 matchups](2026.csv) · [Offline validator](validate.py) · [Franchise projects](../README.md)

[Patch 6 integration evidence and development tests](Integration%20Evidence.md)

## Why this approach

| Phase | Expected stock format to verify | Target | Change |
|---|---|---|---|
| Preseason | 4 × 16 games | 3 × 16 = 48 | −16 |
| Regular season | 256 over 17 weeks | 272 over 18 weeks | +16 |
| Before playoffs | 320 games in 21 weeks | 320 games in 21 weeks | unchanged |

Test whether we can move the phase boundary one week earlier while keeping the first playoff slot fixed. Equal totals make this plausible. Separate arrays, reserved slots, a special exhibition or a fixed 17-week limit could still prevent it. Never assume that deleting 16 exhibition records frees 16 usable regular-season slots.

[FootballIdiot's Madden 08 experiment](https://www.footballidiot.com/forum/viewtopic.php?start=40&t=22683) reports changing SCHD for games and SEAI for a separate Week 18. [A later report](https://www.footballidiot.com/forum/viewtopic.php?start=130&t=23617) describes game numbering problems when two weeks were combined. Avoid doubleheaders. [Older schedule imports](https://www.footballidiot.com/forum/viewtopic.php?t=4338) occur too late to shorten preseason. Use these reports only as clues about the game’s internal data structures.

Read-only inspection of local mainapp.exe (SHA-256 `D809321038AEFA0E0CEBA439475820293F5DC17A5096A52D4F0E5DD4F133CFEB`) found ScheduleMan and Generating schedule at file offsets 0x46FC8C and 0x444630. Reversed four-byte tags DHCS and IAES occur 158 and 76 times. These suggest where to look for SCHD and SEAI access. They establish neither field meanings nor support for Week 18.

## First experiment — New Franchise

1. On a disposable portable build, trace New Franchise from confirmation through schedule generation and the first menu. Compare with Load Franchise and offseason rollover. Identify a creation-only call path and the point before the game builds team schedules or saves automatically.
2. Inspect the in-memory game tables, capacities, phase boundaries, week indices, team IDs, slot numbers, next-game pointers and playoff placeholders. In a test run, swap two same-week slots during creation. Confirm both league and team screens reflect the change immediately. Verify Load Franchise never triggers the swap.
3. Resolve mascots to unique game IDs from the team table. Ignore city prefixes. Rams, Raiders and Chargers stay unchanged. Commanders maps to Redskins. Reject ambiguous or missing IDs. Preserve IDs for subsequent seasons even after relocation.
4. Build 48 PRE and 272 REG games in temporary memory from the bundled CSV. Preserve the game year, native slot numbering, supported kickoff slots and playoff records. Validate phase boundaries, week ranges and capacities before committing to the game’s schedule builder. Let Madden build dependent indexes and save normally. If any check fails, retain stock generation and log the reason.
5. Open the schedule immediately after creation without reloading. Verify PRE 3 advances directly to REG 1, Week 1 includes Patriots at Seahawks, Washington has Week 7 off and hosts Dallas in Week 18, and Seattle visits the Rams that week. Compare all 320 phase/week/away/home tuples independent of row order. Play a Week 18 game, simulate the rest and reload. Require 17 decisions per team including ties, 272 results counted once, and seeding based on the final games. Check CPU simulation and the weekly featured game too.

## Automating subsequent seasons

Use the existing [Gameplay runtime](../../Gameplay/README.md) for a guarded rule under Gameplay if runtime changes are needed. Keep research here. Register through ModuleRegistry and reuse the existing loader. Pin the executable and expected original bytes before activation. No separate graphics DLL or installer manifest for this research folder.

- Capture the previous season's final division ranks after tiebreakers. Intercept the completed stock schedule before menus, simulation or persistence consume it. Identify creation versus rollover from lifecycle state, independent of the displayed year. Establish a reliable way to recognize franchises created with the rule after a restart before enabling annual changes. Test a native persistent identifier with local tracking. If ownership is uncertain, leave generation alone. Week number and year alone cannot identify an eligible franchise.
- On creation use the reference file. On rollover retain 17 stock weeks if each club has 16 games and one bye. Keep three complete exhibition rounds. Identify each division's full interconference opponent division from the generated games.
- For each AFC division select a distinct NFC division other than its full opponent. Test the 24 possible assignments. Exclude prior matchups for any equal-rank pair. Prefer a rotating pairing based on the full interconference rotation two seasons earlier when known. Pair ranks 1 through 4 in each selected division pair. Four pairs of divisions yield 16 extra games. Alternate hosting conference starting with NFC in the opening season. Verify 8/9 home splits. This is a fallback scheduling policy, not a prediction of future NFL dates.
- Append the 16 games as Week 18. For a divisional finale, move a complete all-division round there if available and use its old week for the new games. Never disrupt a bye. If the stock format or ranks are unexpected or no assignment works, leave the unmodified schedule intact and log the reason.
- Validate before publishing. Never rewrite schedules on load. Test a stock franchise alongside a newly created modded one across a restart. Only the latter should receive expanded future seasons. Simulate at least two rollovers, comparing schedules before and after reload and checking host alternation, preseason length, byes, standings and playoff entry. Disable the rule and discard the disposable test build for rollback.

## Reference data and checks

The [NFL announcement](https://media.nfl.com/football-information/2026/news/2026-nfl-schedule-announced) specifies 272 games, byes in Weeks 5–14, equal-rank interconference opponents and NFC hosting. Regular matchups come from [nflverse games.csv](https://github.com/nflverse/nfldata/blob/master/data/games.csv) filtered to 2026 REG. The [NFL preseason slate](https://media.nfl.com/football-information/2026/news/2026-preseason-schedule-announced) supplies Weeks 1–3. Exclude the separate Panthers–Cardinals Hall of Fame exhibition so both teams play exactly three. Only week and designated away/home teams matter, including for neutral sites.

Run `python validate.py` here with Python 3.10+. It prints bye groups after checking participation, home counts, division series, nondivision repeats and the divisional finale. This checks the 2026 reference only. For generated seasons allow the opposite host split and a nondivisional finale. The CSV is a development input for the creation rule. Players will not need to import it.
