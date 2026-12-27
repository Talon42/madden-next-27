# Draft name generation — research only

## Recommendation

Import the NCAA frequency-weighted name rows to the existing StreamedData.db tables, with a **data-only** capacity increase if the native tests accept it. Keep the first and last draws independent. Do not patch the RNG or alter the player identity system. Keep college names/table untouched. No installation, native execution, source DB edit, or binary asset was performed during this investigation.

| Table | Field | Current rows / unique | NCAA rows / unique after trim | Current slot width | Full import |
|---|---|---:|---:|---:|---:|
| SPNM | PFNA | 1,024 / 524 | 41,537 / 4,428 | 11 bits | 16 bits |
| DRYR | PLNA | 1,169 / 854 | 40,156 / 7,031 | 11 bits | 16 bits |
| SPCO | PCOL | 1,024 / 209 | Unchanged | 11 bits | Unchanged |

NCAA rows are weighted occurrences, not identities: Chris occurs 434/41,537 and Johnson 729/40,156. Keep repeated names so the distribution remains plausible. Deduplicating uniformly would make uncommon names artificially as likely as common names. Normalize surrounding whitespace only; every supplied name is nonempty ASCII and fits native storage. The first name accepts 11 bytes and surname 13 bytes in both source tables and PLAY. Native generator copies 11/13 bytes and appends NUL separately; existing stock surname already occupies the full 13. Confirm exact-width rendering on a native test.

Source frequency concentration remains natural: top ten first names 9.18% stock vs 9.05% NCAA; surnames 9.84% vs 10.90%. Effective unique names (inverse sum of squared probabilities) increase 317.37→399.76 first, 438.14→480.97 surname; effective combinations ~139k→192k. Under independent uniform slot draws, expected identical full-name pairs in 257 prospects fall about 0.237→0.171. Actual duplicate names are still legal; PGID/POID remain identity, not text.

## Native mechanism and layout

Evidence: installed data0/StreamedData.db (DB v8, 2,490,196 bytes, SHA256 c50077a833eaea9e4b67e0fdcbc2c27003c3235939481facbfbe03726d87f59a); unpacked prior native .text capture Gameplay/Kickoff/Research Captures/kickoff-before.text.bin, base VA 0x401000, SHA256 71629155da1f3f07d1f9d0698216883abcb178c61fa063d21dc652f4e7d8e208. Addresses are static capture evidence, not a claim that a changed DB was exercised in-game.

- 0x5B0464–0x5B0474 registers SPCO/SPNM/DRYR as native streamed DB tables. SPNM starts 0x11D758, DRYR 0x1217A0, SPCO 0x11C710. Both name tables have 16-byte packed rows, cap=used, no free entries, contiguous unique SPSL indices 0..N−1 even if physical row order differs. PFNA is bits0–87; PLNA bits0–103; SPSL is unsigned kind 3 at bit88 or104, 11 bits. The only fields are text and key: no ethnicity, position, weight or race fields. Duplicate text in multiple slots provides weighting.
- Generator initializer 0x760070 calls SQL count(*) of SPNM, DRYR and SPCO at 0x7600E0, 0x7600FD and 0x76011A (native globals 0xE44AAC, 0xE44AB0, 0xE44AB4 respectively). Counts are words; generator loads with MOVZX. No 1024/1169 capacity literal applies to this observed path.
- Generic prospect routine 0x7609E0 honors replacement-mask bits 3 first, 4 last, 7 college. First draw 0x760B36 and surname draw 0x760B72 are separate calls to RNG 0x6F1130(0,actual count). SQL at 0x760B4E / 0x760B8A retrieves native PFNA/PLNA for exact SPSL. SQL literals use reversed native FourCC ('ANFP' from 'MNPS', 'ANLP' from 'RYRD', 'LSPS' key). RNG 0x6F1130 maps random fraction to half-open integer range; no observed position/ethnicity/college condition or first/surname correlation on this path. College draw 0x760C07 is independent even though SPCO also calls its key SPSL.
- Draft generation 0x730024 constructs native generation mask through 0x760940; flags 3/4 remain enabled. 0x730048 initializes counts; 0x7301A2 calls generation; 0x7301B4 validates native overall and 0x7301C8 calls 0x761020 for accepted prospects. 0x76127B/0x761282 SQL inserts PGID, POID, TGID, PFNA, PLNA etc in player table. Names become literal PLAY strings, not references to SPSL. Existing saved roster/player names will not be renamed by changing the lists. Shared generator or placeholder name repair (0x70EB00) may also consume these pools; therefore test other created-player/coaching paths before claiming draft-only scope.
- No code patch required by the observed name-generation path. But schema compatibility is not yet established in native runtime: generic SQL count/lookup must handle new table descriptor and keys above 32767. That is a targeted confirmation step.

## Capacity proof and alternatives

