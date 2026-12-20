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
