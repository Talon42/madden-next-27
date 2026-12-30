# Artwork tools

All commands start in the Madden Mods root. Python 3 and Pillow are required.

All archive-writing tools must follow the [native archive compression standard](../README.md#native-archive-compression). Preserve the original per-member storage codec, verify the final stream marker and decoded-data Adler-32 for codec 5, exact decoded bytes and unrelated member metadata, and require native validation before staging a changed codec. Legacy adapters that emit raw replacements are not proof of full native compatibility; migrate and verify each writer deliberately.

Native codec helper: native_codec5.py validates the complete codec-5
stream, not just decoded length, and encodes with a supplied full stock
codebook. It does not choose archive alignment or change stored pixels.
Run python -B Artwork/_Tools/test_native_codec5.py from the repository.
Existing archive writers have not yet been migrated; native in-game
compatibility is required before a migrated writer can stage assets.

During adoption of a native scene candidate, keep the original logical routes, native callback/activation behavior and stock fallback intact; do not stage test-only heap clones or diagnostic render intercepts. A native codec-5 authoring tool must verify the relevant final marker, checksum, stored/decoded content and unchanged siblings, then test the exact paired runtime and archive. Retain the minimal reproducible tool, source assets and compact evidence; remove temporary binaries and captured scenes only after their dependencies are adopted.

- artwork_pipeline.py: required consumer of TextureIndex.json and local
  stock archives. Run through Artwork/Test Import.cmd for game deployment
  or Artwork/Stage Installer.cmd for a verified stage. Both show a plan.
- controller_art.py: required artwork_pipeline.py module for Xbox HD
  badges and PASSICON archives. Do not run directly.
- export_originals.py: used by Artwork/Export Originals.cmd and both pack
  launchers. Produces PNGs from the exact indexed source slots.
- seed_controller_art.py: recovery utility for missing stock controller inputs.
  Run python -B Artwork/_Tools/seed_controller_art.py "<stock Patch 6 root>"
  "<approved game root>". It verifies both inputs, recovers StockSTADATA.dat,
  ApprovedSTADATA.dat and ApprovedPlayCall.png in _BuildData/Stock/controller-artwork,
  and exports reference images. It does not edit either input folder.
- test_artwork_pipeline.py and test_controller_art.py: focused archive and
  controller checks. Run python -B -m unittest discover -s Artwork/_Tools
  -p "test_*.py" only when authorized. Keep temporary paths under F:\Madden 05.

- native_appended_art.py: shared coach/event/team archive adapter. Validates
  every stock member, immutable metadata and exact assigned pixel/palette
  spans; ordinary Stage Installer and Export Originals commands consume it.
- portrait_stage.py and Rosters/Portraits/portrait_successor.py: player
  portrait archive stage and exact composed release dependency verification.
- hd_mmap_art.py: required shared UI archive adapter. Validates original
  member hashes, 2x/4x/8x dimensions, exact RGBA or alpha-preserving palette,
  native MMAP size/offset fields, aligned archive member layout and every
  protected member. Co-located component indexes resolve into one archive
  owner. Ordinary Stage Installer consumes it; do not run directly.
- test_hd_mmap_art.py: isolated shared HD archive regression, including two
  owners' component inputs, omission, one-member edit, rollback, export and
  duplicate member rejection. Run python -B -m unittest discover -s
  Artwork/_Tools -p test_hd_mmap_art.py from the project root.

Historical native scene repair authoring/reproduction (not the current complete archive builder): build_native_scenes.py requires --original-layout
alongside --base (exact corrected H authoring parent), --author (compiled
existing author_native_scenes.cpp), and --output (fresh Artwork/_BuildData
path). The authoring intermediate is not an installable archive. The final
archive preserves the original coach/rookie route IDs, native codec-5 Team
Management storage, and the original coach management compression block
structure with a recomputed Adler checksum. Its pinned source layout is the
pre-expansion UIS_GRP_ALL.dat (E78BB734...), stored under the existing Native
Scene Lifetime Trial/Team Management Paired Test backup. The H footer-only
parent is retained in Remaining Static Scenes Offline. Historical repair result SHA-256
b3e69e8957d58a78a7a0a85c3a90db60a09ade7f4683b575bf707b7f809d49f7.
