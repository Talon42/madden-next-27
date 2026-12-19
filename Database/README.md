# Database

Edit a raw CSV in this folder. Start with the [Table Index](_TableIndex.md) to find any exported table and its exact game location. Team exports are grouped by club code (TEAMS.CHI.COCH.csv, for example). FA means free agents. The club code is a file label, not an editable game value. The index shows the fixed archive entry behind each label. For column meanings, see the [Table Dictionary](_TableDictionary.md). Edit definitions there; the dictionary tool checks coverage without overwriting your notes. There is one editable copy per physical table; the old conversion CSVs in Research do not feed the build.

| File | Location |
|---|---|
| `TEMPLATES.COCH.csv` | `data0/DB_TEMPLATES.dat`, member 5, coaches |
| `STREAM.COCH.csv` | `data0/StreamedData.db`, coaches |
| `TEMPLATES.STAD.csv` | `data0/DB_TEMPLATES.dat`, member 5, stadiums |
| `TEAMS.CHI.COCH.csv` | `data0/DB_TEAMS.dat`, member 0, team coaches |

The column names are Madden's real field names. Leave `_row` and `_identity`, row order, and table headers alone. Edit values, not the schema. Use decimal integers for packed numeric fields; opaque native fields are shown but protected. Stadium capacity must match its seat categories.

- **_Test Import.cmd**: Save and close the CSV, close Madden, open the command, and enter the full path of your test build. Review the listed fields before confirming. The tool checks every registered table, then backs up and replaces only changed archives. It leaves existing saves alone. Check franchise template changes in a new franchise.
- **_Stage Installer.cmd**: Save the CSV, run the command, and review the changes. It builds and verifies local installer deltas. The installer build consumes that stage. If you edit a CSV again, restage before packaging.
- **Research**: Source notes and experiments about table values. Editing these does not change the game. Keep executable hex edits, DLL hooks and injection, and raw binary layout experiments in the relevant mod folder.
- **Backup**: Date-and-time folders hold the original CSVs and game files replaced by each run. These folders stay out of Git.
- **Local**: Pinned input archives, import records, and installer staging. Keep it. Raw CSVs and extracted game data stay out of Git; back them up locally.

The canonical seed was rebased to the reviewed 19 December 2026 opening archives (including the widened finance/133 AWPL layouts, frozen native salary tables and calibrated roster). The 189 CSVs include both SADP copies. The prior seed and CSVs are retained in the dated backup. The unified Gameplay payload is pinned independently in Local/ReleaseRuntime/Gameplay.dll; ordinary CSV restaging cannot pick up a later incomplete test DLL. The protected finance table bodies must still match their validated digest.

Only modded tables with editable rows are exported. Runtime, artwork, and exclusive writes by mixed mods stay separate. The tool preserves unrelated archive members and stops rather than overwriting unexpected changes in the target installation.


## Keep copies in sync

When an edit leaves duplicate records out of sync, either command gives you four choices: continue without syncing, list the differences, cancel, or sync and continue. A single changed value can be copied into its verified peers. If both sides changed differently, the script shows the values and asks you to fix them in the CSVs or continue without syncing. It does not pick a winner. Nothing is written if you cancel before the final confirmation.

The review covers active players and free agents, active coaches and teams, depth-chart slots, owner ticket-price rows, duplicate salary settings, and the uniquely matched team names used by the frontend logo lookups. IDs, roster assignments, positions, intentionally different baseline values, and unverifiable matches are not copied automatically. It does not insert or delete rows. A synced CSV is backed up under Backup in that run's time-stamped folder; keep Local/Sync Checkpoint.json so the next edit is compared against the last synced value. Edits that would break a roster or point its depth chart to a player on another team are rejected even if you choose no sync.

For automation, add --yes --sync-policy sync or --yes --sync-policy no-sync. Without an explicit policy, unattended runs stop on a difference.

Automatic Database backups keep the five newest completed runs. Cleanup runs only after a successful write and leaves manually named or unfinished backups alone.
