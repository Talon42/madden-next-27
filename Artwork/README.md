# Artwork

Replace newspaper banners, Xbox controller prompts, player and coach portraits, and historical Super Bowl logos with PNGs. All paths
below are relative to the Madden Mods repository root. No database settings
or controller bindings are changed by editing a PNG.

## Native archive compression

Preserve each original DAT/TERF member's storage codec when editing existing
assets. Codec 5 is native lossless compressed storage; codec 0 is raw storage.
Do not silently switch a compressed member to raw just because the archive
is a loose PC file. For a new appended member, document the chosen native
codec and verify compatibility. Existing approved raw replacements remain
valid only within their tested scope; migrate individually, not wholesale.

- Use the original decoded asset as the authoring reference. Repack losslessly
  with the original codec, native block structure/limits and accurate stored
  and decoded lengths; preserve member IDs, alignment and unrelated members.
- Verify that a stock no-op round trip is identical where practical and that
  each modified member decodes byte-for-byte to the intended authored asset.
  Keep all unmodified member payloads and compression metadata unchanged.
- Native compatibility is more than offline decode parity: retain original scene IDs and codec-5 stock block structure for same-length authored scenes when the generic encoder fails native loading. Check fresh franchise creation, the first save and overwrite, management routes and a full annual rollover before staging expanded shared archives. Preserve original-size fallbacks only for verified compatible profiles.
- Validate the exact archive/runtime pairing in the game before staging. For UI
  scenes, check first entry, repeated entry, data refresh, controls, and memory
  stability. For images, confirm the original image quality and intended size.
- Codec 5 requires a final end-of-block symbol, a 1-bit end-of-stream
  marker, and a bit-aligned 32-bit Adler-32 checksum of all decoded bytes.
  Verify both the marker and checksum as well as the decoded size and data.
  A decoder that stops at the expected size alone is insufficient: omitting
  the footer crashed startup even for native-size, byte-identical logos.
  Keep unchanged compressed members byte-identical. Recompute the checksum
  whenever decoded bytes change; do not simply preserve an old footer.
- Lossless archive compression is not texture compression. Do not reduce image
  quality, alpha, resolution or change the decoded pixel format merely to
  compress the archive. Smaller disk size is not proof of lower GPU usage.

The Coach Team Information fix established why this matters: the same authored
scene stored raw displayed stale news/reputation on re-entry; the original
codec-5 representation with stock codebooks and a bounded two-block encoding
preserved both through 20 repeated visits. This is evidence for preserving
native storage behavior, not proof that every archive or allocation problem is
fixed. Integrate and test codec-preserving writers before claiming coverage.


## Native UI scene lifecycle

Prefer authored native UI scene members loaded by the stock engine. If the same asset has multiple logical routes, preserve the original route identity, callback wiring and activation guards; verify each relevant context. Alternate native members may use a small scoped selector, but neither the selector nor the renderer should keep a relocated scene pointer or allocate a replacement scene on every visit. Use a safe stock fallback if validation fails and require the exact compatible archive/runtime pair for staging. Do not keep a legacy heap-clone fallback in the promoted build.

The test build has demonstrated native Team Management and Coach Info refresh, and the six remaining UI categories (Roster Breakdown, Coach Management, Fantasy Draft, Offseason Skip, Sign Draft Picks and franchise Edit Player Information). These are acceptance results for the tested routes, not proof of every duplicate route or a 30-year resource soak. The Fantasy Draft freeze was independently fixed by expanding the native FDPL database capacity; see Database/README.md. Adopt the paired test sources and archive writers into the canonical build and verify a clean rebuild before retiring the experiment folders.

## Worked example: Chicago newspaper banner

1. Export the current reference:
   & ".\Artwork\Export Originals.cmd" "032-Chicago.png"
2. Copy Artwork/ExportOriginals/032-Chicago.png into
   Artwork/Franchise/Newspaper/Replacements/032-Chicago.png.
   Edit that copy, keeping the exact filename and 512 x 64 pixel dimensions.
3. Close Madden. Run & ".\Artwork\Test Import.cmd", select your authorized
   test install, review the plan and type YES. It backs up archive files,
   not saves. Reopen Madden and check the Chicago headline banner.
