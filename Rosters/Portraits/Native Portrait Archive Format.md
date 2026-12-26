# Native portrait archive format and high-resolution feasibility

Read-only game inspection and isolated synthetic archive tests; no game launch, asset replacement, or staging.

## Source and identity
Installed stock archive data0/UIS_LIB_PLAYER_PORT.dat SHA256 ae77063616a92c9020e8314e86a1d98f388197609fe26cee12a0a218e2e7bd41, 19,842,136 bytes. Native asset registration uses library ID3 (VA601B16,601BCB,601D77). Actual database field PLAY.PSXP is 13-bit portrait ID (0..8191), not PGID, POID, PFEx, or player face geometry. Current editable roster tables contain 2,381 total records, 1,662 nonzero unique IDs from1..1909, 719 zeros. IDs of current real players may collide with historic/fictional player data: preserve original slots on any conflict. Independent mapping research found 12 such collisions, leaving 1,650 safe existing placements and up to731 new sequential slots1916..2646. Never use merely "unused in current NFL" as evidence that a stock portrait slot is unreferenced. Preserve all originally numbered unrelated assets. Slot0 is sentinel/no portrait and immutable.

Native archive open 6D9360 calls 6AABA0, which reads actual unsigned16 count from archive-object offset+14; caller stores signed16 count at library descriptor+1E and allocates count*8 bytes. 6D9800 dynamically compares requested ID against this actual count (6D9857–6D985D), not original1916. Thus appending up through the required ID2646 fits the generic native count and PSXP field. No hard-coded 1916 lookup restriction found; exact player-specific render/native visibility still pending. Avoid changing PGID/POID or face geometry. Database assignment must be separately staged and validated against all referenced rows.

## TERF container
Header tag TERF, size16, member count uint16 at14. Sequential DIR1 and COMP chunks of size8+8*count, then DATA chunk. DIR1 entries little-endian uint32 relative DATA offset and stored length; COMP little-endian uint32 codec and decoded length. First member starts DATA+8, member starts 4-byte aligned. Original1916 entries: 1910 codec0 raw and6 codec5 RefPack compressed (slot0 plus five regular slots). Untouched payload/pad/codec/decoded size retained exactly. Builder rewrites only directories, DATA span and count plus explicitly changed/appended entries. New members codec0, allowed by native archive. Append IDs sequential beginning1916. No stock ID reclamation.

## Indexed MMAP payload
Slot0: 8x8 sentinel, untouched. Slots1..1915: all96x96 indexed MMAP, length10,364, pixel kind9, pixels 9,216 bytes at64, palette descriptor at0x2440, 256x4 RGBA palette at0x2460, final 28-byte trailer at0x2860. 1,913 portrait palettes depth34, two depth33; preserve original member's type when replacing. Header offset20 = trailer offset+16, next offsets 40, palette descriptor, trailer. Image descriptor at40 holds width, height, kind9, pixel count, pixel offset64. Palette descriptor retains type/format, length1,024 and updated palette byte offset. Preserve all other bytes and final trailer. Stock portraits use alpha0 transparent pixels, alpha255 body pixels, intermediate antialiased edges.

Higher-res 192x192 is exact2x native; 256x256 is recommended as user minimum exceeded and modern square power-of-two. Both layouts parse/reconstruct deterministically; actual native drawing scale, crop, and memory use must be tested in game. PNG master remains full RGBA; native archive reduces to 256 colors. Encoder reserves index0 transparent; opaque and antialiased pixels quantize separately to preserve transparent/fully opaque/partial alpha classes exactly. RGBA palette roundtrip checked pixel-for-pixel against quantized result. No forced single-bit alpha.

## Reproduce
From project root, run:
python -B "Rosters/Portraits/test_portrait_archive.py" --stock "F:/Madden 05/MaddenNext27/data0/UIS_LIB_PLAYER_PORT.dat"

Test verifies byte-exact stock parse/rebuild, one 192x192 replace and one 256x256 append1916, all1915 untouched original members exact including compressed slot0; new count1917, both high-res dimensions and alpha, deterministic synthetic archive SHA35aa9e30a33b4104a4fb95c706f6ded43fc11f44c76f9b044fb81351b9663643; rejects sentinel overwrite, nonsequential append, incorrectly sized and transparent-only art. No test files written.

Use portrait_archive.py --stock PATH --plan JSON --output PATH --report JSON only for a disposable approved candidate. Plan JSON has replace and append dictionaries mapping decimal portrait ID strings to absolute source PNG paths inside Artwork/Roster/Portraits. Plan/report confined Rosters/Portraits; output archive confined Artwork/Roster/Portraits; no overwrite of existing files. Source stock SHA required. No installer or live game applied by this command.

Native validation before promotion: closed game, rollback exact archive+data; temporary candidate with one existing safe PSXP and one append1916, compare 192 and256 art in actual player card, roster, depth chart/negotiation, in-game overlays/news, no excessive scaling, alpha, missing slot fallback or crash, reload/save. Verify PGID/POID unchanged, generated generic players remain PSXP0, and restore exact parent afterward. No claim of native compatibility based on offline parser alone.

## Corrected logical-to-physical mapping (manual in-game evidence)

The first full 256-pixel test showed mismatched players. Native PSXP is a
logical portrait ID; the raw TERF member ordinal is PSXP + 1. Stock member
0 is the special nonstandard sentinel and raw member 1 is a fully
transparent 96x96 image for logical zero. Compare recognized stock players:
Manning PSXP476 -> raw477, Brady1043 -> raw1044, Moss1504 -> raw1505.
Favre949 -> raw950, Vick692 -> raw693, Owens629 -> raw630, Rice1119 ->
raw1120, Brees356 -> raw357, Reed1217 -> raw1218 also confirm this offset.
User's installed first-pack results matched the same wrong raw successor:
Williams935 showed St. Brown936, Sewell887 showed Rodriguez888, Hutchinson926
showed Jameson Williams927, Gibbs911 showed K.J. Britt912.

Keep the logical database registry unchanged. The corrected isolated pack
writes validated image P into physical member P+1; raw0 and raw1 preserved.
Physical raw1916 (logical1915, unreferenced by source DB) is copied exactly
from stock raw1. New logical IDs1916..2646 occupy physical raw1917..2647.
Result has 2648 raw members. The retired one-time correct_first_portrait_pack.py (see Build Output/Retired Artwork/Development Scripts; not a supported workflow)
reuses all 2381 previously verified MMAP payloads rather than requantizing,
and compares every assigned payload and every untouched original member
byte-for-byte. Native corrected in-game rendering still requires manual QA.
