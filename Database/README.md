# Database

This is the editable source for Madden's team, roster, owner, finance, schedule and franchise tables. It does not change installed files until you explicitly import or stage. Start with _TableIndex.md for file/member ownership and _TableDictionary.md for field units and permitted edits.

Example: change an existing coach's years remaining
1. Find the club and coach in TEMPLATES.COCH.csv (member 5), the corresponding TEAMS.<club>.COCH.csv, and STREAM.COCH.csv. Use TGID, COPS and CCID rather than a display-name match.
2. Check the dictionary and the Coaches research for CCLN (contract length) and CRYL (remaining years). Change the intended remaining term only if it still fits the existing term. Keep _row, _identity, all column names, row order and IDs unchanged.
3. Close Madden and run _Test Import.cmd. Choose the desktop test installation, review the changed field and mirrored rows, then confirm. Verify the result in a newly created franchise; existing saves aren't rewritten. Cancel if the review lists unrelated changes.
4. Only when preparing a release, run _Stage Installer.cmd and read the generated receipt. Changing a registered CSV after staging makes that stage stale until it is regenerated.

Read-only checks from Madden Mods:
  python -B Database/Tools/field_dictionary.py --help
  python -B Database/Tools/database_tables.py --help
The command wrappers guide the normal reviewed workflow. Use the dictionary to interpret fields; it does not replace existing notes.

What belongs here
- TEMPLATES.*, TEAMS.*, STREAM.* CSVs: canonical values, one export per physical table. Numeric fields use decimal integers unless the dictionary says otherwise. Do not edit schema by changing the CSV.
- _tables.json: registered member, identity and editable scope for each export. Structural changes require an explicit verified rebase; never overwrite the editable CSVs with an uncontrolled live export.
- Build Data/Seed: pinned source archives. Build Data/Staged: canonical verified archives, deltas and receipt.json for the installer. Build Data/ReleaseRuntime/MaddenMods.dll plus FinanceRelease.json: separately pinned complete runtime and matching protected finance layouts. Never replace these with a partial runtime test.
- Build Data/Test Imports and the sync checkpoint: records of the last managed import and matched values; keep them for later conflict detection. Build Data is ignored by Git; keep the stage, seed, runtime and bookkeeping together.
- Build Inputs: compatibility donor for the legacy finance stage fallback. Current release uses the pinned finance schema and runtime.
- Backup: five newest completed automatic rollbacks kept by the writer; specifically named recovery checkpoints are separate. Do not delete a recovery checkpoint just because it is not auto-rotated.
- Tools: checked import/stage, safe DB8 codecs, identity/continuity checks and focused tests.
- Research: task evidence and field findings; not installer inputs. See Research/README.md.

Named coaching playbooks: both TEMPLATES.PLAB.4.csv and
TEMPLATES.PLAB.9.csv are editable only in BNAM. Match by (BOFF, BGID),
not the old named label. Keep generic playbook names and all IDs,
ordering and alignment flags unchanged. See ../Playbooks/README.md.

Mirrored data
The review detects duplicates across verified player, coach, team, depth chart, owner-price, salary and frontend-team-name records. A single changed value may be propagated to verified peers. Conflicting edits are shown and never auto-resolved. Sync is not an insert/delete tool and does not copy identities or intentionally divergent data. Automation requires an explicit --sync-policy sync or --sync-policy no-sync together with --yes when a difference exists. Invalid roster links are rejected regardless of sync choice.

Fantasy Draft capacity: the native franchise template FDPL (member 3) is
an empty sparse table. Stock reserves 2,200 players; the modern opening
pool has 2,381 club/free-agent identities. Tools/template_capacity.py
raises the reserve to 4,096 during the normal CSV compile; it edits only
the capacity and header CRC and rejects oversized or duplicate pools.
No new game code or loose files are required. A fresh franchise is needed.
Run python -B Database/Tools/test_template_capacity.py to check scope.

When a CSV edit is a bad idea: changing a team ID to make a label work, replacing stadium asset IDs to rename a venue, changing a linked record only in one copy, or writing beyond a packed field. Keep IDs and unknown bytes intact; verify back to the exact edited member and use a fresh franchise to confirm native initialization.
