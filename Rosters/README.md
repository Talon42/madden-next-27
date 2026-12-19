# Rosters

For default player ratings, bios, and depth charts, edit the [Database CSVs](../Database/README.md). Use the sync review to keep the franchise and per-team copies aligned. Apply them with Database/_Test Import.cmd or stage them with Database/_Stage Installer.cmd. Existing saves do not inherit these edits.

- DB_TEMPLATES.dat, member **5**, stores the league-wide PLAY (players) and DCHT (depth chart) tables.
- DB_TEAMS.dat stores each club's copies and the free-agent player table. Use the [Table Index](../Database/_TableIndex.md) to find a team.
- This folder keeps the shared roster readers, converters, rating tools, and their local snapshots. The .ros under Local/Current is a reference capture, not the production editing source. A manual rating edit in a raw CSV does not automatically recalculate Overall or reorder the depth chart.

See [Roster Research](../Database/Research/Rosters/Research%20Notes.md) for the old converters' workflows, roster balance, and rating and contract experiments.

See [Overall formula reference](../Database/Research/Rosters/Overall%20Formula.md) for all 21 positional calculations, stock PORC weights, rounding, and stored-rating verification.

For the source-driven opening-roster conversion, see [reusable calibration](../Database/Research/Rosters/Calibration/Refined/README.md) and [opening free agents](../Database/Research/Rosters/Calibration/Refined/InitialFA/README.md). These describe the mathematical converter. The verified 2026 opening roster, affiliation correction and approved 57-player PFF polish are now installed in the test build and staged in the canonical Database CSVs and included in installer 1.2.6.0. The reusable converter itself is unchanged by the one-off polish.
