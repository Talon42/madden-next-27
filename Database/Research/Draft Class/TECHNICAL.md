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

## Durability pool fit

SPAD SPAI 45/46/47 maps to INJ/STA/TGH. Each natural native draft group has weighted inclusive rating ranges. The opening history-based roster provides the target empirical distributions (all club players, not just base rookies). The four paired groups follow native PDRP definitions; legacy FB recipes stay unchanged. A durability adjustment changes SPAM/SPAA/SPAP only. The native overall formula does not use these three traits, so draft OVR and the 40-85 acceptance path are not direct durability levers.

Research-only reproduction: from the repo root, run python -B "Database/Research/Draft Class/fit_durability_test7.py". Requires NumPy, existing DB readers, native progression research OVR formula, and the exact Trial44/Before archive pins. It reads the prior test archives and unchanged DB_TEAMS mirror, writes the test candidate/metadata to Research Outputs if absent, or verifies byte equality if already present. The script does not install, stage, or modify active game files. Follow the franchise experiment history for live validation status.
## Trial8 DT physical recipe

Parent: DraftDurabilityTest7.db, SHA256 4999e3dd6e8c40d01e3ed5de625df08a642e2b23a7a519ca6ea027e1020fe04d.
RAT-02/03/07/08, PRG-03, DRF-01/02/03: retain all Test7 durability, natural draft groups and quota settings; shift only DT (PDRP 9) PSTR/PAGI/PSPD endpoints (SPAI 30/31/32) by +2/+5/+2, bounded 99. No weight changes. The 40-85 native acceptance bounds stay unchanged; this is distinct from a change to the number of picks.

Actual SIM-023 generated DT rookie means STR/AGI/SPD 86.0/53.6/61.0 versus opening 87.5/60.6/62.4. Generated prime-year means 88.5/55.4/61.9 versus opening prime 88.9/61.4/63.2. This is a physical gap, especially agility and starter strength, not justification for raising every DT skill. One hundred thousand paired native range draws per group per screen (1.6M/class-profile arm, independent sampled slots) move DT accepted OVR mean 70.36 to 71.99, p10/median/p90 61/71/80 to 63/72/81, 80+ share 10.21% to 14.50%; acceptance 97.50% to 95.50%. Quota-weighted eligible class mean 69.214 to 69.324. Physical accepted means STR/AGI/SPD 85.51/53.38/60.67 to 87.39/58.34/62.63. All other group paired outcomes are byte-identical. A stronger +3/+6/+3 shift raises accepted DT 80+ to 16.60% with little additional latest-seed elite gain.

Fixed existing generated rosters (not a live market/progression forecast), late Y11-15 DT 80+/85+/90+/95+ counts SIM-022 41.6/20.6/8.8/2.0 to 53.4/26.2/11.6/3.0; SIM-023 29.4/11.2/2.8/0.4 to 38.4/15.8/4.6/0.8. Seven mature generated cohorts pooled equal-class among all position players remain within all four PRG-03 targets both seeds. SS lower-tail acceleration and +3 catching screened separately: accepted mean 65.95 to 67.30, projected late elite SS 2.2 to 2.6 or 3.0. Do not include this weaker evidence in this DT-only file; review SS separately.

Reproduce from the repo root with python -B "Database/Research/Draft Class/fit_physical_test8.py" (or --screen-only for no candidate writes). Requires Test7 candidate in Research Outputs, both 15-year archived Reg sequences, NumPy and native PORC reference. It validates exact parent hash, unchanged source layout and all other tables, all non-target SPAD rows/fields, preserved interval weights and 16-group paired outcomes. Writes/compares DraftPhysicalTest8.db and DraftPhysicalTest8.json in Research Outputs only. Candidate hash 5e5fb82c35f0cd6a8dd28a85bbd0437f3a841191cc906b4894aa6f004d34e951, 27 bytes different including CRC, 23 cells/12 rows. New draft/live cohort validation still required. This research script never replaces game files or stages an installer.

## DraftHighQbTest9

Test-only Trial50 candidate: raise only QB upper PAWR/THP/THA bins from59-82/95-99/80-92 to61-86/97-99/82-96. No weight, quota, acceptance or other position changes. Native paired draw estimate QB80+2.949 to4.169%; overall weighted class mean69.332 to69.356. Six conditional career paths with Candidate219 passed mean talent gates and projected top10 QB OVR age28.61. Reproduce from repo root with python -B "Database/Research/Draft Class/fit_high_qb_test9.py". Verifies input Trial8 pin, exactly three SPAD rows and five changed cells, all other tables unchanged. Writes only the research candidate; test archive SHA a899149430630623b7d8874d4ba8992c4083204224e7343c450f7265d872a70b. Do not stage without live validation.

## Upper-tail selective candidate (research only)

Research Outputs/upper_tail_screen.py uses the existing raw sampler and 150,000 paired draws per native draft group.
From Database/Research/Draft Class, set PYTHONPATH to that directory and run python -B "Research Outputs/upper_tail_screen.py".
This writes the screening JSON, not game files. The selected test candidate keeps only the highest two skill intervals
per QB/HB/WR/TE/OT/OG/C/OLB/FS/SS, +2 to both endpoints bounded by 99. DE/DT/MLB/CB and specialists remain unchanged.
From the repo root, run python -B "Database/Research/Draft Class/fit_upper_tail_selective.py". It validates the Test9 parent and
all other tables, and writes DraftUpperTailSelective2.db (20 SPAD rows, 38 cells; SHA256
3b385e327db7e96202491e336d47fe2343dc7008241e12d8b86bb2c0363acb8c). Native weights and acceptance stay the same.
Not installed; review with the corrected progression live run. See Experiment History for model comparisons.
