Continuous Franchise Simulator
==============================

Standalone Windows tool. It is not part of the installer. Requires Python (the launchers use C:/Python314/python.exe), Pillow, Windows OCR and a verified 16:9 Madden layout. Keep the game foreground when the script sends input.

1. Turn on the desired CPU coach assistance. Manually save the franchise at Training Camp and leave that same save open. Make a manual backup if you want the untouched starting state.
2. Run Franchise Sim.cmd: 1 for one season (all detailed offseason checks), 2 for the remaining career (selected detailed years), 3 to resume, or 4 for a lean career (Camp, Reg and Post only). Focus Madden when asked. The driver verifies Current File and the exact opening state before input.
3. After a pause press 1 to resume or 2 to stop; use Resume Franchise Sim.cmd after closing the console. The exact run also has Resume This Run.cmd. Focus loss waits up to 30 seconds with no input. It verifies state and exact slot before retrying, never blindly repeats a possibly delivered advance.
4. The selected in-game slot is overwritten at checkpoints. Verified copies go to MaddenNext27/Saves/FranchiseSim/<run-name>, separate from run-control files. A new run does not back up the manually saved start.

Pre, Reg and Post are the regular yearly checkpoints; Post is after Pro Bowl, before Owner Mode. Detailed seasons also capture RFA, ReSign, BeforeFA and AfterFA. The next training camp is Camp followed by the next year. Year 30 ends at Post. Lean mode skips Pre and all detailed offseason checkpoints, including flagged years. The normal in-game simulation and safe resume logic are unchanged. A full lean career produces 90 saves; new runs retain the chosen mode when resumed. If reopening produces an unfamiliar coach popup or screen, identify it before advancing manually; do not force an unverified resume.

Worked check: save a fresh franchise at Training Camp, choose 1, and verify the three major checkpoints plus selected offseason saves, then check the loaded game after the final checkpoint. To undo overwrite behavior, reload your manually made backup; deleting a checkpoint copy will not restore the live slot.

Summarize Finance.cmd runs only on demand and writes one Finance.csv beside the saved checkpoints. Pass --run "F:/Madden 05/MaddenNext27/Saves/FranchiseSim/<run-name>" for a specific run. Pending or unavailable finance values are blank, not zero.

Tools/ holds the Python driver, OCR scripts and maintained readers. Run Data/ is ignored and contains verified screen references and existing resume states. Tests/ verifies recognition, safe transitions and saves offline. Source/NativeTrace.cpp is an optional passive developer observer, not required to simulate. See Technical Guide.md for exact reader commands and limitations.
