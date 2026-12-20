# Xbox prompt artwork

Paths are relative to the Madden Mods root. Controller Config owns input and
the renderer. Artwork owns images.

- Play Call and Coin Toss: edit
  Artwork/Controller/Xbox/Replacements/PlayCall-Badges.png (512 x 512).
  Preserve all ten 48 x 48 cells and keep pixels outside those cells transparent.
- Receivers: export with & ".\Artwork\Controller\Xbox\_Export Xbox Originals.cmd".
  Copy a 64 x 64 Receiver-<button>.png from Original into Replacements,
  edit it, and keep transparency. Only the registered PASSICON slot changes.
- Development/Glyphs contains editable masters. The game uses the staged PNG,
  not these vectors. Do not reuse numbered or trigger artwork as a binding.

The A cell begins at (128,324). To recolor A, change only the inner letter or
rim of that cell, leave all other cells untouched, then use
& ".\Artwork\Test Import.cmd" with Madden closed. Check A in Play Call and
Coin Toss; the green formation markers must remain. Restore the PNG and import
again to undo. Other cells and slot rules are in the adjacent TECHNICAL.md.
