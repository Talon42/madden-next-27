# PC Patch 6 player development and decline

**The main controls are independent native tables.** Game results generate points, PLLO sets the cutoffs and PWRA supplies a signed package. PYRA separately applies annual physical percentages. Draft entry uses SPAD. None of these four requires a new executable formula. Their effects interact through roster opportunity and the next stored OVR tier. No rate changes have been made or selected.

[Lever matrix](native_levers.csv)  |  [77 code sites with RVA, bytes and disassembly](native_sites.csv)  |  [30 table schemas](native_tables.csv)  |  [Decoded parameters, local only](Evidence%20Data/native)  |  [Python formulas](replay.py)  |  [Offline verification](verify_native.py)

The [importance and durability study](../../../Database/Research/Rosters/Durability/README.md) extends the injury, stamina and rookie-generation paths. Quick-sim occurrence combines PINJ and PSTA with a 3:1 weight, while PTGH changes recoverable short-duration codes and injury-conditioned performance. New durability SPAI slots 45/46/47 map PINJ/PSTA/PTGH to the position-specific SPAD bands. In both 30-season historical careers, matched STA and PINJ change during the year and at age rollover, whereas matched PTGH never changes at these sampled transitions. These are distinct from the native PWRA/PYRA mechanisms below.

## Scope and confidence

All instruction addresses below are hexadecimal **VA** in a 32-bit image at 400000. Subtract 400000 for RVA. For example 769D20 is RVA 369D20. The site index includes the first 12 bytes at each site, which may include part of the next instruction. These are identification aids, not patch lengths. Routine names here describe observed behavior. SQL tags are printed in database order, reversing the executable query literals.

I used Borderless Window/Game/mainapp.exe, its on-disk .rdata, and existing Gameplay/Kickoff/Research Captures/kickoff-before.text.bin and .data.bin at 401000 and 894000. The US Patch 6 executable hash matches [the project pin](../../../Gameplay/Overtime/Research.md). The decoded capture is from a test process. This does not establish byte identity of every instruction with an unmodified running game. Source hashes are checked in [native.py](native.py). No launching, process attachment, production edits or save extraction.

The older [run manifest](../../../Franchise/Simulator/Run%20Data/Runs/Run-20261217-223302-30707/run.json) pins mainapp d8093210..., Gameplay.dll f28df023..., StreamedData 7f4d8f54... and templates 1920e0cb.... I matched those database hashes to current StreamedData and the archived Week18-AWPL-test-DB_TEMPLATES.dat respectively. All 30 selected table row sets also agree between the stock reference and current MaddenNext27, including the corresponding baseline archive tables. This comparison excludes other tables, runtime modifications and saved options. I did not locate an equivalent wide-run manifest. The previous README's blanket uncertainty on provenance and OVR is superseded here for the identified inputs. Its original estimate columns remain unchanged.

The project dictionary calls PLPL unknown. Its writer below establishes the arithmetic. The project table index and ordinary editable CSV set do not currently cover the central progression grids. Local exports here are inspection copies. Any future edit needs verified signed packing, loader coverage and archive readback through the project workflow.

## Persistent write chain

    GINF result  ->  707F80  ->  76CA40  ->  76C980  ->  76A0C0  ->  PRWE / 769D20
    MCSA dispatch  ->  749770  ->  76C6A0  ->  76C460  ->  76BFA0  ->  PRYR / 76BD80
                         both (below)
    6B7C20 register  ->  6B7CD0 query  ->  6BF600 iterate  ->  6BDE30 materialize
         ->  6BF7A3 invoke callback  ->  dirty byte?  ->  6BF7E3 call 6BDA90
         ->  6B7C80 unregister

6B5EB0 executes the SQL-like queries. PRWE and PRYR are callback keys, not tables. Registration pairs them with function pointers at E51840/44. The iterator resolves the key at 6BF640 and issues null-row lifecycle calls as well as real row calls. Each callback receives a temporary vector with 10h-byte stride. The query descriptor holds table and field tags at +4 and +8. The value is at +0. The live callbacks set the commit byte at 76A0B0 and 76BF8C. The iterator reads it at 6BF7D4 and clears it after storing. This is an in-memory franchise DB change, serialized on a subsequent save.

    76C9C2  push PRWE             76C466  push PRYR
    76C9C7  push 769D20           76C46B  push 76BD80
    76C9CC  call 6B7C20           76C470  call 6B7C20
    6BF7A3  call [esp+28h]
    6BF7D4  mov al,[esp+12h]     6BF7DA  je 6BF7F0  (after test al,al)
    6BF7E3  call 6BDA90

