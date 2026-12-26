# NFL portrait acquisition

This tool downloads local test artwork from a roster identity match manifest.
It never edits the game or roster. An NFLverse data license does not license
the linked NFL or ESPN images. Keep photos, derived PNGs and packed artwork
out of Git and public installers unless redistribution rights are confirmed.

From the Madden Mods root, with Python 3 and Pillow available, generate the
matched CSV and match receipt using the pinned NFLverse roster/player inputs
and authoritative roster identity crosswalk:

  py -B "Rosters/Portraits/match_portraits.py"

Use --registry with the previous match CSV when refreshing the roster so
existing portrait IDs stay assigned. Unsupported identities remain unassigned.
Reviewed NFL Profiles.json supplies evidence for exceptions without GSIS IDs.

Acquire the pinned match CSV:

  py -B "Rosters/Portraits/fetch_portraits.py" "<matched manifest CSV>" --limit 10
  py -B "Rosters/Portraits/fetch_portraits.py" "<matched manifest CSV>"

Input columns: portrait_id (unique, nonzero digits), nflverse_url, nfl_url,
espn_id, gsis_id and full_name. Supply only identity-verified URLs and IDs.
Blank optional candidates are skipped. Sources are tried in that order.
Do not use a fuzzy name match as a photo ID. NFLverse source documentation:
https://nflreadr.nflverse.com/articles/dictionary_rosters.html

Rosters/Portraits/Research Inputs/Asset Provenance contains cached photos, JSON receipts and reference images.
Use --offline to inspect cached files without network traffic. A limited run
writes sample-downloads.json instead of downloads.json. Give parallel/manual
samples a unique --label to avoid overwriting other sample receipts. Use --reject-hash
to block a reviewed placeholder by its file or decoded-pixel SHA-256.
Exact duplicate decoded images across players are rejected and fallback
sources are tried. Novel or re-encoded placeholder art still needs review.
Unresolved players retain a missing entry in the receipt; do not copy another
player's portrait or assign the missing image as if it were valid.

## Normalize local PNGs

  py -B "Rosters/Portraits/normalize_portraits.py" "Rosters/Portraits/Research Inputs/Asset Provenance/downloads.json" "Rosters/Portraits/Research Inputs/Asset Provenance/Stock-1043-Tom Brady.png" "Rosters/Portraits/Research Inputs/Asset Provenance/Stock-0476-Peyton Manning.png" "Rosters/Portraits/Research Inputs/Asset Provenance/Stock-1504-Randy Moss.png"

The stock PNGs are separately exported native 96 x 96 references.
The median alpha bounds (left 12, top 13, right 79, bottom 80; right and bottom
exclusive) set the placement box. The tool trims transparent source
gutters, fits the photo without stretching, centers it horizontally and
bottom-aligns it to the native box. Default width is 256; use --width 192 for
an exact 2x reference or if the packer requires it. Opaque input is withheld
for a reviewed mask. These PNGs are converter inputs, not native files.
Each output receipt identifies the stock reference hash, dimensions, image
hashes and which images required upscaling. Madden runtime compatibility
must be confirmed independently.

NFL CDN acquisition defaults to a 1024-pixel no-upscale width cap for the
verified NFL Cloudinary URL form. Use --nfl-width 0 for an upstream original.
The receipt records both the provider URL and the actual requested variant.

## Verified identity registry and isolated database plan

Research Inputs/ contains the local pinned NFLverse players.csv and
roster_2026.csv, plus Sources.json with release URLs, dates and SHA-256.
The published source endpoints are:
  https://github.com/nflverse/nflverse-data/releases/download/players/players.csv
  https://github.com/nflverse/nflverse-data/releases/download/rosters/roster_2026.csv
Do not substitute a different release silently. If refreshing, update the
source receipt and rebuild/review the existing roster identity crosswalk first.
The complete registry carries a stable identity_key: GSIS where available,
otherwise the explicitly reviewed official NFL profile for Pavia/Wysong.
The primary match CSV is 2,379 NFLverse-backed identities; the complete
registry has 2,381, after the two independently reviewed official profiles.
Keep the old registry: never renumber existing approved identities.
Run seal_reviewed_profiles.py after the exact supplemental sharp acquisition
and independent visual review to reproduce Complete Portrait Matches.csv.
The generated receipt records source asset identities and exact image hashes.
Neither the registry nor a successful URL assigns a portrait to the game.