4. Run Stage Installer.cmd and confirm to commit the artwork for future
   installer builds. Once successfully committed, removing that incoming PNG
   does not undo its artwork. Restore a prior generation or explicitly reset
   the pack to its approved base if you intend to undo committed changes.

The same recipe works for Xbox prompts. See
Artwork/_Research/Controller/Xbox/README.md for exact inputs, sizes and slots.

## Files and commands

- TextureIndex.json: small root pack registry pointing to each pack-owned index.
  Each co-located index defines filenames, dimensions, archive members and slots.
- Franchise/Newspaper/Replacements and Controller/Xbox/Replacements:
  redistributable replacement PNGs. Roster/Portraits/Replacements contains
  local-only portrait PNGs. Franchise/Coach Portraits/Replacements and
  Franchise/Super Bowl History/Replacements contain local-only historical
  art. Keep one edit per indexed target; use the correct pack folder when
  numeric filenames overlap.
- Export Originals.cmd: double-click for a numbered pack menu; press Enter
  for all images, type a filename for a single image, or LIST to see names.
  The existing filename or pack-ID arguments also work. For ambiguous names,
  pass pack ID first and filename second.
- The dedicated _Export Newspaper Originals.cmd and _Export Xbox Originals.cmd
  may be copied to a working folder. They create a new Original directory,
  register the workspace, and look for a Replacements folder beside it.
  Running one without arguments exports its whole pack, without overwriting
  a previous Original folder. Set MADDEN_ARTWORK_ROOT to the Artwork root
  (containing both TextureIndex.json and _Tools) if automatic discovery fails.
- Test Import.cmd: review and apply verified archive edits to a closed test
  install (player portraits use the dedicated ReplacePortraits.cmd; appended
  coach and Super Bowl archives require the coordinated database/runtime
  release and are not applied by Test Import). Stage Installer.cmd prepares all artwork without changing a game
  or building an installer. Review and confirm both explicitly.
- _Tools: Python 3/Pillow implementation and focused fixtures. See
  Artwork/_Tools/README.md for each utility and its inputs and outputs.
- ExportOriginals/ and Original/: optional regenerable stock reference PNGs.
- _BuildData/Stock: required hash-pinned local game archive inputs.
  _BuildData/Committed and Committed.required.json: durable committed
  artwork generation/deltas and atomic pointer. NEVER clean these as
  temporary build outputs. One last-good generation is retained for rollback.
  _BuildData/Staged is the older legacy migration source; do not discard it
  until the first committed generation is verified. Workspaces.json records
  registered external artwork folders.
- _Research: reference notes and original editable SVG masters. Not build input.

An edit in Original or ExportOriginals has no effect until copied into
Replacements. Equal filenames in two workspaces for one slot are rejected.

The local _Texture Tools folder contains retired controller diagnostics only.
See its README for retained evidence. Current tools and build inputs are above.


## Incremental installer artwork

Stage Installer.cmd previews each replacement folder, incoming and unchanged
counts, added or overwritten edits, omitted prior art, and archive payloads.
Initial portraits are counted separately from edits to the approved baseline.
A verified unchanged committed stage exits without asking for confirmation.
Stage Installer.cmd commits incoming PNGs by their registered texture ID over
the previous verified committed native archive. A new incoming PNG replaces
only that registered slot; omitted PNGs leave committed artwork unchanged.
An unchanged import creates no new generation. New artwork can use an already
registered slot, not invent a native index. Unknown/duplicate IDs, stale or
corrupted payloads and missing commit pointer stop the workflow.

After a successful commit you may manually clear the incoming replacements.
The build consumes the verified committed stock-to-result deltas, not old
installer executables. The committed generation plus its pointer and stock
inputs are required source state; do not clear those folders. The ordinary
installer build continues to reject pending new/changed incoming artwork until
you stage it. The first incremental commit migrates existing staged deltas
without needing every previous loose PNG.

To restore a previous generation (keep incoming files consistent or remove
them before the next stage so they do not reapply):
  py -B "Artwork/_Tools/artwork_pipeline.py" rollback

To reset an entire pack to its approved stock/base, explicitly confirm:
  & ".\Artwork\Stage Installer.cmd" --reset-pack franchise-newspaper-art