76A0C0 selects the two TGIDs and four PPOS ranges 0-4, 5-9, 10-18 and 19-20. The actual DB calls are 76ACB5, 76B0B7, 76B67F and 76BC3D. PGID joins PLAY to PGNG and the applicable PGOF, PGOL, PGDE, PGKI and PGKP stats. These are game stats, not PS season totals. At a due team 76BCA0 removes its old PROR entries by PLGA.PGID and copies PLAY into PROR before awards. Annual 76C430 clears PROR and copies TGID 0-1008 or 1009. The annual descriptor repeats those bounds. This includes unsigned players and excludes 1010/1011 duplicates, 1014 inactive and 1015 prospects. PROR is a before-image. The [existing rollover trace](../../../Franchise/Schedule/Research/Offseason%20Transition%20Handoff.md) confirms the INSERT and its capacity dependency.

## When awards happen

Both result paths require GINF.GQTR = 6. At 745280 the game reads game data, updates SCHD at 745381 and calls 707F80 at 745392. A second completion path 7755C0 calls it at 7755DE. 707F80 reads GHTG/GATG/GHSC/GASC and calls 76CA40 at 708006 after an optional callback. Both teams are processed. No user/CPU or sim/play branch exists in the award arithmetic. This does not prove every frontend path reaches the same result handler exactly once.

76C4C0 sets up phase and scoring data. 76C660 resets PLAY.PLPL to zero and loads scoring grids at season setup. 76C5C0 refreshes the schedule state, resetting PPSP and PPGA at week zero or when the previous flagged week equals the supplied week minus one. Calls are at 74953E and 748F01. 76CA40 requires MOPT.OPLP = 1 and a loaded period other than 7. The bare template has OPLP 0. A franchise option may override it. 7683F0 reads SEAI.SEST and SEWN, looks up SCWE.PPRD and handles missing rows with sentinel 7. 768270 and 768330 find previous and next PRAR=1 in the same SEST, using 31 as missing sentinel, including the week-zero shortcut.

| Template index 3 SCWE | Zero-based SEWN | PPRD | PRAR=1 at |
|---|---|---|---|
| SEST 9 preseason | 0-3 | 0 | 3 |
| SEST 0 | 0-4 | 1 | 4 |
| SEST 0 | 5-10 | 2 | 10 |
| SEST 0 | 11-16 | 3 | 16 |
| SEST 0 | 17-19 | 4 | 19 |
| SEST 0 | 20 | 5 | 20 |

At 76C86F-76C90A, independently for each team:

    due = next == week
    if next == week + 1 and SCHD count(team, next) == 0: due = true
    count = 0 if week == 0 else SCHD count(team, previous+1 through week)
    # use zero as lower bound if previous == 31

SQL at 863960 and 87B988 checks home or away, without a played-status predicate. The early exception covers one missing game week. There is no universal award on entering Week 1. Three preseason games at 0-2 with no game at 3 satisfy the early rule at 2. Regular checkpoints correspond to Weeks 5, 11 and 17, subject to the same exception. **On the 18-week schedule index 17 already uses period 4.** Index 19 and 20 awards require a participating team. There is no template row at 21 or 22, including the expanded Super Bowl and Pro Bowl indexes. The [schedule evidence](../../../Franchise/Schedule/Research/Integration%20Evidence.md) supports index 21 for the expanded Super Bowl. Do not assume calendar labels or SCHD contents are identical across builds. No automatic weekly reward for an idle team was found.

Annual advance is distinct. 777000 reads MOIN.MCSA on setup, 778E20 selects nine callback pointers via 778FEC, 6F1170 installs them and 6F1250 dispatches slot +1C. State 8 selects 8D9880  ->  779230 and state 9 selects 8D98A4  ->  779A60. The former skips the annual leg at SEWT 205 and otherwise can call 749770 at 77930F. The latter requires SEWT 175 and success from 703610 before 779AC9. It sets MCSA 31 before that branch and checks MOEO afterward. Thus the regular route places ageing in offseason entry before the downstream owner branch, not at each re-sign or free-agency screen. 749770 calls 772AE0 then 76C6A0 at 7497DC, followed by 6F8850 and 7141D0. 76C6A0 skips SEST 9 and requires OPLP=1. The exact ordering of every retirement decision relative to that call is unresolved. Loading constructs state and tables. No already-awarded flag is tested inside either row callback. Once-only behavior depends on upstream transition and result handling. The dirty byte is not an idempotency guard.

