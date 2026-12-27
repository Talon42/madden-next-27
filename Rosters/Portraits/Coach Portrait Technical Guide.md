# Coach portrait technical guide

## Native identity and archive format

Patch 6 reads COCH.CSXP (13-bit unsigned field, bit 414) using native CCID.
TEMPLATES member 5, each club member 0-31 of DB_TEAMS, and StreamedData
contain the same 128 modern active staff rows. COPS 0/1/2/3 denotes
HC/OC/DC/ST. 127 named identities are verified against the opening-week
staff source; Tampa Bay DC CCID70, M.Kiffin, lacks a named modern source and
is preserved. No new coach identities or CCIDs are invented.

Read-only native code capture from the running Patch 6 engine, without
input or modifications, established the lookup:

- 0x56fd81 / 0x56fe1b / 0x56fe99: COCH SQL reads CSXP, TGID, CLNA.
  CSXP is cached at 0x8AFDB0.
- 0x56FDDC / 0x56FE55 / 0x56FECD: increment logical CSXP by one, OR
  0x50000 (coach resource group). No clamp like the separate player getter
  is present in these routes.
- 0x56FDCA: CWPL nonzero (former-player coach) instead increments CSXP
  and ORs 0x30000 (player portrait group). All 128 current active coaches
  have CWPL=0; the original former-player route is not changed.
- 0x56FF80: common native coach portrait resource getter. Sentinel CCID
  511 returns 0x50001 (generic raw member 1). The UI command dispatcher
  at 0x68054E calls the getter. Coach screens using that dispatcher
  receive the same native resource ID; individual screens are untested.

The stock data1/UIS_LIB_COACH_PORT.dat is 697,324 bytes and has 177 TERF raw
members (0..176); all use codec 5. Raw 0 is a special tiny resource, raw 1
the generic face. Most real textures are 96 x 96 indexed RGBA MMAP; six
are 96 x 97/98. The archive round-trips byte-for-byte. Preserve every raw
stock member; append 127 deterministic IDs (logical 176..302, raw177..303)
sorted by CCID. Native CSXP therefore never overrides an existing portrait
or falls into the player namespace. No native clamp or runtime patch is
currently justified. The old random/generic or player-to-coach behavior is
preserved, rather than forcing a real portrait for generated coaches.

The same MMAP indexed RGBA encoder used for players can encode 256 x 256
coach textures from the stock coach template. It preserves transparency
classes, palette readback and TERF alignment. A historical Madden 08
community guide reports blank coach portraits over 96 pixels:
https://footballidiot.com/forum/viewtopic.php?t=18473
That is a warning, not a verified Madden 05 limitation. A separate 96px
fallback can be built from the same 256px source without modifying the
source artwork; do not claim HD compatibility until a native visual test.
Earlier Madden 08 coach portrait updates also document the exact archive:
https://footballidiot.com/forum/viewtopic.php?t=21828

## Reproducible isolated candidate

Requires Python/Pillow, local ignored stock coach archive pinned to
4b64e9b3d3a0af140f62f9a2309a5fba918433f7d6bd8c0ccd8e3df2c721ada8,
the exact verified source QC receipt and current Database stage. The
canonical player portrait input remains separate.

From Madden Mods:

    python -B Rosters/Portraits/coach_portraits.py --images "Artwork/Franchise/Coach Portraits/Final CCID" --receipt "Rosters/Portraits/Research Inputs/Coach Portrait Source/Final Coach Portrait QC Receipt.json" --output "Rosters/Portraits/Build Output/New Coach Portrait Candidate"

The tool validates all 127 source identities, local raw/PNG hashes, unique
pixels and accepted visual QC. It emits an isolated native coach archive,
three paired DB copies and a receipt. No game, source CSV or stage writes.
It guarantees every untouched native archive member and table body+CRC
remains byte-exact; the only DB cells changed are CSXP in the three mirrors.
An explicit --size 96 candidate uses the same source; --subset is only
for isolated smoke/research and cannot be staged as a complete pack.

Final source mapping: Coach Portrait IDs.csv. User-facing artwork is
Artwork/Franchise/Coach Portraits/Replacements Pending Native Test. Its
co-located index is intentionally not registered in Artwork/TextureIndex.json
until native validation and a dedicated adapter are approved. Renaming it
to Replacements prematurely could route numeric coach IDs to the player
portrait adapter. Once validated, use the same per-target committed
generation and incremental stable-ID semantics as player artwork: omission
retains prior committed slots, approved incoming PNG changes only its one
member, unknown IDs/conflicts rejected. Keep stock and committed deltas
local; third-party staff photos are not licensed for public distribution.

Native verification checklist: closed test install, exact merged DB and
archive pins, coach profile/negotiation and hiring screens (known Matt
LaFleur logical188/raw189 and an appended highest logical ID), distinct
ordinary/generated and former-player coach fallback, no unrelated player
portrait or franchise mutations. A 256px blank requires a controlled
comparison against the exact 96px candidate before considering any runtime
loader change. Do not promote to installer on offline format success alone.
