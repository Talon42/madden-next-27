# Xbox Controller Config and Artwork

Config 1 is the default Xbox layout. Xidi supplies one game-local virtual
controller and corrects the left-stick direction-change slowdown. Matching
Play Call, Coin Toss and receiver icons identify the actual buttons. No
reWASD, custom profile, system driver or new digital trigger binding is needed.

## What is editable

- Controller Config/Xidi.ini: [Mapper] Type selects the one approved layout.
  The named mapping assigns A/B/X/Y/LB/RB/View/Menu/LS/RS in that order.
  [Properties] CircleToSquarePercentStickLeft = 100 is a percent (0 to 100).
  0 is uncorrected. [Workarounds] ActiveVirtualControllerMask = 0x01 exposes
  one controller. The staged configuration is hash-pinned; an edit requires
  coordinated launcher and manifest pins, not just a change to the text.
- Controller Config/Config1Bindings.json: reference for context-specific
  behavior, not a live setting. Labels are not action bindings.
- Xbox prompt artwork: use Artwork/README.md. Example: edit the black
  A badge inside Artwork/Controller/Xbox/Replacements/PlayCall-Badges.png,
  retaining its 48 x 48 cell at x=128, y=324 in the 512 x 512 sheet. Use
  Artwork/Test Import.cmd with Madden closed. A still selects in Practice,
  its badge changes visually, and green player markers stay unchanged.
  Restore the previous image and rerun Test Import to undo.

## Where things live

- Display Runtime: active shared renderer source and focused cache tests.
  Builds include it in MaddenMods.dll, not a separate controller DLL.
- Tools: stock archive transformations for labels, menu fonts and Coin Toss.
  Stage-ControllerMods.ps1 composes verified inputs; mod.json pins outputs.
- Build Inputs/Legacy Catalog: ignored, hash-pinned assets for the historical standalone manifest; the installer uses its canonical shared catalog.
- ThirdParty/Xidi: notices for the game-local upstream Win32 controller files.
- Retained Evidence: old Config 1 mapper trial captures and rollback inputs, not an active installer payload.
- Launcher: historical prototype; the production launcher is owned by
  Installer_Source, and does not write to a running game process.
- Research: the recorded controller mapping/format findings and small
  authored samples. Not an installer input.

See Controller Config/TECHNICAL.md for native fields and exact staging.
