# Continuous Franchise Simulator

Research-only tool, separate from Gameplay.dll and the installer. It has no installer manifest or payload. It does not patch the game, send inputs or change saves. Madden still simulates the games.

## Use the checkpoint tool

Requires Windows, Python 3.10+ and this repository. Start with a disposable 2026 franchise saved at **Preseason Week 1**, before any games. Keep the same test build and run slot throughout. The first save is archive 1; 29 rollovers produce archives through 2055.

From this folder in PowerShell:

    python -B simulator.py validate "F:\Madden 05\MaddenNext27\Saves\Saved\YourSeed.fra" --year 0
    python -B simulator.py start --game "F:\Madden 05\MaddenNext27" --seed "F:\Madden 05\MaddenNext27\Saves\Saved\YourSeed.fra" --run "$HOME\MaddenRuns\Run01" --slot SimRun01
    python -B simulator.py watch "$HOME\MaddenRuns\Run01"

After the first rollover, stop at the untouched 2027 Preseason Week 1 screen. Use **Save As** to create the reserved name (SimRun01 in the example). Wait for the archive confirmation before advancing. In each following preseason opening, overwrite only that same Madden slot. Don't reuse it for another franchise or save over it midway through a season. The tool does not scan unrelated saves. Use capture instead of watch for a single checkpoint; verify checks journal order and archive hashes. Stop watching with Ctrl+C; resume by running watch with the same path. If the tool stops, read the error before making a new save; never skip an annual checkpoint.

Each .fra archive has a JSON receipt with its hash, raw year, cap, team cap room, and any difference between the team payroll field and the player/penalty sum. A successful archive proves format and hash checks, not in-game reloadability. Use a copy for a reload test. A clean 30th-season finish is a separate run milestone, not part of the 30 opening snapshots.

## Research and validation

See [the technical research](https://chatgpt.com/space/page_58c16c28b8b08191a621c940db20b0f6). The offline validator checks SEAI, MOIN, MOPT, SCHD, TEAM, PLAY and SLRI in the .fra file; all DB table CRCs are verified. Required opening state includes 48 unplayed preseason games and all 32 teams exactly once per week. Known finance table layouts and test-build file hashes are pinned. No EA files are included. The reader comes from Rosters/db_reader.py in this project.

The next live milestone is an observation-only trace of native Save As, overwrite, season, playoffs, and the offseason. Confirm the owning thread, stable menu callback, exact arguments, modal handling, and schedule completion event. Do not call static addresses from the research or add a second hook to the schedule patch. replay_gate.py rehearses single outstanding actions and the stopping rule with synthetic frames; it is not connected to a live dispatcher. Unknown or stalled screens must not be driven by blind input. First prove one hands-off rollover and both reloads, then three years with recovery cases, before a 30-year benchmark.

The tests run with synthetic data by default. To also test real saves, supply an opening and a regular-season save:

    python -B test_simulator.py --opening "path\ControlFAY2.fra" --regular "path\FinanceSmoke.fra"

The 30-checkpoint test mutates year fields on disposable test copies solely to verify the archiver. It does not simulate 30 seasons.


## Compare offseason checkpoints

    python -B audit_offseason.py --strict "path\FinanceOS2.fra" "path\FinanceScout2.fra"

The checker reads only the saves named on the command line. It rejects invalid free-slot links and excludes deleted rows. It reports physical, deleted, and active player counts, each team's stored payroll versus the sum of player charges and current penalties, prospect counts by position, scouting links, and player ID changes between saves. An empty draft pool is allowed at offseason entry. At the tested RFA, re-signing and scouting stages it flags incomplete prospect coverage or fewer prospects than picks. With --strict, exit code 1 means it found a problem; 2 means the input could not be audited. This is an offline check, not a connection to the running game.