## Performance algorithm

71DA60(0,PPOS,1) reads 8D69B0 + 40 decimal x PPOS. Groups 0-16 are QB, HB, FB, WR, TE, tackles, guards, C, ends, DT, outside LB, MLB, CB, FS, SS, K, P. Group 17 is a return supplement. Both writers independently branch on **old stored POVR** at 769D78 and 76BDC4.

| POVR | <60 | 60-69 | 70-75 | 76-81 | 82-89 | >=90 |
|---|---|---|---|---|---|---|
| PRGR | 5 | 4 | 3 | 2 | 1 | 0 |

768500 loads PT tables, PLLO and PWRA. Row order in a CSV is not the key. PLLO at E44BE0 is indexed by (PDRP, PRGR, PLAY.PCPH) with four 16-bit values. PWRA at E44BE4 uses (PDRP, PLEV, PRGR). In 769D20 the row contains PLPL +50h, PPSP +60h, PPGA +70h, POVR +80h, PTEN +90h, PMOR +A0h, 11 writable ratings from +B0h and PGNG.ggmP +1D0h.

    t = PLLO[group, tier, phase]
    s = position_points + applicable_return_points if ggmP > 0 else t.PLSP
    percent = min(99, trunc(100 * max(0,s) / t.PL2P))
    PLPL = floor((week * PLPL + percent) / (week+1))
    PPSP += s
    PPGA += 1
    if not due: commit counters and exit
    result = trunc((PPSP + (count - PPGA) * t.PLSP) / PPGA)
    if result >= PL3P: level = 0
    else if result >= PL2P: level = 1
    else if result >= PL1P: level = 2
    else if result >= PLSP: commit counters and exit
    else: level = 4
    for each of 11 traits: trait = clamp(trait + signed_delta, 0, 99)
    refresh POVR and PTEN, handle morale and notification, commit

This divides by the player's incremented PPGA, **not the scheduled count**, and uses integer truncation toward zero. No percentile ranking or comparison to league peers. PLSP is simultaneously a no-appearance value, adjustment for count differences, and loss boundary. PLPL is an output here. The 102 level-3 rows are all zero and the normal branch skips them entirely.

    769E04  call [ebx*4+8D8F80]        769E34  movsx edi,word [eax+6]
    769EA5  sub eax,ecx               769EA7  imul eax,ebp
    769EAA  add eax,edx               769EAD  idiv ecx
    769EFA  imul eax,eax,0Bh          769F10  movsx edx,byte [eax]
    769F15  add edx,ebp               769F17  mov [ecx],edx

[PWRA](Evidence%20Data/native/PWRA.csv) has 510 rows. Signed 5-bit 30 means -2. Field order is PGAW -> PAWR, PGCT -> PCTH, PGCA -> PCAR, PGTA -> PTHA, PGKA -> PKAC, PGBT -> PBTK, PGTK -> PTAK, PGPB -> PPBK, PGRB -> PRBK, PGKR -> PKRT, PGSA -> PSTA. An individual can gain one or several traits from the same package. No random draw selects the package. For example, a tier-3 QB phase 0 has PLSP/1/2/3 of 0/3/6/10. A result of 10 adds 7 awareness, 2 accuracy and 1 stamina. A result of 6 adds 4 awareness and 2 accuracy. Below zero loses 2 accuracy. Subsequent games use the refreshed tier.

### How production becomes points

[replay.py](replay.py) implements the individual terms, caps, signed division and fall-throughs. 767C70 loads 15,174 weights from the 18 tables named at 8D8EF0. The direct addresses are E44B98 + 4xgroup for pointer slots. Look up signed six-bit PSTP by (PSIT, PPRD, PSTT). PSTT is a term index specific to the scorer. 63 means -1. 76C700 reads TEAM unit ratings and TSGA. At 76C930-48 the selector for each side receives the **other** side. 768730 chooses PSIT from opponent TRQB, TRRB, TWRR, TROL, TRDL, TRLB, TRDB. Common branches compare to 86 or 88. For example, QB gets situation 0 if opponent TRDL and TRDB both reach 86, otherwise 1 for nonzero TRQB. Zero TRQB has separate fallbacks, outside the replay. K/P normally use 0, return weights 39.

