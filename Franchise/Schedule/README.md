2026 Franchise Schedule
=======================

New supported franchises get three preseason weeks and an 18-week, 272-game regular season (17 games per team), with modern postseason and later rollover behavior. Official 2026 matchups ship in the opening fixture. Existing stock-origin saves are not rewritten on load.

Source/ contains the opening/rollover and broadcast runtime and the compact standings index. Saves/ScheduleRanks.bin is generated normally; no legacy loose-file imports. Assets/2026.csv is a reference, not a game configuration. Tools/ verifies the reference and compares a disposable save. Tests/ covers slots, matchups, standings and rollover. Research/ records verified limits; ignored Research Inputs/ contains exactly the old evidence still consumed by Database studies, not installer inputs.

Verify: python -B Franchise/Schedule/Tools/validate.py from the repo root. Expect 48 preseason games and 272 regular-season games. For a disposable in-game check, compare preseason, regular Week 18, postseason and rollover to the next year; check a stock-origin control. Editing the reference CSV alone does not change a game. See Technical Guide.md for a worked broadcast code edit.