Native SPSL at 11 bits admits only 2,048 keys. Widening to 16 bits does not expand either fixed row: SPNM key ends at bit104, DRYR ends at bit120, below deletion flag bit127. Native cap/used counts, free list and initializer count are uint16; both supplied list lengths fit <65,535. This is structurally feasible without modifying the executable. The maintained ordinary CSV importer cannot add rows/field widths, so use a narrowly scoped installer-side structural builder based on Database/Tools/template_capacity.py, with input pins and automatic tests.

The read-only audit script (audit_name_sources.py) performs an in-memory structural proof: expand names, rewrite the two descriptors, caps, CRCs, table/directory offsets and DB length; decode every row and key, verify free chain, and confirm byte-exact data of all unrelated 114 tables. It passed all 81,693 source occurrences (including 41,536 and 40,155 high keys). Result length 3,762,196 bytes, +1,272,000; SHA256 f0c9a1b79882a10848a803b7f9f357bc229287153a6b35b482f68fd04af8f299. This digest describes in-memory proof bytes, not an installer, game file or supported candidate. Original source remained byte-identical.

Native gate sequence after separate authorization:
1. Clone current streamed DB with 2,048 rows per table, retain original 11-bit descriptor, verify load/repeated native draft generation and boundary key2047. Observe exact draw/lookups, log failures and fields, test existing saves and newly generated prospects. 
2. Full 16-bit candidate: check exact boundary keys 2048,32767,32768 and final keys without editing a shipped runtime; prove high-key names actually assigned by deterministic/narrow native test or trace. Verify name lengths, save/load, class generation across consecutive years, all 257 prospects written, no blank or corrupt names, identity/attribute/college/position distributions unchanged within expected randomness. Same seed exact ratings are not promised because RNG state/discretization can differ. Verify other name consumers and stock/generated player displays.
3. Keep canonical source edits and installed DB untouched until those gates pass and user approves. Rebuild via installer and derive new table CSV tokens/metadata from expanded DB; the existing occupied-row importer rejects arbitrary row additions by design. Study only those two tables, not unrelated data. If native schema/load fails, use 2,048 slots each with original width: fixed-seed proportional systematic selection across ordered cumulative counts, deterministic tie/residual handling and report frequency/unique coverage. No uniform dedupe; at 2,048 cannot preserve all 4,428 /7,031 unique names. If preserving the original table counts is necessary, same weighted sampling to 1,024 and 1,169 respectively is the lowest-risk fallback.

## Reproduce

From this folder: python -B audit_name_sources.py

Read-only NCAA input files:
- RCFN.csv (SPFN): SHA256 46a6f939a918302c21cc4f180ee18f1d7028580b8a5e3755c12e501c5f1cb72a
- RCLN.csv (SPLN): SHA256 51e8170b3108a7c75647e2f9e984929a325b7d78977a8ec44bfe0d6307130f20

The source paths are the user-specified F:/Mod Tools/NCAA-DB-Editor_PROD/Resources/players. They are never written. Report tracks the canonical Franchise Audit Checklist draft generation and identity requirements; name-only work does not justify progression, ratings, salary or roster changes.

## Isolated candidate and suffix weighting

The approved first-step candidate uses the original full weighted lists, plus fictional suffix variants with modern roster rates. Source modern default roster comprises 2,381 players from 32 TEAM PLAY exports and FA; no historical players.

| Suffix | Modern count / rate | Candidate slots / rate |
|---|---:|---:|
| Jr or Jr. (generated format Jr) | 95 / 3.99% | 1,602 / 3.99% |
| II | 25 / 1.05% | 422 / 1.05% |
| III | 29 / 1.22% | 489 / 1.22% |
| Combined requested | 149 / 6.26% | 2,513 / 6.26% |

Existing NCAA RCLN has 14 already-suffixed occurrences: 9 Jr, 3 V, 2 IV. Preserve them all. Convert 2,504 weighted unsuffixed slots (1,593 Jr, 422 II, 489 III) by stable SHA256 rank of eligible input occurrence; do not add new instances of a suffix variant already present in the original input, and never truncate or double-suffix. Jr/II allowed only for base <=10 ASCII bytes; III <=9. The 40,156 underlying surname-family weights remain EXACT. Repeated textual slot values are intentional original probability weighting rather than duplicated records. Result 8,630 distinct full surnames and max13 bytes. First-name distribution unchanged.

This is probability, not a per-class quota. For a typical 257-prospect class, expected 16.1 requested suffixes, SD3.9, approximately 8.5-23.7 (3.3-9.2%) in a 95% normal interval. A 200-player class would average 12.5, SD3.4, roughly 5.8-19.2 (2.9-9.6%). Random years outside these ranges can occur. No new runtime selection logic or appearance correlation.

Run: python -B build_name_candidates.py --write-isolated

The builder pins original StreamedData and both source CSVs, validates every row and all 114 unrelated tables, and writes only under ignored Build Output. Candidate Receipt.json records source roster hashes, counts, boundary/key witnesses and test scope.