| Function | Table family | Score drivers |
|---|---|---|
| 768A60 | PTQB | Passing TD, rushing yards/TD, passing yards, completion and yards/completion, fumbles, passer rating, interceptions, team first downs |
| 768CE0 / 768E70 | PTHB / PTFB | Rushing production, carries, yards/carry bins at >=8 HB or >=4 FB attempts, fumbles, receiving TD/yardage, extra FB team rushing terms |
| 7690D0 / 769220 | PTWR / PTTE | Receiving TD, yards, catches, yards/catch at >=3 catches, fumbles, drops, rush TD, extra TE rushing terms |
| 7693B0 | PTTA / PTGA / PTCE | Own tsrt, tsPt, tsor, tsra, points, yards, first downs, individual gosa |
| 7696C0 | PTDE / PTDT / PTOB / PTMB / PTCB / PTFS / PTSS | Individual PGDE and opposing score, yards, first downs, tsrt and tsPt |
| 769A30 / 769B30 | PTKI / PTPU | XP makes/misses, four FG buckets and gktb for K. Punt average bins <=24/34/39/44/higher, gktb, yards/10, blocks and gppt for P |
| 769C50 | PTKP | Only groups 1,3,12,13,14. Kick/punt return TD, punt yards/10 and kick yards/20 capped at 24,24,20,12 weighted points |

QB terms 0-3 multiply gatd, trunc(guya/10), gutd and trunc(gaya/25), capped above at 30,12,16,20. At >=12 attempts term 4 multiplies trunc((integer completion percent-55)/5). At >=8 completions and integer yards/completion >=10 term 5 multiplies trunc((yards/completion-8)/2). Term 6 multiplies gufu. At >=12 attempts 6FD9B0 calculates passer rating using multipliers 5, .25, **19.958**, 25, four clamped components and imported floor. Terms 7/8 reward or penalize whole five-point distances above 90 or below 70 after integer conversion. Term 9 multiplies gain, the interception field. Terms 10-15 select first-down bins <=5, 6-9, 10-16, 17-24, 25-34, >=35.

Defense terms 0-9 multiply glft+gsit, gdta, gdtl, glsk, gsin, glff, glfr, gdpd, glsa, glbl with upper caps 40/25/25/25/30/none/none/10/none/10. Terms 10-15 select opposing score, 16-20 yards, 21-25 first downs and 26-27 multiply tsrt/tsPt. The 25-34 first-down branch retains the previous coefficient in defense and OL. Low WR/TE average branches can reuse the catch term. These are instruction-level findings. Intent is unknown.

**Causal boundary.** Stat values, participation, team/opponent context, tier, phase, period and raw rating clipping have explicit arithmetic paths. Starts, snaps, awards, IR status, coach IDs, contracts, depth, hidden potential, PTGH and current morale do not enter these point or package equations. They may change who plays or what stats are generated. PYRP also supplies the rookie flag for PTEN. After an OVR change 76A016 calls 762370 with 7Eh and phase/tier inputs and adjusts PMOR in 0-100. No direct draw in scoring or annual multiplication. This does not imply deterministic game simulation or morale.

## NEXT calendar control: 2026 adjacent saves

One fresh franchise, OPLP=1, CPU management, no manual player changes. Compare raw PLAY skill fields affected by PWRA and the PROR before-images for matched club players. Counts are players with at least one changed skill, not the number of awards or individual field writes. PROR rewrites can be identical; the counter reset is independent corroboration.

| Simulated interval | PWRA skill changes | Clubs with changes | PROR changes | PPGA at next hub |
|---|---:|---:|---:|---|
| Preseason through Week 1 | 198 | 32 | 1,758 | 0 for all |
| Week 1 through start Week 17 | 794 | 32 | 683 | mostly 4-5 |
| Week 17 | 457 | 32 | 549 | 0 for all |
| Week 18 | 0 | 0 | 0 | 1 for all |
| Wild Card | 137 | 7 | 121 | 1 for 1,320; 2 for 440 |