The stock archive contains 1,916 numbered members. Keep 1,650 existing safe
portrait IDs; the remaining 731 new IDs are reserved from 1916 through 2646,
including 12 historic collisions whose original stock slots must be preserved.
A missing photo is not a valid replacement. If an appended number is a gap,
reserve it as an unreferenced archive slot, never assign a player to its filler.
Only a ready normalized photo backed by acquired bytes may produce an edit.

After bulk and supplemental acquisition/normalization, create an isolated plan:

  py -B "Rosters/Portraits/build_portrait_db.py" plan --pair "Rosters/Portraits/Portrait Matches.csv" "Rosters/Portraits/Research Inputs/Asset Provenance/downloads.json" "<bulk normalized receipt.json>" --pair "<supplemental sharp input CSV>" "<supplemental sharp download receipt>" "<supplemental sharp normalized receipt>" --output "Rosters/Portraits/Build Output/Full Candidate/Plan.json"

The full plan requires every registry identity to be attempted exactly once.
It verifies source-receipt/hash binding, unique decoded photos, exact PGID/POID,
mirrored PLAY records, normalized PNG bytes, transparency, and safe ID ownership.
It records unavailable/withheld photos separately. --allow-subset is only for
an isolated proof sample, never a full roster build.

Use portrait_archive.py to pack that precise plan into a disposable native
archive. The pack report must bind the plan and actual archive SHA-256 and
identify validated replacement IDs, append IDs and reserved missing slots.
Then build the matched candidate (does not modify the installed game):

  py -B "Rosters/Portraits/build_portrait_db.py" build --plan "Rosters/Portraits/Build Output/Full Candidate/Plan.json" --archive "<candidate portrait archive>" --report "<native pack report>" --output "Rosters/Portraits/Build Output/Full Candidate/Database"

Only proposed new IDs with actual validated and packed photos change PSXP.
Existing safe IDs merely get artwork replacements; all other players and
historical entries keep their original IDs. The tool verifies both database
archive source pins, every edited field, unchanged members, and exact reverse
import. This does not stage canonical files, install, or approve distribution.

All downloaded NFL/ESPN photos and derived native artwork are local test
assets. Public visibility or a successful download does not grant redistribution
rights; NFLverse's data license does not transfer third-party image rights.
Keep raw sources, downloads, build outputs and artwork out of Git/public builds
unless the relevant rights have been confirmed. Only the reproducible tools,
non-image identity mapping and factual source/provenance notes are retained.

Use --workers 50 --rate 8 for a bounded parallel run. The global start
rate is capped at 8 requests/s (worker count is not request rate); server
429/5xx responses pause and reduce the rate. Cached verified successes
do not request the network. An offline complete run writes a separate
verified-downloads.json to retain actual network failure provenance.

## Face framing

The original silhouette-fit output made face sizes depend on shoulder width.
Use frame_portraits.py to align the eye level and facial scale to the
approved Amon-Ra St. Brown source (ID936). The original output is preserved.
Install OpenCV (tested 5.0.0), Pillow and NumPy in the existing Python setup.
The ignored local detector input is OpenCV Zoo YuNet 2023mar (MIT):
https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet
Model URL: https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
Pinned SHA-256: 8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4
The associated LICENSE is retained with the model. No photos are sent to
a server. Landmarks are used for scale/placement only, not identity.

  py -B "Rosters/Portraits/frame_portraits.py" --ids 906 936 1217 1233 1916 2645 2646 926
  py -B "Rosters/Portraits/frame_portraits.py"

The source is the exact verified acquisition cache. The 256px canvas places
eyes against the approved Amon-Ra eye position, uses a weighted geometric
mean of interocular distance and detected face width/height for scale,
preserves aspect ratio and alpha, and clips at the stock bottom margin.
No upscaling is allowed; uncertain or multiple detections or post-render
geometry outliers hold the previous verified portrait. Review the sample
comparison and full receipt before changing the archive; no live files are
modified. Historical ID remaps still use original acquisition PNG names.

