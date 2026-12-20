# Madden Next 27 draft classes

Run draft audit commands from this research folder. Pass an explicit path to any local save or fixture.

Research workspace, 2026-12-15. No installer payload or save edits.

The native generator samples weighted ranges. See [stock rating distributions
and QB experiment](Stock.md). Exact seed behavior and generation timing remain
open. We found no packaged yearly prospect lists.

## Evidence

The installed data0/DB_TEMPLATES.dat franchise database (member 3) has
224 populated DRPK pick records. DRPL has space for 257 records and zero
used. Capacity does not establish class size. Member 9 DRPS has 17
position parameter rows, with no player names or class years.

The local AMP checkout under Rosters/Working Data/amp/MaddenEditor/Core identifies
DRAFTCLASS as 1015 in EditorModel.cs and DRPL as drafted players. Its
DraftModel.cs custom generator belongs to the editor. It cannot establish
how mainapp.exe generates players. A [2004 Xbox discussion](https://forums.operationsports.com/forums/forum/football/madden-nfl-football/madden-nfl-old-gen/madden-nfl-old-gen-rosters/74153-madden-2005-draft-classes-xbox-gr8fuldave)
describes generated rookies after imported classes run out. This is supporting
context only for the PC build.

| Save | PLAY | DRPK | DRPL | PLAY with TGID 1015 |
|---|---:|---:|---:|---:|
| Draft2026.fra (scouting) | 2589 | 224 | 257 | 257 |
| Crash2026.fra | 2332 | 224 | 0 | 0 |
| DepthChart.fra | 2332 | 224 | 0 | 0 |
| ScheduleOTIWSB.fra (separate schedule test) | 2009 | 224 | 0 | 0 |

Crash2026 and DepthChart each contain 1,760 team players and 572 free agents.
Draft2026 confirms the class exists by scouting. All 257 prospect IDs match
one-to-one across PLAY and DRPL. There are 21 positions and PLAY.POVR ranges
from 43 to 84. DRPL.POVR differs for every prospect. Preserve both values.
DRPL.DPNM has 224 distinct non-511 values and 33 entries set to 511.
Do not interpret these as completed selections at scouting.

The local export Research Outputs/Draft2026.csv contains names, positions, selected raw
PLAY fields and all DRPL fields sorted by descending PLAY.POVR. Use
`python audit_draft.py --export Research Outputs/A.fra` for a new file. Existing exports
are protected against overwrite. Raw fields may use game-specific offsets.

## Reproduce and compare

Run with Python 3 on local copies of PC DB v8 saves. Keep saves and exports
under ignored Research Outputs/ storage. The audit does not modify inputs; --export writes a new CSV in Research Outputs.

```powershell
python audit_draft.py Research Outputs/A.fra Research Outputs/B.fra
```

Compare two independent franchises with identical rosters at the first
scouting screen showing prospects, before any picks. Also compare two runs
from one earlier save and the following year's class. Record the first stage
with TGID 1015 rows. If still empty with visible prospects, verify the PC
mapping before drawing conclusions.

Different name/position hashes for the same year show variation. Identical
hashes could reflect a saved seed or earlier creation. Compare ratings and
position patterns separately to test for fixed profiles with randomized names.
Before designing an import mod, verify PGID links between PLAY and DRPL
through draft and signing on disposable copies.