Week 18 was scored in the postseason period instead of the last regular period. Its points did not generate a regular-season award; they carried into the playoffs. Wild Card packages affected seven clubs, rather than only those who lost (the subsequent bracket was not fully resolved at award time). The original calendar is therefore demonstrably misaligned with NEXT, independently of the award thresholds/packages.

Correction: the first 26-row expanded save was rejected on load, despite valid CRC/readback. The exact reason was not isolated. The successful alternative retains the native 25 occupied/allocated 4-byte records: remove the unused preseason index 3 and flag index 2 instead. All 60 opening preseason saves from both 30-year runs have exactly 16 games in each of indices 0-2, and none at index 3. The regular calendar changes index 16 to period 3 without flag, 17 to period 3 with flag; 18-20 to period 4 with flag only at 20; 21 to period 5 with flag. Index 22 remains excluded (Pro Bowl). All other 158 native tables in the Week 17 test copy are byte-identical. The same-size copy loaded successfully and was saved at each subsequent hub.

| Corrected simulated interval | PWRA skill changes | Clubs with changes | PROR changes | PPGA at next hub |
|---|---:|---:|---:|---|
| Week 17 | 0 | 0 | 0 | mostly 5-6 |
| Week 18 | 434 | 32 | 550 | 0 for all |
| Wild Card | 0 | 0 | 0 | 1 for 440; 0 for 1,320 |
| Divisional | 189 | 8 | 107 | 0 for 1,100; 1 for 440; 2 for 220 |
| Conference | 88 | 4 | 96 | 0 for all |
| Super Bowl | 34 | 2 | 50 | 0 for all |

The native early-award exception can award both winners and losers when future bracket placeholders are unresolved; the corrected calendar preserves that native behavior rather than creating extra postseason flags. Wild Card losers may not receive a standalone playoff award. That is an independent potential progression design choice, not a calendar mismatch. The validated values are registered in Database/TEMPLATES.SCWE.csv; both the canonical expanded build and the narrow in-place candidate are byte-identical and retain the protected finance tables. Fresh-franchise validation after applying the default template: through the start of preseason Week 3 there were no skill changes or PROR rows; after Week 3, 184 players across all 32 clubs changed PWRA skills, all 1,760 PROR before-images existed, and PPGA/PPSP cleared at Regular Week 1. The native calendar correction is installed and staged; the installer itself was not rebuilt. No scoring/threshold/package/annual changes were made.

## Annual physical pass

    76C460  ->  768580 load PYRA  ->  PRYR  ->  76BD80  ->  752C20 career phase
           ->  76BE70 scale nine values  ->  70A750 OVR  ->  705C90 tendency  ->  store

768580 allocates 408Ch bytes, exactly 17 x 6 x 18 x 9. Query strings 87B814 and 87B730 load [PYRA](Evidence%20Data/native/PYRA.csv). Its percentage vector pointer is E44BE8. The callback reads group and tier first, using pre-pass POVR. Then:

    PAGE += 1
    PYRP += 1
    x = max(PYRP, PAGE - 24)                # normal career ages and years
    PCPH = 0 if x < PCIY else 1 if x < PCIY + PCPY else 2
    index = ((group * 6 + oldTier) * 18 + min(x,17)) * 9
    for j in 0..8:
        rating[j] = clamp(trunc(rating[j] * unsignedByte[index+j] / 100),0,99)

The exact branch uses unsigned PAGE-PYRP > 24 to substitute PAGE-24. The phase helper at 752C20 calls 70B550. DB_TEMPLATES.dat member 9 PRCP feeds E43898 through 752AE0. Most groups use 3 and 5, FB 3 and 6, WR 4 and 5, K/P 3 and 8. Phase changes later performance thresholds. It does not index PYRA directly. Even with the same age a player entering younger can reach a later decline row. There is no birthday-only probability test.

    76BE17  inc eax                 76BE18  inc ebp
    76BE39  cmp edx,18h             76BE3E  lea ecx,[eax-18h]
    76BE41  cmp ecx,12h             76BE46  mov ecx,11h
    76BE70  movzx ecx,byte [ebx]    76BE73  imul ecx,[edi]
    76BE76  mov eax,51EB851Fh       76BE7D  sar edx,5
    76BE87  mov [edi],eax           76BEA2  add edi,10h