Final reviewed framing: after the first full pass, seven held cases were
resolved by selecting alternate detector image widths and independently
checking output eye placement. Run:

  py -B "Rosters/Portraits/review_held_portraits.py"

It writes a separate Face Framing Final folder, retaining all previous
successful PNGs byte-for-byte and correcting only the seven. All 2381 now
have aligned facial geometry (one is the unchanged Amon-Ra reference).
Case Keenum's original photo ends early at y193 with the correct facial
scale; do not synthesize missing jersey pixels. Ronnie Harrison's original
photo already clips the top of his hair; do not fabricate additional hair.
Reviewed Comparison.png is for visual QA only, not an archive entry. The
receipt lists exactly the 2381 accepted portraits and image hashes.

## Replace a portrait in an existing installation

Double-click Artwork/Roster/Portraits/ReplacePortraits.cmd. Python 3.11+
with Pillow is required. The menu defaults to F:\Madden 05\MaddenNext27; choose
a different game folder by pasting its path or using Browse.

Use the player-ID spreadsheet and edit the matching PSXP.png in the
Replacements folder. Keep each PNG exactly 256 x 256, RGBA, with
transparent background. The filename is the logical PSXP, not the archive's
physical member index. Preview lists valid replacements and skips invalid,
duplicate or unassigned IDs. The 2,381 verified modern IDs are the only
editable slots; historic portraits and the reserved placeholders are protected.

Close Madden before selecting Replace. The tool checks the installed roster
DBs and exact compatible runtime, preserves every immutable archive byte,
round-trips the fixed-size palette, and writes only changed portraits. If no
pixels/palette change, there is no archive write. The tool does not change the
database, DLL, installer, save, or ID assignments. An incompatible runtime
blocks writes; do not bypass the guard. Preview works without it.

Each change first backs up the exact current archive in
Rosters/Portraits/Build Output/Replacement Backups, grouped by selected
game path. Restore lists these dated backups, validates them, and backs up
the current archive before restoring. Keep this workspace available.
No new permanent files are added to the installed game.

## Editable portrait folder

The user-facing Artwork/Roster/Portraits/Replacements folder
contains the 2381 verified PNGs, named by final logical PSXP (e.g. 2652.png
for Kyle Hamilton; raw TERF member is PSXP+1). Keep JSON receipts, reference
images, model files, caches, experimental builds and diagnostics out of this
user folder.

Current source/provenance is under Rosters/Portraits/Research Inputs/Asset
Provenance; historical artwork experiments are under Rosters/Portraits/Build
Output/Retired Artwork. Both are ignored by Git; images are local-only.
Relocation Index.json records exact former paths, per-file SHA-256 and new
paths; sealed receipts were not modified. portrait_paths.resolve_artifact
allows maintained tooling to resolve explicitly registered old paths.

Artwork/Roster/Portraits now contains only:
- Replacements (2381 PNGs).
- ReplacePortraits.cmd (user entry point).
- Portrait IDs.xlsx (player to logical PSXP lookup).

Canonical verified packed artwork is at Rosters/Portraits/Build Output/
Face Framing Final Candidate/UIS_LIB_PLAYER_PORT.dat. The historic-safe
parent is at Rosters/Portraits/Build Output/Historic Safe Candidate/
UIS_LIB_PLAYER_PORT.dat. Both retain their original exact SHA-256 and
are recorded in Final Archive Relocation Aliases.json beside the relocation
index. Earlier identity-stage CSV/JSON inputs are in Research Inputs/
Identity Provenance; the current Complete Portrait Matches Historical
Safe.csv remains in the roster portrait root. Do not put downloaded photos,
archive binaries, or spreadsheet copies into Git.

## Re-download only a selected player

The redundant raw download files, stock PNG extracts, previous normalized
PNG sets and preview PNGs were removed at Jacob's request. The current
editable PNGs remain only in Artwork/Roster/Portraits/Replacements.
Receipts, source URLs, source hashes, model and scripts remain. Old image
receipt paths are historical; raw bytes must be fetched again to replay the
original acquisition, and an upstream image can change. Final packed archive
verification can still resolve the 2381 surviving editable PNGs by logical ID.

