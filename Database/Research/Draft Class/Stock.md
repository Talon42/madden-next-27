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
| 308 | 50-59 | 326 | 1 |
| 309 | 60-69 | 3257 | 3 |
| 310 | 70-79 | 4534 | 3 |
| 311 | 80-89 | 1883 | 6 |

These are input weights. Selection, rerolls and later transformations can
change the observed distribution. The scouting sample spans 53-87.

## Reproduction

From Madden Mods run:
  python -B "Database/Research/Draft Class/stock_bins.py" "Borderless Window/Game/data0/StreamedData.db" --group 0 --field PTHA

This reads an explicit archive, checks DB8 and SPAD boundaries through the shared reader, and prints CSV. It does not open or edit the installed game. The expected four bounds and weights are shown above. The first column names only independently mapped attributes; use --spai for a raw slot. The older Research Outputs/stock_rating_bins.csv preserves observed numeric bins, but its positional attribute labels were inferred and can be wrong (PTHA belongs to SPAI 38, not 39). Research Outputs/Draft2026.csv retains the observed prospect sample.

The discarded offline range fixture replaced four PTHA bins with 90-99 while preserving weights; a literal max(90, original) would collapse them to 90. It was not a supported draft mod and no native acceptance was established. See the trace below for shared generation risks. On a new authorized test use matched fresh-franchise scouting stages; do not expect an already generated class to redraw.

## Patch 6 static trace

Using Gameplay/Kickoff/Research Captures/kickoff-before.text.bin snapshot with .text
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

## Read-only baseline for the progression project

The SPAD, SPAI and SPAS table payloads match byte-for-byte across the stock
Borderless Window/Game/data0/StreamedData.db, Database/Build Data/Seed/data0
and Database/Build Data/Staged/data0 copies, and the desktop test build. No
entry tuning was selected. These tables describe potential draws; they do not
directly determine roster placement, signing, or later progression.

| Cohort | QB count | Mean OVR | Median | Range | 80+ |
|---|---:|---:|---:|---:|---:|
| Draft2026, before picks | 13 | 63.2 | 62 | 49-84 | 1 |
| Historical Camp, club PYRP=0 (two careers) | 714 | 63.4 | 63 | 46-84 | 8 |
| Historical Camp, drafted rounds 1-7 (reference career) | 353 | 63.8 | 64 | - | 4 |
| Current normalized 2026 opening roster, club PYRP=0 | 10 | 67.0 | 67 | 55-77 | 0 |
| Current opening QBs, natural-position depth 0 | 32 | 84.0 | 83.5 | 70-99 | 25 |
| Current opening QBs, other club depth | 55 | 67.4 | 68 | 53-79 | 0 |

The pre-pick data are in Database/Research/Draft Class/Research Outputs/
Draft2026.csv. That example has 257 eligible prospects across all positions,
mean OVR 63.4 and range 43-84. The 58 Camp checkpoints were read from
F:/Madden 05/FranchiseSim/Run-20261217-223302-30707 and
F:/Madden 05/FranchiseSim/Run-20261218-104021-9377. The two runs have 29 Camps
each. Use live PLAY rows (club TGID 0-31 and PYRP=0); the historical FA QBs
are separate (11). All 38 available BeforeFA/AfterFA checkpoints have 257
DRPL rows but no prospects in PLAY at TGID 1015. These are post-draft/selection
states, not additional fresh scouting samples. In the modern baseline the
current template member 5 and the 32 club PLAY mirrors were validated;
depth-zero groups use each player's natural position.

The published draft_reference in Database/Research/Rosters/Distribution/
ratings.csv is not an independent modern target. It is based on the historical
Camp quantiles in that folder's camp.csv and draft.csv. Its 224-slot target
mean/median is 65.4/65, also 65.4/65 in the 6,445 historical drafted players
used for it. QB target is 63.8/64 (median 62-66 under the +/-2 sensitivity),
also 63.8/64 in the reference career's 353 drafted Camp QBs. Historical
rounded median QB OVR falls from 73 in round 1 to 67.5 in round 2 and 53 in
round 7. These figures cannot by themselves justify raising rookie OVR. The
small current imported rookie sample corroborates a different trait mix,
not a release quota:

| Room | AWR | THP | THA | SPD | ACC |
|---|---:|---:|---:|---:|---:|
| Historical Camp generated QBs, clubs | 60 | 83 | 73 | 58 | 50 |
| Current normalized 2026 club rookies | 49.1 | 88.8 | 74.4 | 66.5 | 71.2 |