The multiply-high sequence with sign correction is integer division by 100. Fields map PGST -> PSTR, PGAG -> PAGI, PGSP -> PSPD, PGAC -> PACC, PGTP -> PTHP, PGKP -> PKPR, PGJU -> PJMP, PGSM -> PSTA, PGIN -> PINJ. A factor of 99 removes one from any 1-99 rating. A factor of 101 gives **no gain** anywhere in 0-99. There is no fractional carry. PSTA participates in both writers. None of PAWR, PTHA, PKAC, PTGH or the other technical ratings is scaled here. No performance, rank, award, coaching or random input enters this loop. Changing the percentages separately is much safer than disabling the entire pass that also increments age and experience.

## OVR, editor and draft entry

    DB_TEMPLATES.dat[9].PORC  ->  70A400  ->  E42300 + 50h x PPOS
    PRWE 769FEC / PRYR 76BF5F / draft 760F67 / editor 64B157  ->  70A750
    position branch 70ACAC  ->  normalize 70AC25  ->  truncate 7FE0F0

The loader fetches floats at 859480, including PRDH, PRDL and 17 weights. It accumulates their sum at row+4Ch. The runtime capture matches the template for all 21 positions. Weight order and field pairing are explicit in replay. The game uses x87 arithmetic and a hard-coded term subset for each position. Under stock coefficients the corresponding equation is

    W = sum(17 weights)
    v = (sum(weight * raw rating) - PRDL * W) / ((PRDH-PRDL)*W*float32(1/99)) + 0.5
    POVR = truncate(clamp(v,12,99))        # third argument 1

At 70AC59 there is a zero floor even without the optional display clamp. 70AC6E tests the third argument. Both progression writers pass 1, storing at +80h and +50h respectively. This explains rounding without a visible overall change. A stored-only movement can also arise from refreshing an inconsistent input. PTEN uses a separate call at 76A065 or 76BF7B. The native OVR model excludes PSTA, PINJ, PTGH and morale as direct terms. PORC.PINW exists but is absent from the fetch. Setting unused weights is hazardous because the sum can change without adding a numerator term. The older general roster estimator is not used in this reconstruction.

    70AC2B fld [eax+E42304]     70AC31 fmul [eax+E4234C]
    70AC4B fmul [80E998]        70AC51 fdivp st(1)
    70AC53 fadd [80A560]        70AC6E cmp byte [esp+0Ch],1

Ordinary editing follows 64C5D0, including dynamic field updates via 704C50  ->  6B5EB0. See [editor evidence](../../../Franchise/Edit%20Player/Technical%20Guide.md). This route is distinct from PRWE/PRYR.

    760070 loader  ->  SPAI  ->  SPAD ordered by SAOR or SPAS ordered by skin
    7301A2  ->  7609E0  ->  75FEF0 / 75FFB0  ->  705C90 and 70A750  ->  7301C8 / 761020

The generator uses 8D8D8C table tags, 7602B5's position-range fetch and 76046E's skin-range fetch. 760E92 iterates masked descriptors. SPAY 0 selects position-specific SPAD and 1 selects SPAS. 75FE70 retrieves a cached grouped draw where enabled or requests [1,10001) at 75FECD. 75FF43 accumulates SPAP until cumulative weight reaches the draw. 75FF6D samples [SPAM,SPAA+1), with a last-row fallback. 6F1130 scales the current RNG via 698620 using a truncated product and a wrap-to-zero edge. The underlying generator implementation and seed are not established. Do not assume independent draws for fields sharing a nonnegative SPAG. The main 17 rating slots have signed SPAG -1. The mapping through 8D8D48 and 760F00 places PAWR/PTHP/PTHA at SPAI 34/37/38. All three group-0 weight sums are 10,000. For instance accuracy 70-79 has weight 4,534. These are entry draws, before any other acceptance or roster selection. [Prior generator evidence](../../../Database/Research/Draft%20Class/Stock.md) remains relevant.

There is a second 7609E0 caller at 71A7D7. The neighboring 71A876 field list at 8D68E0 includes PTGH and PINJ, with a draw at 71A8BC and dynamic PLAY update at 71A901. Its exact feature eligibility needs confirmation. Do not attribute every generated row to the draft. Common services include position mapping, OVR and tendency. Neither progression callback reads SPAD and the core generator does not call the performance/age package loops.