Example: re-download Jack Fox (logical ID906) and reframe that one photo.
Run from Madden Mods. Use a fresh label/output path for another attempt.

  py -B "Rosters/Portraits/fetch_portraits.py" "Rosters/Portraits/Complete Portrait Matches Historical Safe.csv" --ids 906 --label fox
  py -B "Rosters/Portraits/frame_portraits.py" --ids 906 --receipt "Rosters/Portraits/Research Inputs/Asset Provenance/fox-downloads.json" --output "Rosters/Portraits/Research Inputs/Asset Provenance/Fox Review"

The resulting 906.png is a local review file. If approved, copy it into
Artwork/Roster/Portraits/Replacements and run ReplacePortraits.cmd.
Remove local review PNGs and raw .image files once no longer needed.
No full acquisition is required. The retained 256-pixel player art also
serves as the framing reference and safe fallback; no stock photo extraction
is required for this selective workflow.

The canonical packed framed DAT is intentionally retained because the
replacement helper requires its exact layout and hash. The historic-safe
parent and original stock rollback DAT are needed for validation ancestry
and recovery. These are packed format/build dependencies, not a duplicate
loose photo library.

The historical-safe parent archive (SHA-256
4b445300ebd540f8175c3a1dda2d0744e2edc62615872b51d862d8093164b0ca)
is now retained only at the existing exact rollback copy:
Franchise/Sim Stats/Build Output/Trial76 Native Lever Tests/Execution/
Face Framed Portrait Global Calendar Install/Exact Previous Rollback/data0/
UIS_LIB_PLAYER_PORT.dat. Do not prune that rollback while it is a pinned
portrait validation dependency. The resolver checks its exact hash and
follows the older sealed path aliases. The current framed reference stays
under Rosters/Portraits/Build Output/Face Framing Final Candidate because
the game installation can be changed by the replacement tool.

The duplicate wrong-pack archive and DB pair were consolidated to the
existing Historic Safe Portrait Test Install/Exact Previous Rollback
counterparts. Exact original paths/hashes remain in Relocation Index.json.

## Retired test archives

Jacob approved removing the obsolete wrong first-pass archive, corrected
intermediate archive and two 192/256-pixel mini test archives. Their exact
original SHA-256, size and retired paths are in Retired Artifact Pins.json
under Asset Provenance. Sealed proof receipts and relocation records remain
unchanged. The historical Historic Safe Portrait Test Install "Exact
Previous Rollback" no longer contains its wrong first-pass portrait DAT and
cannot be used to reproduce that withdrawn test rollback. The resolver
reports these specific retired archive paths rather than pretending the
historical proof bytes are still present. The current framed reference,
original stock archive and externally retained historic-safe parent remain
validated and available.


## Native compatibility and installer receipts

The official installer generates madden05-build.json from its resolved plan;
it is not a permitted mod asset. The installer gate binds the exact final
DB_TEMPLATES/DB_TEAMS and MaddenMods.dll operations and their owning packages
to the verified native policy. The installed replacement tool accepts the
exact approved developer receipt or a generated Full installation receipt
whose unique file/package records bind the same runtime/database hashes and
the portrait-artwork binary delta. It independently checks the actual installed
archive's protected native mask and actual engine/runtime/database hashes.

Do not create Replacement Runtime Compatibility.json merely because a build
compiles or a static test passes. To authorize a final runtime, independently
verify the reference portrait archive and a distinct materially modified
assigned portrait in native game, correct modern/historical identities and
the guarded clamp activation. The policy's schema 1, status verified,
raw_count and masked_sha256 must match the archive family. Pin the final
structural_runtime_sha256 and runtime_receipts mapping, candidate_manifest_sha256
and static_verification_sha256. native_validation must bind status pass,
runtime_sha256, runtime_receipt_sha256, database_sha256, reference_sha256,
registry_sha256, plan_sha256, masked_sha256, raw_count, guard_active,
identity_checks_pass, custom_edit_native_pass, custom_edit_archive_sha256 and
evidence_path/evidence_sha256 (the exact evidence file under Madden 05).
Any missing, mismatched or unverified prerequisite blocks publication.
The pending historical e7ed policy is not a final-runtime approval.
