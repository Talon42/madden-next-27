# Rosters

For default player ratings, bios, and depth charts, edit the [Database CSVs](../Database/README.md). Use the sync review to keep the franchise and per-team copies aligned. Apply them with Database/_Test Import.cmd or stage them with Database/_Stage Installer.cmd. Existing saves do not inherit these edits.

- DB_TEMPLATES.dat, member **5**, stores the league-wide PLAY (players) and DCHT (depth chart) tables.
- DB_TEAMS.dat stores each club's copies and the free-agent player table. Use the [Table Index](../Database/_TableIndex.md) to find a team.
- This folder keeps the shared roster readers, converters, rating tools, and their local snapshots. The .ros under Local/Current is a reference capture, not the production editing source. A manual rating edit in a raw CSV does not automatically recalculate Overall or reorder the depth chart.

See [Roster Research](../Database/Research/Rosters/Research%20Notes.md) for the old converters' workflows, roster balance, and rating and contract experiments.