## Training Camp and other modifiers

    drill result  ->  550540/550580  ->  6F0B80  ->  TCPA and TCIN.PPAW
    54FC00  ->  54FE10 allocation  ->  64CB10  ->  64C1A0  ->  64B0A0  ->  70A750
    5500C0 commit dispatch  ->  550000  ->  6B5EB0  ->  PLAY field and POVR by PGID

6F0FB0 inserts a TCPA row with zero points. With E41DA1 clear, 6F0B80 reads TCIN and for nonzero result uses the byte at 8D51A0 + 4 x second argument + third argument. The four rows are [0,1,2,3], [0,2,3,4], [0,3,4,5], [0,4,5,7]. A zero result subtracts two from the existing budget, floored at zero. 6F0BF4 and 6F0C10 update TCPA and TCIN. Argument labels for the UI medals and difficulty remain provisional. 54FC00 reads TGID, PGID, DRTY and PPAW. 54FE10 accounts for points spent and reversals. At 64CDAD, a changed preview can call 64C1A0, which requests the clamped overall at 64C1D4. 6F08E0 searches eight slots per drill at 8D5060. [Selectable fields](native_drills.csv) follow the arrays at 8ADFA8 and 8AE3F8. The commit loops through up to three selections with positive counts at 911EF8 and writes edited values at 55007E. If any changed it writes the staged OVR at 5500AD. No PTEN update was identified here. A skipped drill supplies no such selection. This does not prove the absence of every CPU training path.

**Injury is a third mechanism.** At 6F7DC0 the injury handler reads PLGA.PCPH/PINJ and derives a duration. If OPLP=1 it compares two signed PIRA values via 6F5D10 and 752AA0 (6F7FB4, 6F7FCB). For ordinary duration codes <=23 the index is 0, otherwise floor(code/20)+1, with 254/255 special. Lookup zero returns 0 and positive values cap at 17. A negative new-minus-prior difference lowers PINJ above 30 with a floor of 30, writing **PLGA** at 6F7FFD. DB_TEMPLATES[9].PIRA uses PCPH and SEWN as a duration index. Phase 2 index 17 stores 27 as signed -5. Separately 778360  ->  6F7160 reads MOPT.OGIO/MOEN. With OGIO zero it scans IGAM.INJL >=24 and copies changed PLGA.PINJ into PLAY at 6F7297. Exact calling coverage of this transfer is less certain than the two writes. This branch alone does not establish any injury effect on PWRA. 6F6CC0 also recomputes OVR at 6F6F39 for an injury-adjusted vector via 6F6F60 and a caller-supplied destination. Do not count every adjusted vector as permanent.

**Morale and forward estimates.** 70A6E0 checks MOPT.OMRM before loading PMRA. 70B2A0 and 70B350 use group and morale bins <25, 25-49, 50-69, 70-84, >=85 mapped to PMRG 4 through 0. They scale a single value or 17 working values by integer percentages. 453361 passes a stack vector. This is evidence of a working modifier, not a persistent award. 752C60 loads PFOA for 752DB0, a forward rating calculation using PGOP and (value x percent + 50)/100. Callers include 7034EB, 7035B2, 7091A5 and 72DE85. Neither award loop reads PFOA or PMRA. No direct fatigue, potential, team ownership, starts, depth-chart, contract or individual award reader was identified in the two formulas. A separate draw, injury response, generated player path, stat opportunity or display path must not be conflated with an award.

## Offline validation

Run from this directory using Python with Capstone and Unicorn 2.1.4 (installed locally under Evidence Data/emulator). No saves are used. The scripts expect the existing project capture, baseline archive, stock reference and installed comparison files.

    python -B evidence_native.py
    python -B verify_native.py
    python -B -c "from native import d; d(0x769e99,156)"

