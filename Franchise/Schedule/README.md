# 2026 Franchise Schedule

Starts new modded franchises with three preseason weeks and an 18-week, 272-game regular season. The 2026 matchups are bundled; users do not import a CSV or edit a save. Eligible modded franchises carry the expanded schedule into later seasons. Stock franchises are not rewritten on load.

**Scope:** Both an on-disk archive contribution and Patch 6 runtime logic. In data0/DB_TEMPLATES.dat, the schedule updates member 3 (OTIW, SCHD, SCHH) and appends opening seed 12; stock seed 7 stays intact. The year-zero import calls use seed 12 at RVAs 0x35FE42 and 0x3726B2. See [installer ownership and conflict rules](Installer%20Merge.md) and [integration evidence with exact guards](Integration%20Evidence.md).

**Packaged in 1.2.5.0:** The 133-slot AWPL reserve prevents the reproduced Week 18 early stop caused by a full award table. The runtime puts per-season standings in one generated `Saves/ScheduleRanks.bin`; it does not import obsolete loose root files. See the [integration evidence](Integration%20Evidence.md).

**Verify:** Run python validate.py to check [2026.csv](2026.csv), then test New Franchise, PRE 3 to REG 1, Week 18, postseason and a rollover. The offline validator checks the reference schedule, not the game DLL. See [technical notes](TECHNICAL.md) for historical experiments and acceptance checks.