Remove incoming files for that pack before restaging, otherwise they will
be reapplied. Reset does not delete your source images. For source recovery,
export the actual committed native pixels (lossy palette conversion may
differ from the original source PNG) to a new local directory:
  py -B "Artwork/_Tools/artwork_pipeline.py" export-committed --export-pack franchise-newspaper-art --texture 032-Chicago.png --export-folder "Artwork/_BuildData/Chicago Recovery"

## Pack indexes and portraits

TextureIndex.json at Artwork root contains only pointers. Each registered
pack owns its own TextureIndex.json beside Original/Replacements, including
numeric logical portrait IDs (physical member = logical ID + 1).

The normal Stage Installer.cmd now commits portraits with all other artwork.
It stages the approved fixed-layout native archive and incoming edits in the
same atomic committed generation; omitted images retain their committed slots.
The production catalog is intentionally blocked until independent native
compatibility approval, exact paired DB archives, and exact compatible runtime
and their owner manifests are present in the final resolved installer catalog.
The runtime proof pins its exact developer receipt; the public install receipt
is generated from the resolved plan and checked semantically by the portrait tool.
This is staged source, not permission to publish or modify a game. Use the
dedicated ReplacePortraits.cmd for an approved test installation.

Recover a committed portrait: 
  py -B "Artwork/_Tools/artwork_pipeline.py" export-committed --export-pack portrait-artwork --texture 906.png --export-folder "Artwork/_BuildData/Fox Recovery"

## Isolated historical portrait test stage

The same incremental mechanism is available separately for the verified
2381 logical portrait IDs. Use:
  & ".\Artwork\Stage Installer.cmd" --portraits-test

This commits the approved framed native archive plus incoming valid 256 x 256
RGBA PNGs from Artwork/Roster/Portraits/Replacements to Artwork/
_BuildData/Portrait Test Stage/_BuildData/Committed. An optional separate
--portrait-incoming folder under Madden 05 can hold a subset. Omitted images
are retained. The archive is fixed-layout, with exact registry, stock,
protected-member mask, DB_TEMPLATES/DB_TEAMS and pending e7ed3 structural
runtime candidate pins. e7ed3 is the isolated compatibility candidate, not
the current live/default runtime. The newer live runtime is a separately
validated descendant. This opt-in test stage never enters the official
installer catalog; native compatibility and promotion remain separate.

Test rollback:
  py -B "Artwork/_Tools/artwork_pipeline.py" rollback --portraits-test
Test native-pixel recovery (logical ID906, a new folder):
  py -B "Artwork/_Tools/artwork_pipeline.py" export-committed --portraits-test --texture 906 --export-folder "Artwork/_BuildData/Fox Recovery"

The isolated full/empty/50/empty test verified exactly 2331 other assigned
and 274 protected raw members unchanged. The full portrait stock-to-result
delta was 158,831,443 bytes and 21,714,487 bytes in a ZIP (level 6). One last-good
committed generation is retained for explicit rollback. No user images were
automatically deleted or official installer rebuilt.

Appended coach and Super Bowl packs preserve all stock members. Their
TextureIndex.json files pin the exact stock and approved reference archive
inputs and stable slot IDs. Keep those referenced files and local compatibility
policies; they are required even if incoming PNGs are later removed. Do not
change the existing archive/member count. A new logo or coach picture can be
staged into an existing indexed slot, but the final paired DB/runtime and
archive hashes must be revalidated before installer acceptance.

## HD interface and Gameplan

The shared UI index owns COMMON, FRONT_END and PDAIMAGES exactly once.
Artwork/UI/README.md describes the native archive names, source dimensions,
verified runtime compatibility and how to change a replacement. The component
indexes remain beside each source artwork directory. Six optional newspaper
FRONT_END screen parts are registered in Franchise/Newspaper/Front End
TextureIndex.json under the shared UI owner; the independent newspaper pack
continues to own its own newspaper images. Use the HD Interface Artwork
export choice to recover those six shared parts. New PNGs in the customary
Newspaper/Replacements folder still route to the correct member by filename.
No previous newspaper artwork was lost in the empty-index migration.