The stock data hashes are d6eecc2db3f63626d51679e0e91d4df9c9bccbb159932262e9a964222b3f02ae (StreamedData.db) and 14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae (DB_TEMPLATES.dat). The first script decodes rows, verifies inputs and regenerates the evidence indexes. The second emulates isolated captured x86 in a private virtual address space with synthetic row and team buffers. It supplies table caches, substitutes only the imported CRT floor operation, stops before calling game services outside the tested boundaries, and compares outputs to Python. It does not run the game, the Windows loader or live instrumentation. **Zero mismatches** in 5,040 cases each for OVR, annual results, opponent selection, game scores and counters. Of 5,040 controlled award cases, 4,155 entered the package path and 885 were neutral. Another 7,560 tests cover no appearance, missing-game adjustment, cutoff neighborhoods and tier endpoints. All five query descriptor layouts matched expected field tags. This validates the tested arithmetic, not a full database transaction, historical options, all rare branches or a 30-year forecast. Some synthetic stats intentionally stress impossible combinations. Zero-TRQB fallback, unusual ages, floating-point ties outside the sample and simulation side effects require care.

### Existing examples

* **Tory Taylor**, punter 75, group 16, tier 3. PWRA level 0 is exactly +3 PAWR and +2 PKAC. Phase 0 requires 30 points, phase 1 requires 31 and phase 2 requires 32. For the observed 59 -> 62 and 77 -> 79, PKPR 95 is the unique unchanged integer power giving native 75 -> 79. This power is inferred, not independently observed. The actual punt rows and cutoff inputs are absent from the aggregate delta.
* **T.J. Edwards**, MLB 86, group 11, tier 1. Level 2 gives +2 PAWR/+1 PTAK and level 1 gives +0/+2. With phase 1, illustrative scores 12 then 13 yield the observed combined 86 -> 88 PAWR and 89 -> 92 PTAK. The native MLB weights are 3 each with sum 10.5 and range 35-90. Five combined points add about 2.57 before rounding, compatible with stored 86 -> 89. The sequence, opposing units, game rows, precise phase at award and untouched ratings cannot be recovered from the endpoint delta alone.
* **Cairo Santos**, K 82, age 34, 12 years pro  ->  age 35, 13 pro. Effective index 13, group 15, tier 1. PYRA has PGKP 98, PGSM 99 and PGIN 99, others 100. Thus 94 -> 92, 84 -> 83 and 45 -> 44 exactly. With unchanged awareness 65 and accuracy 85 the native K formula gives **82 -> 80**. Only power enters that OVR change. This example is determined by the observed pre-pass inputs.

## Remaining gaps and minimum follow-up, ranked

1. **Calendar and award frequency in NEXT.** Only with Jacob's coordination, observe 76C86F, 76C90E and 769E99 on one cloned career at preseason index 2 and regular indexes 16-17, then 19-21 if participating. Record SEST/SEWN, SCWE rows, previous/next, team ID, matching SCHD rows, due byte +74h and count +75h. A mismatched flag or a scored period at missing index 21 falsifies the unmodified schedule interpretation. This is the first check before altering any calendar row.
2. **Actual award attribution and duplicate prevention.** On a single game capture paired user/CPU rows at 707F80, 769E04, 769EAD, 769F10 and 6BF7E3. Log PGID, PGNG.ggmP, game stats, opponent ratings, period, PCPH, tier, counters, level and before/after bytes. Reload a clone at the same hub without advancing. A second commit on reload falsifies the upstream once-only assumption. Compare the same entry points on sim and played completion, without requiring identical scores.
3. **Retirement and ancillary effects.** On a clone at the Pro Bowl exit log MCSA/SEWT, 779AC9, 76C454, 76BE70 and 6BF7E3 against the retirement list and TGID changes. A missing pre-retirement row or repeated age increment distinguishes ordering and duplicate paths. For a long injury compare 6F7FFD and 6F7297 by PGID. For a drill compare 6F0BCA operands, PPAW and 55007E/5500AD with the results screen. A different field write or persistent gain on a skipped control would require tracing another path. No trace was performed.

**Tuning priority.** Preserve the approved opening reference. Evaluate position-specific SPAD entry distributions separately from PLLO award frequency, PWRA gain/loss size and PYRA physical retention. Start with the QB scoring and entry grids, then check phase-specific opportunities, survivor selection and retirement. Keep OVR weights, calendar, position mapping, PRCP and global OPLP fixed while separating those effects. A change to the 70-75 cohort can move players across the 76 boundary and affect their next award without changing the formula. No hook is needed for those primary data levers. A new snap requirement, different trigger logic, independent phase-specific packages or alternate clipping would require logic beyond the existing grids.