| Isolated candidate | SHA256 |
|---|---|
| Boundary 2048, unchanged 11-bit, 2,520,644 bytes | 184c73812d7a6aaf1ff5707392740828dca206a3988302ba4d7742d3ad624c8c |
| Full Weighted, original no-suffix, 3,762,196 bytes | f0c9a1b79882a10848a803b7f9f357bc229287153a6b35b482f68fd04af8f299 |
| Full Weighted Suffix, 3,762,196 bytes | 6aaebff530c585bde46a5294be3238e231c9eea31126e09e11ee7161f8f7144a |

All three passed offline parse, exact count, bounds, CRC and unrelated table validation. Game DB untouched; no game launch. Native >11-bit validation pending. A verified generated prospect named one of 295 surname strings exclusive to keys >=32768 in the full suffix candidate gives direct evidence of high index lookup. Native trace or identical-histogram ordered diagnostic fixture can verify >32767 in both pools (original first-name source repeats all high names at lower indices). Do not infer success merely from loading the game. Save and verify actual generated 257-prospect PLAY/DRPL identity and name data.

Native name selection remains independent of PSKI (skin tone). The generator draws names at 760B36/760B72 before skin-tone draw 760BAC-760BB8. Native PSKI is struct +0x44 in INSERT at 761282; the draft-only insertion caller 7301C8 could technically observe generated appearance, but no NCAA source contains name group metadata or skin/name mapping. Do not infer real-person ancestry from complexion. No phenotype-dependent changes are part of this candidate.

The selected final candidate is Ordered Final/StreamedData.db: SHA256 930bf3a18608403e62a5d208b9d067da54a1440d961efe5c167b0ace4361f08f. Only slot order changed from Full Weighted Suffix; exact frequency Counter comparison for every first and surname passes, and all underlying surname families are unchanged. 8,757 first slots (21.08%) and 7,067 surname slots (17.60%) have values found exclusively at indices >=32768. This makes high unsigned key behavior testable from an actual draft checkpoint without debugger or code injection. Expected ~54 first and45 surname high witnesses in 257 native draws. Receipt SHA256 1f5d75d6c48f6f82502aaf7d5de56922cefdfc4899811bfe686586dca18c7b19. No game deployment yet.

Native validator (after operator archives the newly generated pre-draft class): python -B verify_native_draft.py "F:/Madden 05/.../DraftGenerated.fra". It checks 257 prospects, unique PGIDs, DRPL one-to-one, all names from candidate, and direct high-key witnesses for both tables. It reports the observed suffix counts, not a forced quota. Native proof pending.

## Native result: exact ordered candidate

PASS on approved disposable native test. The original Post2026 archive was cloned to NameBankTest and advanced through the owner/CPU tasks into Rookie Scouting. The current runtime requires companion filename NameBankTest.progression (older archive convention had .fra.progression); correcting only the disposable clone's companion allowed load. No user franchise was loaded or edited. Native Rookie Preview and generated save were archived under Build Output/Native Ordered Final Test.

- Exact installed DB 930bf3a18608403e62a5d208b9d067da54a1440d961efe5c167b0ace4361f08f; runtime d90b334085a8ff2d4d830021ae6d4d10f753741dff26e87da109a58ce445df29 unchanged.
- 257/257 prospects, unique PGIDs, one-to-one DRPL, zero blank or out-of-pool names. 51 first-name and 44 surname draws provably require keys at or above 32768; expected 54 and 45. This directly verifies native unsigned 16-bit lookup of both tables. One full-width 13-byte surname saved successfully. No full-width 11-byte first name happened to be drawn, and no claim of that UI edge-case rendering.
- Suffixes 16/257 (6.23%); Jr 10, II 4, III 2. Draft bank generated and saved without a crash. One class confirms compatibility and plausibility, not long-run statistical equivalence or every shared generation route.
- Native archive DraftGenerated.fra SHA256 673b0b2fd9d48e7610057ff98f7d7243c326f7cdd3293315dc66c5d15aa847dc; companion b650b65b39626f141318f02d75bba8d794228ba7db7d94eaa4d41db7d2bf0131. Verification JSON dcfc8ab7315968fc437500b13e035befa0beb0622b1baff804a4d7f2e9d101eb.
- Native test closed normally. All three preexisting franchise saves and all three companion files retained exact starting hashes, verified Original Save Verification.json SHA256 c067384510aff69613d7eb4b9f7fa3220f01eff7739abf3e1c9b8842edc616ab. Disposable test artifacts moved to evidence; test DB remains installed with user's authorization. Original backed-up StreamedData.db retained. No canonical database or official installer promotion was performed.

Status: the previously pending native compatibility gate has passed for the exact ordered full weighted suffix candidate. Remaining native edge cases (explicit 11-byte first name, other shared consumers, rollover) and canonical database/installer adoption remain separate from this test.