The native SQL insertion order maps SPAI 30/31/32/33 to PSTR/PAGI/PSPD/PACC;
34 is PAWR, 37 PTHP, 38 PTHA, and 41 PBTK. These core QB entries use position
source SPAY=0 and independent descriptor SPAG=-1 (15 encoded). Stock QB
PTHA/PTHP/PAWR raw mean draws are about 72.47/82.27/59.06. The draft-specific
acceptance comparisons admit stored native OVR 40 through 85 inclusive
(VAs 7301B4 and 7301B9). The stock unrounded QB OVR response per trait point
is about 0.0705 AGI, 0.2115 SPD, 0.4231 AWR, 0.4936 THP, 0.5641 THA and
0.0705 BTK. ACC has no direct QB OVR term, but is important for simulated QB
rushing. Use the stock calculator, not a guessed cross-position scale; see
Database/Research/Progression/Native.md for PORC and replay.

For an isolated proof, verify stock bins first, then compare edited and
control QB trait bins in matched fresh franchises before any picks (multiple
independently generated classes per arm; repeated saves of one class are not
independent). Check native PLAY values, position count, ranges and OVR tail;
keep a same-class Camp/Week 1 follow-up to measure signing and selection.
An already generated draft class may not redraw when SPAD changes. Keep code,
other positions, draft flow, salaries, roster, PLLO, PWRA, PYRA and durability
fixed during the check. Do not assume one position-wide edit is draft-only:
the weighted generator has at least one additional native caller.

## Current roster versus untouched generated prospects

The fresh NEXT 2026 scouting save contains 257 PLAY prospects and 257 matching DRPL identities before selection. The newly calibrated opening roster was read from its preseason Week 1 save. The older Camp comparison covers 12,935 rostered PYRP=0 player observations in 58 camps across the two 30-year careers. This is not a matched distribution: the pre-pick pool includes prospects who will never sign, and the opening imported cohort is shaped by real NFL roster selection. The top-224 proxy is only a rating sort, not actual CPU picks.

| Cohort | Count | Mean OVR | Median | 75+ | 80+ | 85+ |
|---|---:|---:|---:|---:|---:|---:|
| Fresh generated prospects | 257 | 63.86 | 64 | 26 | 5 | 1 |
| Top 224 by stored OVR (proxy) | 224 | 65.79 | 65 | 26 | 5 | 1 |
| Current opening roster, active rookies | 246 | 72.07 | 71 | 87 | 41 | 6 |
| Current opening roster, active + FA rookies | 312 | 70.12 | 69 | 87 | 41 | 6 |
| Historical club rookies at Camp | 12,935 | 65.32 | - | - | - | - |

The modern opening rookies are substantially stronger as a group, not only because the very top players are better. Position groups show different mechanisms. Values below are means for historical club Camp rookies versus the current club rookie cohort. Combined T/IOL/DE/OLB positions reflect the small modern sample, not native PDRP group merging.

| Position | Historical n | Current n | OVR | SPD | ACC | AGI | AWR |
|---|---:|---:|---|---|---|---|---|
| QB | 714 | 10 | 63.4 -> 67.0 | 57.8 -> 66.5 | 50.4 -> 71.2 | 61.5 -> 67.2 | 59.8 -> 49.1 |
| HB | 877 | 16 | 66.7 -> 71.4 | 81.2 -> 89.2 | 81.3 -> 89.8 | 81.0 -> 84.1 | 59.8 -> 55.4 |
| WR | 1,221 | 33 | 66.5 -> 72.2 | 86.8 -> 90.5 | 84.0 -> 90.8 | 83.1 -> 87.3 | 59.4 -> 57.4 |
| TE | 321 | 10 | 66.5 -> 72.5 | 61.8 -> 74.0 | 66.5 -> 79.3 | 63.0 -> 71.5 | 61.3 -> 59.3 |
| T | 1,172 | 19 | 63.0 -> 72.9 | 36.2 -> 57.8 | 61.4 -> 69.1 | 42.5 -> 51.7 | 60.9 -> 75.3 |
| IOL | 1,553 | 34 | 65.5 -> 72.0 | 37.7 -> 54.3 | 64.6 -> 64.5 | 41.0 -> 52.3 | 61.1 -> 71.0 |
| DE | 1,116 | 25 | 63.7 -> 75.2 | 62.4 -> 69.8 | 62.1 -> 74.6 | 60.7 -> 68.9 | 60.4 -> 63.2 |
| DT | 864 | 20 | 66.0 -> 71.3 | 54.8 -> 60.9 | 54.6 -> 73.6 | 48.9 -> 54.5 | 60.4 -> 59.0 |
| OLB | 1,154 | 15 | 63.7 -> 72.3 | 70.8 -> 81.6 | 73.4 -> 83.8 | 71.9 -> 77.6 | 61.5 -> 58.7 |
| MLB | 667 | 7 | 64.8 -> 73.7 | 67.6 -> 81.0 | 77.0 -> 83.3 | 66.6 -> 77.6 | 62.4 -> 70.3 |
| CB | 1,221 | 25 | 66.2 -> 71.8 | 86.4 -> 90.3 | 83.1 -> 90.8 | 84.1 -> 87.5 | 60.6 -> 56.9 |
| FS | 569 | 12 | 66.0 -> 70.2 | 80.1 -> 86.8 | 79.9 -> 87.9 | 79.2 -> 84.1 | 62.7 -> 56.2 |
| SS | 539 | 11 | 65.9 -> 70.1 | 80.3 -> 88.4 | 79.2 -> 88.4 | 77.0 -> 83.7 | 62.8 -> 56.3 |

