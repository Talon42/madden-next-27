# Artwork

Replace newspaper banners and Xbox controller prompts with PNGs. All paths
below are relative to the Madden Mods repository root. No database settings
or controller bindings are changed by editing a PNG.

## Worked example: Chicago newspaper banner

1. Export the current reference:
   & ".\Artwork\Export Originals.cmd" "032-Chicago.png"
2. Copy Artwork/ExportOriginals/032-Chicago.png into
   Artwork/Franchise/Newspaper/Replacements/032-Chicago.png.
   Edit that copy, keeping the exact filename and 512 x 64 pixel dimensions.
3. Close Madden. Run & ".\Artwork\Test Import.cmd", select your authorized
   test install, review the plan and type YES. It backs up archive files,
   not saves. Reopen Madden and check the Chicago headline banner.
4. To undo, remove the replacement PNG and repeat Test Import.cmd.
   If the art is also staged for release, repeat Stage Installer.cmd.

The same recipe works for Xbox prompts. See
Artwork/_Research/Controller/Xbox/README.md for exact inputs, sizes and slots.

## Files and commands

- TextureIndex.json: source of truth for pack ID, filename, pixel dimensions,
  archive member and slot. Packs: franchise-newspaper-art, controller-artwork.
- Franchise/Newspaper/Replacements and Controller/Xbox/Replacements:
  redistributable replacement PNGs. Keep one edit per indexed target.
- Export Originals.cmd: export one unique filename or a whole pack ID.
  For ambiguous names, pass pack ID first and filename second.
- The dedicated _Export Newspaper Originals.cmd and _Export Xbox Originals.cmd
  may be copied to a working folder. They create a new Original directory,
  register the workspace, and look for a Replacements folder beside it.
- Test Import.cmd: review and apply verified archive edits to a closed test
  install. Stage Installer.cmd: prepares the same edits without changing a game
  or building an installer. Review and confirm both explicitly.
- _Tools: Python 3/Pillow implementation and focused fixtures. See
  Artwork/_Tools/README.md for each utility and its inputs and outputs.
- ExportOriginals/ and Original/: optional regenerable stock reference PNGs.
- _BuildData/Stock: required hash-pinned local game archive inputs.
  _BuildData/Staged: installer receipts and deltas. Workspaces.json:
  registered external artwork folders. Keep the stage and stock pins intact.
- _Research: reference notes and original editable SVG masters. Not build input.

An edit in Original or ExportOriginals has no effect until copied into
Replacements. Equal filenames in two workspaces for one slot are rejected.

The local _Texture Tools folder contains retired controller diagnostics only.
See its README for retained evidence. Current tools and build inputs are above.
