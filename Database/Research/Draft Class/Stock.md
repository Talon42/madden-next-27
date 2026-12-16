# Stock rookie ratings and QB accuracy

The installed data0/StreamedData.db contains SPAD (6,067 weighted ranges),
SPAI (79 attribute descriptors), SPCO (colleges), SPNM and DRYR (name pools).
PDRP selects a position group, SPAI selects an attribute, SAOR orders the
rows, SPAM and SPAA are inclusive bounds and SPAP is the selection weight.
Use the group ID, which can differ from PLAY.PPOS.

## Quarterbacks

PDRP 0, SPAI 38 maps to PTHA. The four stock weights sum to 10,000.

| SAOR | Range | Weight | Draft2026 count |
|---|---|---:|---:|
| 308 | 50–59 | 326 | 1 |
| 309 | 60–69 | 3257 | 3 |
| 310 | 70–79 | 4534 | 3 |
| 311 | 80–89 | 1883 | 6 |

These are input weights. Selection, rerolls and later transformations can
change the observed distribution. The scouting sample spans 53–87.

## Reproduction

From this research folder, run `python -B stock_bins.py`. This reads the pinned installation and
writes Local/stock_rating_bins.csv for indices 30–49, plus an experimental
Local/QB90/data0/StreamedData.db. It verifies the directory and SPAD checksums,
compares every SPAD record and checks bytes outside the table. The four QB
accuracy ranges all become 90–99. This retains variation within that decade.
A literal max(90, original) would collapse all four ranges to 90.

Test only in a disposable installation with the candidate substituted before
launch. Compare a fresh franchise against stock at scouting and again in
year two. Check all QB PTHA values, counts, overall ratings and draft order,
then check non-QB distributions and other generated players. Do not use the
already generated Draft2026 class as a test of new draws. Restore the original
database to revert future generation. No live acceptance yet.

## Patch 6 static trace

Using the local Gameplay/Kickoff kickoff-before.text.bin snapshot with .text
at RVA 1000 and SQL strings in mainapp.exe, all addresses below are hex RVAs.

- 3793D3 calls 32FF10. The latter sets team 1015 at 330182, calls 3609E0
  at 3301A2, checks overall against 40 and 85 and calls 361020 at 3301C8
  to insert into PLAY. High accuracy can affect which candidates survive.
- 360E92 iterates 79 attributes from slot 15. The insert statement at
  479440 places PTHA at zero-based slot 53, so the attribute index is 38.
  SPAI.SPAY is zero here. 360EDC calls 35FEF0, which indexes by group
  times 79 plus attribute, accumulates weights at 35FF49 and calls 2F1130
  with the lower bound and upper bound plus one. 35FE70 caches draws, so
  avoid assuming all attributes are independent.
- 31A7D7 also calls the generator. The database change may affect other
  creation paths. For draft-only behavior investigate the caller before
  its overall check, including recalculation. 32DEC1 references the separate
  DRPL insert. Editing DRPL alone would miss the underlying PLAY rating.

## Community context

[Nza's Madden 08 guide](https://footballidiot.com/forum/viewtopic.php?p=863)
describes adjusting generated rookies in an editor.
[J21C's generator](https://www.footballidiot.com/forum/viewtopic.php?t=21652)
uses its own rating model. Neither establishes the 05 database mapping above.
