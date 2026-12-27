# Table Dictionary

Use the [Table Index](_TableIndex.md) to open a CSV and find its exact game location.
This guide lists native field codes from every exported CSV. Meanings apply only to the table shown.
**Unknown** means we have not verified a translation. Do not infer it from a similar code in another table.
The import helpers `_row` and `_identity` are not Madden fields. Leave them unchanged.

Tables: [CITY](#city) · [COCH](#coch) · [COLL](#coll) · [CTLC](#ctlc) · [CTLG](#ctlg) · [DCHT](#dcht) · [OSUI](#osui) · [OTGO](#otgo) · [OTVI](#otvi) · [OWCI](#owci) · [OWCP](#owcp) · [OWFW](#owfw) · [OWSM](#owsm) · [OWSP](#owsp) · [PLAB](#plab) / [PLAY](#play) · [SADP](#sadp) · [SAYP](#sayp) · [SAYR](#sayr) · [SCHH](#schh) · [SCWE](#scwe) · [SLRI](#slri) · [SMRC](#smrc) · [STAD](#stad) · [TEAM](#team) · [PCDE](#pcde) · [PCKI](#pcki) · [PCKP](#pckp) · [PCNG](#pcng) · [PCOF](#pcof) · [PCOL](#pcol) · [PSDE](#psde) · [PSKI](#pski) · [PSKP](#pskp) · [PSNG](#psng) · [PSOF](#psof) · [PSOL](#psol) / [DRPS](#drps) / [MOPT](#mopt) / [PLLO](#pllo) / [PLPS](#plps) / [PTCB](#ptcb) / [PTDE](#ptde) / [PTDT](#ptdt) / [PTFS](#ptfs) / [PTSS](#ptss) / [PWRA](#pwra) / [PYRA](#pyra) / [SPAD](#spad) / [SPNM](#spnm) / [DRYR](#dryr) / [SBHY](#sbhy)

### Evidence and conflicts

**Confirmed Madden 05 PC tests take precedence** over editor labels, other platforms and later games. A field name alone does not establish its units, valid values or effect. Keep capitalization exact, especially in STAD where `SFBB` and `SFbb` are separate fields.

- [PC appearance tests](Research/Rosters/Appearance.md) establish `PMGS` as rear muscle despite MaddenAmp’s rear fat label. The test did not identify rear fat. The PS2 guide calls the alternate equipment set turf gear, while MaddenAmp calls it team gear. The PC switching rule remains unknown.
- [PC salary research](Research/Rosters/SalaryResearch.md) records differences between `PVTS` and `PTSA`. MaddenAmp calls the PV fields previous contracts. Their update timing on PC is unverified. Use `PTSA`, `PSBO` and `PCON` for current contract totals and term.
- [Owner accounting](Research/Budgets/OwnerAccounting.md), [budget tests](Research/Budgets/Research%20Notes.md) and the [stadium audit](Research/Stadiums/Owner%20Mode%20Audit.md) cover money units and venue lookups. The [franchise inventory](../Franchise/Budgets/Research/Field%20Inventory/README.md) matched all 704 opening prices in the tested saves. Match seating by stadium and item, other prices by city and item.
- Madden references include the [Madden 05 PS2 dictionary](https://github.com/procwin/madden-db-tools/blob/7c036cbc043627291dd61e1b3bb565b394916d32/setup/mdb05_data_dict.ods), [MaddenAmp records](https://github.com/keylimesoda/MaddenAmp/tree/f10982720d17b934ec8cd7d3a4dee5e01f6f1acb/MaddenEditor/Core/Record) and [Madden 08 tables](https://github.com/futurepr0n/Madden08-Explorer/tree/d773cd8d9b7d14db3df8007695447aebd139c560/Madden08.API/src/TDB/Table). Editor-derived labels describe the compatible fields observed here. They have not all been tested in game.
- [NCAA DB Editor definitions](https://github.com/antdroidx/NCAA-DB-Editor/blob/2408f00ad471f40951030eaaf39cd5ddf02a0719/NCAA_XDBE/Resources/definitions.def) supplied leads only. All 253 distinct template `PLAY.PCOL` values resolve to `COLL.COID`. Madden’s player dictionary identifies college and skin tone for `PCOL` and `PSKI`. In SCHH, the two `GFTG` flags occur on Thursday of week index 11 before play, so the tied-game interpretation is unsupported.

## CITY

| Field | Meaning |
|---|---|
| `CPOP` | Population |
| `CREG` | Region code |
| `CTIZ` | Schedule time-zone code: 0 Pacific, 1 Mountain, 2 Central, 3 Eastern. Glendale and El Paso use 1. Not a daylight-saving rule. |
| `CTMD` | Relocation demand score. The native offer path uses it to rank eligible cities and select offer bands. |
| `CYAJ` | Average January temperature |
| `CYAS` | Average September temperature |
| `CYFP` | Fair weather percentage |
| `CYFW` | Early-season weather input; also used independently by the native generator. Not a direct rain percentage. |
| `CYID` | City ID |
| `CYNM` | City name |
| `CYNP` | Local newspaper or news ticker text |
| `CYOM` | Owner Mode relocation pool flag. Candidate selection requires 1, then filters occupied city IDs. |
| `CYRP` | Rain percentage |
| `CYSP` | Snow percentage |
| `CYST` | State name |
| `CYTV` | Kickoff temperature variability. Half the value sets the size of each of two random temperature draws. Not used by the traced local TV offer generator. |
| `CYWP` | Wind percentage |
| `CYWW` | Late-season weather input, blended with CYFW. Not a direct snow percentage. |
| `OROT` | Unknown |
| `OWRC` | Unknown |
| `OWRY` | Unknown |

## COCH

| Field | Meaning |
|---|---|
| `CAGE` | Age |
| `CBSZ` | Body size |
| `CCHM` | Chemistry rating |
| `CCID` | Coach ID |
| `CCLN` | Contract term field |
| `CCLO` | Career regular-season losses |
| `CCPL` | Career postseason losses |
| `CCPM` | Career playoff appearances |
| `CCPW` | Career postseason wins |
| `CCTC` | Unknown |
| `CCTI` | Career regular-season ties |
| `CCWI` | Career regular-season wins |
| `CCWS` | Winning seasons |
| `CDEF` | Defense rating |
| `CDID` | Defensive playbook ID |
| `CDTA` | Defensive aggressiveness |
| `CDTR` | Defensive pass percentage |
| `CDTY` | Base defensive formation code |
| `CETH` | Work ethic rating |
| `CFDA` | CPU drafts players |
| `CFDP` | CPU signs draft picks |
| `CFEX` | CPU control flag |
| `CFFA` | CPU signs free agents |
| `CFFR` | CPU fills roster |
| `CFHL` | Unknown |
| `CFRP` | CPU re-signs players |
| `CFRR` | CPU manages depth chart |
| `CFSH` | Unknown |
| `CFUC` | User control flag |
| `CHAR` | Unknown |
| `CHGT` | Height in inches |
| `CHID` | Head or hair model ID |
| `CHSD` | Unknown |
| `CHTY` | Unknown |
| `CKNW` | Knowledge rating |
| `CLNA` | Coach display name |
| `CLTF` | Last franchise team ID |
| `CLTR` | Last relocated team ID |
| `CMOT` | Motivation rating |
| `COFF` | Offense rating |
| `COPS` | Coaching role code |
| `COTA` | Offensive aggressiveness |
| `COTR` | Offensive pass percentage |
| `COTY` | Unknown |
| `CPID` | Offensive playbook ID |
| `CPSF` | Face ID |
| `CRBT` | Running back carry split (%) |
| `CRDB` | Defensive backs rating |
| `CRDL` | Defensive line rating |
| `CRKS` | Kicking rating |
| `CRLB` | Linebackers rating |
| `CROL` | Offensive line rating |
| `CRPS` | Punting rating |
| `CRQB` | Quarterbacks rating |
| `CRRB` | Running backs rating |
| `CRSA` | Safeties rating |
| `CRWR` | Wide receivers rating |
| `CSAL` | Coach salary |
| `CSBL` | Super Bowl losses |
| `CSBW` | Super Bowl wins |
| `CSKI` | Skin tone code |
| `CSPC` | Unknown |
| `CSXP` | Portrait ID |
| `CTgw` | Glasses flag |
| `CThg` | Unknown |
| `CWPL` | Former player flag |
| `TGID` | Assigned team ID |

## COLL

| Field | Meaning |
|---|---|
| `COID` | College ID referenced by PLAY.PCOL |
| `CONA` | College name |
| `COTI` | College team ID |

## CTLC

| Field | Meaning |
|---|---|
| `CTLS` | Logo group key linking name variants to CTLG.CTLS |
| `TDNA` | Team name variant |
| `TLGL` | Team logo ID |

## CTLG

| Field | Meaning |
|---|---|
| `CTDN` | Logo display name |
| `CTLD` | Logo data code (shared by some entries) |
| `CTLI` | Unique logo index |
| `CTLS` | Logo key referenced by CTLC.CTLS |

## DCHT

| Field | Meaning |
|---|---|
| `PGID` | Player ID |
| `PPOS` | Depth chart position code |
| `TGID` | Team ID |
| `ddep` | Depth chart order |

## OSUI

| Field | Meaning |
|---|---|
| `STID` | Stadium upgrade ID |
| `STRY` | Unknown — upgrade values 0, 1 and 2. Eligibility rules unverified |
| `STUB` | Unknown |
| `STUC` | Purchase cost ($50,000 per unit) |
| `STUF` | Unknown |
| `STUM` | Annual maintenance adjustment (signed 16-bit, $50,000 per unit) |
| `STUN` | Upgrade name |
| `SUDE` | Upgrade description |
| `SUII` | Unknown |

## OTGO

| Field | Meaning |
|---|---|
| `OWGP` | Opening price for this team and item |
| `OWGT` | Item code (0–5 seating, 6–16 concessions and merchandise, 17–21 parking) |
| `TGID` | Template team ID. Match to TEAM.TOID when comparing franchise saves |

## OTVI

| Field | Meaning |
|---|---|
| `OTVI` | Annual TV offer ($50,000 per unit) |
| `OTVM` | Local TV offer tier: highest catalog threshold not exceeding TEAM.TPSW (previous-season wins). |
| `OWTY` | TV contract term in years |

## OWCI

| Field | Meaning |
|---|---|
| `CADH` | December average high |
| `CADO` | December average low |
| `CASH` | September average high |
| `CASO` | September average low |
| `CAVI` | Average household income |
| `CGPT` | Annual population growth (signed whole percent) |
| `CIAA` | Unknown — values appear to encode a single-precision factor |
| `CMPX` | Map X coordinate (IEEE 754 single-precision bits) |
| `CMPY` | Map Y coordinate (IEEE 754 single-precision bits) |
| `CWTY` | Typical weather (0 sun, 1 rain, 2 snow) |
| `CYID` | City ID |

## OWCP

| Field | Meaning |
|---|---|
| `CYID` | City ID |
| `OGRN` | Item display name |
| `OMTY` | Merchandise category code (0 also used for food and parking) |
| `OWGA` | Local reference price |
| `OWGT` | Item code shared with OTGO |
| `URID` | Item variant ID (can repeat across item types) |

## OWFW

| Field | Meaning |
|---|---|
| `OFAE` | Unknown — weekly values decode as single-precision fractions |
| `OFBE` | Unknown — weekly values decode as single-precision fractions |
| `SEWN` | Season week index |

## OWSM

| Field | Meaning |
|---|---|
| `OWEM` | Base annual stadium maintenance ($50,000 per unit) |
| `SGID` | Stadium ID |

## OWSP

| Field | Meaning |
|---|---|
| `OGRN` | Seating category name |
| `OWGA` | Reference price for this seating category |
| `OWGT` | Seating category code shared with OTGO (0–5) |
| `SGID` | Stadium ID (127 has a separate price set) |

## PLAB

| Field | Meaning |
|---|---|
| `BGID` | Native playbook ID (unique together with BOFF; read-only) |
| `BNAM` | Playbook display name, up to 20 ASCII characters plus NUL |
| `BOFF` | Offensive playbook flag (read-only) |
| `BORD` | Menu display order (read-only) |
| `PI34` | Native 3-4 flag (read-only) |

Both member 4 and 9 PLAB tables mirror the 32 named team offensive playbooks. Keep the two copies equal; generic playbooks remain stock.

## PLAY

| Field | Meaning |
|---|---|
| `PACC` | Acceleration |
| `PAGE` | Age |
| `PAGI` | Agility |
| `PAWR` | Awareness |
| `PBRE` | Nasal strip (0 none, 1 white, 2 black) |
| `PBTK` | Break tackle |
| `PCAR` | Carrying |
| `PCEL` | Unknown — celebration is an untested MaddenAmp suggestion for 2005 |
| `PCHS` | Shoulder pad shelf |
| `PCMT` | Commentary audio reference |
| `PCOL` | College ID → COLL.COID |
| `PCON` | Total contract years |
| `PCPH` | Career phase |
| `PCTH` | Catching |
| `PCYL` | Contract years remaining |
| `PDPI` | Draft pick |
| `PDRO` | Draft round |
| `PEYE` | Eye paint (0 none, 1 black) |
| `PFAS` | Arm fat |
| `PFCS` | Calf fat |
| `PFEx` | Face ID (PC asset mapping unverified) |
| `PFGE` | Face shape |
| `PFGS` | Unknown — rear fat is provisional. TESTREAR.ros showed no change |
| `PFHO` | Free agent holdout |
| `PFHS` | Thigh fat |
| `PFMK` | Facemask |
| `PFNA` | First name |
| `PFPB` | Pro Bowl selection flag |
| `PFTS` | Body fat |
| `PGID` | Player ID |
| `PGSL` | Sleeve selection, first set |
| `PHAN` | Handedness code |
| `PHCL` | Hair color |
| `PHED` | Hair style |
| `PHGT` | Height in inches |
| `PHLM` | Helmet type |
| `PICN` | NFL icon flag |
| `PIMP` | Importance rating |
| `PINJ` | Injury rating |
| `PJEN` | Jersey number |
| `PJER` | Jersey sleeve code |
| `PJMP` | Jumping |
| `PJTY` | First-name lettering on jersey |
| `PKAC` | Kick accuracy |
| `PKPR` | Kick power |
| `PKRT` | Kick return |
| `PLEL` | Left elbow equipment, first set |
| `PLHA` | Left hand equipment, first set |
| `PLHY` | Last healthy year (editor label, constant 33 here) |
| `PLNA` | Last name |
| `PLPL` | Unknown — constant 100 in the template |
| `PLSH` | Left shoe |
| `PLSS` | Shoe size |
| `PLTH` | Left leg equipment (knee or thigh placement unverified) |
| `PLWR` | Left wrist equipment, first set |
| `PMAS` | Arm muscle |
| `PMCS` | Calf muscle |
| `PMGS` | Rear muscle slider — [confirmed by TESTREAR.ros](Research/Rosters/Appearance.md#create-a-player-follow-up) |
| `PMHS` | Thigh muscle |
| `PMOR` | Player morale |
| `PMPC` | Mouthpiece (0 none, 1 white, 2 black, 3 team color) |
| `PMTS` | Visual body weight slider, separate from PWGT |
| `PMUS` | Muscle option (separate from PUTS, effect unverified) |
| `PNEK` | Neck pad |
| `POID` | Original player ID |
| `POPS` | Original position code |
| `POVR` | Overall rating |
| `PPBK` | Pass blocking |
| `PPOS` | Position code |
| `PPTI` | Previous team ID |
| `PQGS` | Rear shape slider (PS2 label, unchanged in TESTREAR.ros) |
| `PQTS` | Flak jacket |
| `PRBK` | Run blocking |
| `PREL` | Right elbow equipment, first set |
| `PRHA` | Right hand equipment, first set |
| `PRSH` | Right shoe |
| `PRTH` | Right leg equipment (knee or thigh placement unverified) |
| `PRWR` | Right wrist equipment, first set |
| `PSBO` | Total signing bonus |
| `PSBS` | Overall body build |
| `PSKI` | Skin tone code |
| `PSPD` | Speed |
| `PSTA` | Stamina |
| `PSTM` | Unknown — sleeve temperature threshold suggested by MaddenAmp |
| `PSTR` | Strength |
| `PSTY` | Throw style |
| `PSXP` | Portrait ID |
| `PTAK` | Tackling |
| `PTAL` | Left tattoo |
| `PTAR` | Right tattoo |
| `PTEN` | Player tendency code |
| `PTGH` | Toughness |
| `PTHA` | Throw accuracy |
| `PTHP` | Throw power |
| `PTPS` | Thigh pads |
| `PTSA` | Total contract salary |
| `PTSL` | Sleeve selection, alternate set |
| `PTSS` | Shoulder pad height |
| `PUCL` | Unknown |
| `PUTS` | Body muscle |
| `PVCO` | Secondary contract term in years |
| `PVIS` | Visor (0 none, 1 clear, 2 dark, 3 amber) |
| `PVSB` | Secondary signing bonus ($10,000 units) |
| `PVTS` | Secondary total salary ($10,000 units, may differ from PTSA) |
| `PWGT` | Weight in pounds minus 160 |
| `PWSS` | Shoulder pad width |
| `PYRP` | Years pro |
| `PYWT` | Years with team |
| `TGID` | Assigned team ID |
| `TLEL` | Left elbow equipment, alternate set |
| `TLHA` | Left hand equipment, alternate set |
| `TLWR` | Left wrist equipment, alternate set |
| `TREL` | Right elbow equipment, alternate set |
| `TRHA` | Right hand equipment, alternate set |
| `TRWR` | Right wrist equipment, alternate set |

## SADP

| Field | Meaning |
|---|---|
| `PDRP` | Salary position group |
| `SBID` | Signing-bonus demand anchor |
| `SBLA` | Unknown |
| `SBMA` | Unknown |
| `SFAT` | Top-five salary benchmark (member 3 only; effect on ordinary asks unverified) |
| `SIDO` | Base annual demand anchor |
| `SMAD` | Band maximum (not the separate global offer ceiling) |
| `SMID` | Band minimum |
| `SRRI` | Salary rating tier |

## SAYP

| Field | Meaning |
|---|---|
| `PYRP` | Years of professional experience |
| `SMID` | Minimum salary in dollars for this experience level |

## SAYR

| Field | Meaning |
|---|---|
| `SCIP` | Annual salary cap increase (%) |
| `SEYR` | Season index |
| `SLIP` | Annual salary market growth (%) — [tested independently of cap growth](Research/Budgets/Research%20Notes.md) |

## SCHH

| Field | Meaning |
|---|---|
| `GASC` | Away score |
| `GATG` | Away team ID |
| `GDAT` | Day code (0 Thursday, 3 Sunday, 4 Monday) |
| `GFHU` | Human user flag |
| `GFOT` | Overtime flag |
| `GFTG` | Special Thursday game flag (both week 11 Thursday games, likely Thanksgiving) |
| `GHSC` | Home score |
| `GHTG` | Home team ID |
| `GSTA` | Game state flag (0 for playoff rounds through the Super Bowl, 1 elsewhere in this template) |
| `GTOD` | Kickoff time in minutes after midnight |
| `SEWN` | Week index (preseason 0–2, regular season 0–17, postseason 18–22 in this export) |
| `SEWT` | Phase code (0 preseason, 25 regular, 50 wild card, 75 divisional, 100 conference, 125 Super Bowl, 150 Pro Bowl) |
| `SEYR` | Season index |
| `SGNM` | Game number within week |

## SCWE

| Field | Meaning |
|---|---|
| `PPRD` | Performance progression period (0 preseason, 1-3 regular, 4 playoffs, 5 Super Bowl; absent row treated as 7) |
| `PRAR` | Progression award flag; a participating team can be eligible in this week or one week earlier when idle in the flagged week |
| `SEST` | Season phase (9 preseason, 0 regular season/postseason) |
| `SEWN` | Zero-based week in the phase; NEXT regular indexes 0-17, playoffs 18-21 |

## SLRI

| Field | Meaning |
|---|---|
| `RFA1` | Restricted free agent tender 1 in dollars |
| `RFA2` | Restricted free agent tender 2 in dollars |
| `RFA3` | Restricted free agent tender 3 in dollars |
| `RFA4` | Restricted free agent tender 4 in dollars |
| `SAIP` | Unknown |
| `SAMU` | Salary adjustment step in dollars |
| `SCAD` | Salary cap in dollars |
| `SIIP` | Unknown — MaddenAmp suggests a salary increase percentage. Both SIIP and SAIP are 2 here, with no isolated growth test |
| `SMAD` | Global annual salary offer ceiling in dollars ([PC test](Research/Budgets/Negotiations.md)) |

## SMRC

| Field | Meaning |
|---|---|
| `MRDS` | Record date or season year (text) |
| `MRHD` | Player portrait ID or zero-based team index, depending on record type |
| `MRHN` | Record holder display name, with historical team code for players |
| `MRID` | Record category ID, keyed to MREC in archive member 4 |
| `MRON` | Opponent display name |
| `MRUN` | User display name (CPU for historical records) |
| `MRVA` | Whole-number record value; QB rating uses tenths |

## STAD

| Field | Meaning |
|---|---|
| `CYID` | Venue city ID |
| `SCAP` | Total seating capacity |
| `SCCS` | Club seats |
| `SCLB` | Luxury boxes |
| `SCLL` | Lower level seats |
| `SCML` | Middle level seats |
| `SCUE` | Upper end zone seats |
| `SCUL` | Upper level seats |
| `SFBB` | Unknown |
| `SFTI` | Unknown |
| `SFTY` | Field type code |
| `SFWE` | Unknown |
| `SFbb` | Unknown |
| `SGID` | Stadium ID |
| `SGRT` | Unknown |
| `SIOT` | Unknown |
| `SKTY` | Unknown |
| `SNAM` | Stadium name |
| `SORD` | Stadium row order in this export |
| `SORI` | Unknown |
| `SP00` | North end zone deck 1 part code |
| `SP01` | North end zone deck 2 part code |
| `SP02` | North end zone deck 3 part code |
| `SP03` | Northwest corner part code |
| `SP04` | Northeast corner part code |
| `SP05` | South end zone deck 1 part code |
| `SP06` | South end zone deck 2 part code |
| `SP07` | South end zone deck 3 part code |
| `SP08` | Southwest corner part code |
| `SP09` | Southeast corner part code |
| `SP10` | East sideline deck 1 part code |
| `SP11` | East sideline deck 2 part code |
| `SP12` | East sideline deck 3 part code |
| `SP13` | West sideline deck 1 part code |
| `SP14` | West sideline deck 2 part code |
| `SP15` | West sideline deck 3 part code |
| `SP16` | Roof lighting part code |
| `SP17` | Roof part code |
| `SP18` | Unknown |
| `SP19` | End zone walls part code |
| `SP20` | Sideline pattern part code |
| `SP21` | Playing surface part code |
| `SP22` | Unknown |
| `SP23` | Unknown |
| `SP24` | End zone background part code |
| `SP25` | Backdrop part code |
| `SRAT` | Stadium rating |
| `SRES` | Stadium asset reference |
| `SSft` | Unknown |
| `STPR` | Practice venue flag |
| `STRY` | Climate control flag |
| `STRr` | Unknown |
| `STYP` | Stadium type code |
| `STcl` | Unknown |
| `STfc` | Unknown |
| `STgg` | Unknown |
| `STlc` | Unknown |
| `STll` | Unknown |
| `STlr` | Unknown |
| `STrf` | Unknown |
| `STri` | Unknown |
| `STrl` | Unknown |
| `STrr` | Unknown |
| `STxt` | Unknown |
| `SUID` | Secondary venue identifier, distinct from SGID |
| `SUTf` | Unknown |
| `SYRO` | Stadium age in years |
| `Stlc` | Unknown |
| `TMNA` | Team name |
| `stcr` | Unknown |

## TEAM

This section combines TEAM exports. STREAM.TEAM.csv omits CART, CTHT, TFET and TFLO.

| Field | Meaning |
|---|---|
| `CART` | Custom art filename |
| `CGID` | Conference ID |
| `CTHT` | Unknown |
| `CYID` | Market city ID |
| `DGID` | Division ID |
| `DISN` | Sort order within division |
| `FRID` | Franchise ID |
| `LGID` | League ID |
| `SGID` | Home stadium ID |
| `TAUO` | Unknown |
| `TAss` | Unknown |
| `TAth` | Unknown |
| `TB2B` | Secondary color blue (RGB) |
| `TB2G` | Secondary color green (RGB) |
| `TB2R` | Secondary color red (RGB) |
| `TBCB` | Primary color blue (RGB) |
| `TBCG` | Primary color green (RGB) |
| `TBCR` | Primary color red (RGB) |
| `TCDO` | Team decal ID |
| `TCHE` | Unknown |
| `TCRP` | Crowd color palette |
| `TCTX` | Coach apparel reference |
| `TDNA` | Displayed team name |
| `TDPB` | Defensive playbook |
| `TDRI` | Team order index |
| `TEZ1` | Endzone 1 logo |
| `TEZ2` | Endzone 2 logo |
| `TFET` | Unknown |
| `TFLO` | Unknown |
| `TFTL` | Unknown |
| `TGID` | Team ID |
| `TGPT` | Goalpost logo ID |
| `TGRP` | Unknown |
| `TLGL` | Team main logo |
| `TLGS` | Helmet logo ID |
| `TLNA` | Team location text |
| `TLSA` | Unknown |
| `TMFL` | Midfield logo ID |
| `TMNC` | Team nickname |
| `TMSA` | Team payroll (units of $10,000) |
| `TOID` | Original team ID |
| `TOPB` | Offensive playbook |
| `TORD` | Roster display order |
| `TPSL` | Previous season losses |
| `TPST` | Previous season ties |
| `TPSW` | Previous season wins |
| `TRDB` | Defensive backs rating |
| `TRDE` | Defense rating |
| `TRDL` | Defensive line rating |
| `TREP` | Team reputation |
| `TRLB` | Linebackers rating |
| `TROF` | Offense rating |
| `TROL` | Offensive line rating |
| `TROV` | Overall rating |
| `TRQB` | Quarterbacks rating |
| `TRRB` | Running backs rating |
| `TRST` | Special teams rating |
| `TRV1` | Rival team ID 1 |
| `TRV2` | Rival team ID 2 |
| `TRV3` | Rival team ID 3 |
| `TSHO` | Team shoe color |
| `TSID` | Unknown |
| `TSNA` | Short team code |
| `TSOW` | Unknown |
| `TTYP` | Team type code |
| `TUAW` | Away uniform ID |
| `TUHO` | Home uniform ID |
| `TVIS` | Unknown |
| `TVQS` | Unknown |
| `TWRR` | Wide receivers rating |

## PCDE

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `cdpd` | Passes defended |
| `cdta` | Tackles |
| `cdtl` | Tackles for loss |
| `clbl` | Blocks |
| `clff` | Forced fumbles |
| `clfr` | Fumbles recovered |
| `clft` | Fumble return TD |
| `clfy` | Fumble return yards |
| `clsa` | Safeties |
| `clsk` | Sacks (check scale) |
| `csin` | Interceptions |
| `csit` | Interception TD |
| `csiy` | Interception return yards |
| `cslR` | Long interception return |

## PCKI

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `ckaa` | Field goal attempts 1-29 yards |
| `ckac` | Field goal attempts 30-39 yards |
| `ckad` | Field goal attempts 40-49 yards |
| `ckae` | Field goal attempts 50+ yards |
| `ckea` | Extra points attempted |
| `ckeb` | Extra points blocked |
| `ckem` | Extra points made |
| `ckfL` | Long field goal |
| `ckfa` | Field goals attempted |
| `ckfb` | Field goals blocked |
| `ckfm` | Field goals made |
| `ckma` | Field goal makes 1-29 yards |
| `ckmc` | Field goal makes 30-39 yards |
| `ckmd` | Field goal makes 40-49 yards |
| `ckme` | Field goal makes 50+ yards |
| `cknk` | Kickoffs |
| `cktb` | Kickoff touchbacks |
| `cpat` | Punts |
| `cpbl` | Blocked punts |
| `cplN` | Long punt |
| `cpny` | Net punt yards |
| `cppt` | Punts inside 20 |
| `cptb` | Punt touchbacks |
| `cpya` | Punt yards |

## PCKP

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `crkL` | Long kick return |
| `crka` | Kick returns |
| `crkt` | Kick return TD |
| `crky` | Kick return yards |
| `crpL` | Long punt return |
| `crpa` | Punt returns |
| `crpt` | Punt return TD |
| `crpy` | Punt return yards |

## PCNG

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `cgmp` | Games played |

## PCOF

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `caat` | Pass attempts |
| `cacm` | Completions |
| `cain` | Interceptions thrown |
| `calN` | Long pass |
| `casa` | Times sacked |
| `catd` | Passing TD |
| `caya` | Passing yards |
| `ccca` | Receptions |
| `ccdr` | Drops |
| `ccrL` | Long reception |
| `cctd` | Receiving TD |
| `ccya` | Receiving yards |
| `ccyc` | Yards after catch |
| `cu2y` | Runs of 20+ yards |
| `cuat` | Rush attempts |
| `cubt` | Broken tackles |
| `cufu` | Fumbles |
| `culN` | Long run |
| `cutd` | Rushing TD |
| `cuya` | Rushing yards |
| `cuyh` | Yards after contact |

## PCOL

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `copa` | Pancakes |
| `cosa` | Sacks allowed |

## PSDE

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `SEYR` | Season offset |
| `sdpd` | Passes defended |
| `sdta` | Tackles |
| `sdtl` | Tackles for loss |
| `slbl` | Blocks |
| `slff` | Forced fumbles |
| `slfr` | Fumbles recovered |
| `slft` | Fumble return TD |
| `slfy` | Fumble return yards |
| `slsa` | Safeties |
| `slsk` | Sacks (check scale) |
| `ssin` | Interceptions |
| `ssit` | Interception TD |
| `ssiy` | Interception return yards |
| `sslR` | Long interception return |

## PSKI

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `SEYR` | Season offset |
| `skaa` | Field goal attempts 1-29 yards |
| `skac` | Field goal attempts 30-39 yards |
| `skad` | Field goal attempts 40-49 yards |
| `skae` | Field goal attempts 50+ yards |
| `skea` | Extra points attempted |
| `skeb` | Extra points blocked |
| `skem` | Extra points made |
| `skfL` | Long field goal |
| `skfa` | Field goals attempted |
| `skfb` | Field goals blocked |
| `skfm` | Field goals made |
| `skma` | Field goal makes 1-29 yards |
| `skmc` | Field goal makes 30-39 yards |
| `skmd` | Field goal makes 40-49 yards |
| `skme` | Field goal makes 50+ yards |
| `sknk` | Kickoffs |
| `sktb` | Kickoff touchbacks |
| `spat` | Punts |
| `spbl` | Blocked punts |
| `splN` | Long punt |
| `spny` | Net punt yards |
| `sppt` | Punts inside 20 |
| `sptb` | Punt touchbacks |
| `spya` | Punt yards |

## PSKP

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `SEYR` | Season offset |
| `srkL` | Long kick return |
| `srka` | Kick returns |
| `srkt` | Kick return TD |
| `srky` | Kick return yards |
| `srpL` | Long punt return |
| `srpa` | Punt returns |
| `srpt` | Punt return TD |
| `srpy` | Punt return yards |

## PSNG

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `SEYR` | Season offset |
| `sgYY` | Historical team ID |
| `sgmp` | Games played |

## PSOF

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `SEYR` | Season offset |
| `saat` | Pass attempts |
| `sacm` | Completions |
| `sain` | Interceptions thrown |
| `salN` | Long pass |
| `sasa` | Times sacked |
| `satd` | Passing TD |
| `saya` | Passing yards |
| `scca` | Receptions |
| `scdr` | Drops |
| `scrL` | Long reception |
| `sctd` | Receiving TD |
| `scya` | Receiving yards |
| `scyc` | Yards after catch |
| `su2y` | Runs of 20+ yards |
| `suat` | Rush attempts |
| `subt` | Broken tackles |
| `sufu` | Fumbles |
| `sulN` | Long run |
| `sutd` | Rushing TD |
| `suya` | Rushing yards |
| `suyh` | Yards after contact |

## PSOL

| Field | Meaning |
|---|---|
| `PGID` | Player game ID |
| `SEYR` | Season offset |
| `sopa` | Pancakes |
| `sosa` | Sacks allowed |

## DRPS

Native grouped-position roster constraints. Keep corresponding PLPS minima synchronized; the tested TE minimum is 3 in both tables.

| Field | Meaning |
|---|---|
| `PDRP` | Native grouped position code (17 rows). |
| `PORI` | Unknown |
| `PPDF` | Unknown |
| `PPGR` | Unknown |
| `PPIA` | Minimum available group count. |
| `PPIM` | Unknown |
| `PPIR` | Required total group roster count. |
| `PPOS` | Natural position code associated with the group. |
| `PPPS` | Unknown |
| `PPSG` | Unknown |

## MOPT

Native franchise option rows in members 3 and 6. These are not blanket runtime feature toggles; do not change unverified fields.

| Field | Meaning |
|---|---|
| `FNDR` | Unknown |
| `MCPL` | Unknown |
| `MMFA` | Unknown; exact SIM048 native option value preserved in both physical copies. Do not change without reverse-engineering. |
| `MNSE` | Unknown |
| `MOAC` | Unknown |
| `MOEC` | Unknown |
| `MOEN` | Read with OGIO by the native injury-persistence gate; full option meaning unverified. |
| `MOEO` | Unknown |
| `MOOC` | Unknown |
| `MORS` | Unknown |
| `MRPL` | Unknown |
| `OAUS` | Unknown |
| `OBOX` | Unknown |
| `OCNS` | Unknown |
| `OCRB` | Unknown |
| `ODCP` | Unknown |
| `OFDN` | Unknown |
| `OFFT` | Unknown |
| `OFNT` | Unknown |
| `OFPT` | Unknown |
| `OFST` | Unknown |
| `OGIO` | Read by the native injury-persistence transfer gate; full option meaning unverified. |
| `OIMR` | Unknown |
| `OLRC` | Unknown |
| `OMRM` | Unknown |
| `ONWT` | Unknown |
| `OPBA` | Unknown |
| `OPFD` | Unknown |
| `OPLP` | Native stock player-progression option (1 enables the original award path); replacement runtime separately controls actual progression. |
| `OPRS` | Unknown |
| `OPTA` | Unknown |
| `OPTG` | Unknown |
| `OSBH` | Unknown |
| `OSFS` | Unknown |
| `OSHI` | Unknown |
| `OSPS` | Unknown |
| `OTCA` | Unknown |
| `OTRC` | Unknown |
| `OVSA` | Unknown |
| `OWLP` | Unknown |

## PLLO

Legacy native eligibility cutoffs; see Franchise/Player Progression/Native Research/Native.md. The replacement engine governs actual development; do not assume editing these thresholds alone changes current gameplay.

| Field | Meaning |
|---|---|
| `PCPH` | Career phase index. |
| `PDRP` | Native position group. |
| `PL1P` | Low award performance-point threshold. |
| `PL2P` | Middle award performance-point threshold. |
| `PL3P` | High award performance-point threshold. |
| `PLSP` | Native no-appearance score and negative-award boundary. |
| `PRGR` | Pre-award overall tier index. |

## PLPS

Native natural-position roster constraints. See Franchise/Depth Chart/Technical Guide.md for PPIR/PPIA and matching grouped table.

| Field | Meaning |
|---|---|
| `PDRP` | Native grouped position code. |
| `PORI` | Unknown |
| `PPDF` | Unknown |
| `PPGR` | Unknown |
| `PPIA` | Minimum available (not injured) player count. |
| `PPIM` | Unknown |
| `PPIR` | Required total roster count for this natural position. |
| `PPOS` | Natural position code (21 rows). |
| `PPPS` | Unknown |
| `PPSG` | Unknown |

## PTCB

Legacy native performance-scoring grid. See Franchise/Player Progression/Native Research/Native.md for exact stat terms and scoring; active replacement progression must be validated separately.

| Field | Meaning |
|---|---|
| `PPRD` | Native progression scoring period index. |
| `PSIT` | Opponent rating/situation index. |
| `PSTP` | Signed 6-bit performance score weight (native 63 represents -1). |
| `PSTT` | Stat/term index specific to this position scorer. |

## PTDE

Legacy native performance-scoring grid. See Franchise/Player Progression/Native Research/Native.md for exact stat terms and scoring; active replacement progression must be validated separately.

| Field | Meaning |
|---|---|
| `PPRD` | Native progression scoring period index. |
| `PSIT` | Opponent rating/situation index. |
| `PSTP` | Signed 6-bit performance score weight (native 63 represents -1). |
| `PSTT` | Stat/term index specific to this position scorer. |

## PTDT

Legacy native performance-scoring grid. See Franchise/Player Progression/Native Research/Native.md for exact stat terms and scoring; active replacement progression must be validated separately.

| Field | Meaning |
|---|---|
| `PPRD` | Native progression scoring period index. |
| `PSIT` | Opponent rating/situation index. |
| `PSTP` | Signed 6-bit performance score weight (native 63 represents -1). |
| `PSTT` | Stat/term index specific to this position scorer. |

## PTFS

Legacy native performance-scoring grid. See Franchise/Player Progression/Native Research/Native.md for exact stat terms and scoring; active replacement progression must be validated separately.

| Field | Meaning |
|---|---|
| `PPRD` | Native progression scoring period index. |
| `PSIT` | Opponent rating/situation index. |
| `PSTP` | Signed 6-bit performance score weight (native 63 represents -1). |
| `PSTT` | Stat/term index specific to this position scorer. |

## PTSS

Legacy native performance-scoring grid. See Franchise/Player Progression/Native Research/Native.md for exact stat terms and scoring; active replacement progression must be validated separately.

| Field | Meaning |
|---|---|
| `PPRD` | Native progression scoring period index. |
| `PSIT` | Opponent rating/situation index. |
| `PSTP` | Signed 6-bit performance score weight (native 63 represents -1). |
| `PSTT` | Stat/term index specific to this position scorer. |

## PWRA

Legacy native award packages; see Franchise/Player Progression/Native Research/Native.md. Replacement progression may intercept writes; preserve tested values unless the active route is verified.

| Field | Meaning |
|---|---|
| `PDRP` | Native position group. |
| `PGAW` | Signed 5-bit awareness delta. |
| `PGBT` | Signed 5-bit break tackle delta. |
| `PGCA` | Signed 5-bit carrying attribute delta. |
| `PGCT` | Signed 5-bit catching delta. |
| `PGKA` | Signed 5-bit kick accuracy delta. |
| `PGKR` | Signed 5-bit kick return delta. |
| `PGPB` | Signed 5-bit pass blocking delta. |
| `PGRB` | Signed 5-bit run blocking delta. |
| `PGSA` | Signed 5-bit stamina delta. |
| `PGTA` | Signed 5-bit throw accuracy delta. |
| `PGTK` | Signed 5-bit tackling delta. |
| `PLEV` | Native selected award level. |
| `PRGR` | Starting overall tier index. |

## PYRA

Legacy annual physical multipliers; see Franchise/Player Progression/Native Research/Native.md. The replacement progression runtime determines actual live policy; these retained native values are not standalone active tuning controls.

| Field | Meaning |
|---|---|
| `PDRP` | Native position group. |
| `PGAC` | Annual acceleration multiplier, integer percent. |
| `PGAG` | Annual agility multiplier, integer percent. |
| `PGIN` | Annual injury resistance multiplier, integer percent. |
| `PGJU` | Annual jumping multiplier, integer percent. |
| `PGKP` | Annual kick power multiplier, integer percent. |
| `PGSM` | Annual stamina multiplier, integer percent. |
| `PGSP` | Annual speed multiplier, integer percent. |
| `PGST` | Annual strength multiplier, integer percent. |
| `PGTP` | Annual throw power multiplier, integer percent. |
| `PRGR` | Pre-pass overall tier index. |
| `PYRP` | Effective experience index (native annual pass). |

## SPAD

Native generated-rookie recipes; see Database/Research/Draft Class/TECHNICAL.md and Stock.md for mapped attribute slots and weights.

| Field | Meaning |
|---|---|
| `PDRP` | Native draft position group. |
| `SAOR` | Range ordering index. |
| `SPAA` | Inclusive maximum rating for the selected interval. |
| `SPAI` | Native draft attribute slot. |
| `SPAM` | Inclusive minimum rating for the selected interval. |
| `SPAP` | Range selection weight; per group/attribute total 10000. |


## SPNM

Weighted first-name lookup for generated prospects. Repeated spellings are deliberate weights; preserve each native slot and the verified 11-byte text width. See [Draft Names research](../Franchise/Draft%20Names/Research.md). The reviewed source has 41,537 rows; the generated native draft accessed unsigned slot indices above 32,767.

| Field | Meaning |
|---|---|
| `PFNA` | First name (ASCII, maximum 11 bytes) |
| `SPSL` | Native unsigned 16-bit lookup slot; identity, not a rating or weight |

## DRYR

Weighted surname lookup. Repeated spellings preserve frequency; Jr, II and III suffix variants are included only where the complete surname fits the native 13-byte field. See [Draft Names research](../Franchise/Draft%20Names/Research.md). Reviewed source has 40,156 rows.

| Field | Meaning |
|---|---|
| `PLNA` | Last name (ASCII, maximum 13 bytes) |
| `SPSL` | Native unsigned 16-bit lookup slot; identity, not a rating or weight |

## SBHY

Super Bowl history, with two physical template copies. Preserve identical shared field values and row order in members 3 and 9; member 3 contains CART, absent in member 9. Historical team logos and the event-logo selector are paired runtime/archive inputs; do not independently reassign these IDs. The reviewed history contains 120 rows (two teams per Super Bowl I–LX).

| Field | Meaning |
|---|---|
| `tsq1` | Points scored in quarter 1 |
| `tsq2` | Points scored in quarter 2 |
| `tsq3` | Points scored in quarter 3 |
| `tsq4` | Points scored in quarter 4 |
| `tsq5` | Combined overtime points |
| `tsq6` | Final score |
| `TDNA` | Two-digit season and historical team nickname (16 ASCII bytes maximum) |
| `THOA` | Designated home (1) or away (0) |
| `TLGL` | Native historical team logo index |
| `SEYL` | Super Bowl ordinal minus one |
| `TTYP` | Record type; 0 real historical game |
| `CART` | Unknown; existing historical rows empty |
| `tsga` | Giveaways |
| `tsta` | Takeaways |
| `ts3c` | Third-down conversions |
| `ts3d` | Third-down attempts |
| `ts4c` | Fourth-down conversions |
| `ts4d` | Fourth-down attempts |
| `ts1d` | First downs |
| `tspe` | Penalties |
| `tsPy` | Penalty yards |
| `tsop` | Net passing yards |
| `tsor` | Net rushing yards |
| `tsoy` | Total net offensive yards |
| `tskr` | Kickoff return yards |
| `tspr` | Punt return yards |
| `tspt` | Possession time in seconds |
| `tsTy` | Total net offense plus kickoff, punt and interception return yards (official return total convention) |
