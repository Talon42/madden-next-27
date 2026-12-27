# Artwork tools

All commands start in the Madden Mods root. Python 3 and Pillow are required.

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
- prepare_native_appended_stage.py: reproduces an isolated first-generation
  artwork stage for the approved coach/Super Bowl source bank. Run from the
  repo root using python -B Artwork/_Tools/prepare_native_appended_stage.py
  --output <fresh folder beneath Artwork/_BuildData>. The source receipts,
  candidate archives and paths in each pack's index are required. No game or
  canonical stage writes.

- hd_mmap_art.py: required shared UI archive adapter. Validates original
  member hashes, 2x/4x/8x dimensions, exact RGBA or alpha-preserving palette,
  native MMAP size/offset fields, aligned archive member layout and every
  protected member. Co-located component indexes resolve into one archive
  owner. Ordinary Stage Installer consumes it; do not run directly.
- test_hd_mmap_art.py: isolated shared HD archive regression, including two
  owners' component inputs, omission, one-member edit, rollback, export and
  duplicate member rejection. Run python -B -m unittest discover -s
  Artwork/_Tools -p test_hd_mmap_art.py from the project root.