The largest gaps do not justify a blanket awareness increase. In particular, QB arm strength averages 83.4 -> 88.8 and accuracy 73.4 -> 74.4, whereas awareness is already about 11 points higher in generated rookies. For IOL, pass blocking is 75.4 -> 75.3 and run blocking 79.4 -> 79.0; the large gap chiefly reflects physical traits and awareness. DE tackling 70.5 -> 71.0 is almost unchanged. Generated durability is also substantially below the new roster (e.g. QB PINJ/PSTA/PTGH 66.7/73.9/69.3 versus 78.9/92.6/91.1), so durability should be evaluated separately; it changes availability and development opportunities.

Verified complete native skill slots from the generator insertion SQL at VA 879440: SPAI 30-49 in order are PSTR, PAGI, PSPD, PACC, PAWR, PCTH, PCAR, PTHP, PTHA, PKPR, PKAC, PBTK, PTAK, PPBK, PRBK, PINJ, PSTA, PTGH, PJMP, PKRT. The position lookup at VA 8D69B0 gives native groups 0 QB, 1 HB, 2 FB, 3 WR, 4 TE, 5 LT/RT, 6 LG/RG, 7 C, 8 LE/RE, 9 DT, 10 LOLB/ROLB, 11 MLB, 12 CB, 13 FS, 14 SS, 15 K, 16 P. These 340 slot/group pairs all have ungrouped descriptors, so a weighted-draw independent model gives a useful sensitivity estimate, not a proof of native class output. Native weight totals sometimes differ slightly from 10,000; use the actual uniform 1..10,000 and last-row fallback, rather than normalizing weights blindly.

An exploratory offline pilot moved core physical and relevant skill bins partway toward the modern active+FA cohort means, with sample shrinkage and unchanged weights, durability, position counts and 40-85 acceptance limits. On 60,000 paired draws per group with native PORC arithmetic, weighted by this class's composition, acceptance-filtered mean shifted 63.58 -> 66.68, median 64 -> 67, p10 53 -> 57, p90 73 -> 76, 75+ 7.56% -> 15.42% and 80+ 1.70% -> 4.11%. This is a sensitivity example, not selected final tuning. The first candidate should be calibrated against actual post-draft selection and especially QB entry quality rather than increasing everyone equally. No live SPAD change has been made.

## Matched scouting-to-Camp validation

Fresh 2026 scouting to 2027 Training Camp, CPU-controlled draft and signings, before drills: 227 prospects matched the subsequent rookie records by POID, names and college (all also retain PGID). There were 223 club rookies, 4 free agents and 30 prospects no longer present. No retained rookie changed any of the 20 checked raw rating fields or OVR. Every one of the 15 generated QBs made a club roster, including two 52 OVR seventh-rounders. This demonstrates that the low entry ratings precede signing and are not a byproduct of offseason regression.

| Outcome | Count | Mean OVR |
|---|---:|---:|
| Scouting prospect pool | 257 | 63.86 |
| Club rookie at Camp | 223 | 65.27 |
| Free agent at Camp | 4 | 50.00 |
| Not present at Camp | 30 | 55.20 |

Club round means 1-7 are 75.3, 66.8, 67.5, 65.6, 63.6, 59.9, 58.2. First-round count 32, fourth round 31; all other rounds 32. Selection lifts the mean only 1.41 points in this class. It does not justify treating the whole pre-pick pool as the signed-roster distribution. The long-term project must modernize positional archetypes (athletic QB and OL/DL/LB, receiving TEs and FBs, etc.) while jointly tuning veteran gains, award frequency, and age-related decline to maintain the approved full distribution. Do not force a uniform entry-OVR boost. Draft group population imbalance, particularly an excess of FBs and shortage of retained TEs, is independent from the rating profile; DRPS appears relevant, but exact count-generation rules are not yet verified.
