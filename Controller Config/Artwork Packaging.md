# Controller artwork installer package

The source artwork and the verified gray-circle findings are in [Artwork/Controller](../Artwork/_Research/Controller/README.md). The controller manifest here packages both Config 1 and its matching glyphs.

- The 512 Ã— 512 Xbox Play Call atlas is authored artwork only. The display DLL merges the ten pinned cells into the native atlas. It never replaces unrelated native pixels.
- The verified draw filter hides only straight-alpha gray/white button quads of the identified shared circle. Green formation markers and other tints remain untouched. No UIS_GRP_ALL.dat change is installed; both offline scene edits were rejected as crash-prone.
- Deltas update the known Patch 6 DB_TEMPLATES, UIS_LIB_FONTS, and STADATA archives to the exact locally approved outputs. They carry only literal changes and references to stock input ranges. Do not check in any original or modified EA archive.
- The display DLL reads ControllerArtwork/PlayCall-Badges.png from the installed game directory and displays the HD artwork by default. Developer preview is still available via a local MaddenTextureLab.ini and Ctrl+F10. Preview settings, source artwork, diagnostics, and scratch captures are not installed.

## Stage and build

Use [Artwork](../Artwork/README.md) to stage Play Call or receiver replacement PNGs. The installer composer folds them into this package's already owned targets, keeping one writer per file. The baseline staging tool below still provides the approved runtime, fonts, mappings and controller assets.

Run the source-level staging tool with paths to a clean Patch 6 build, the approved artwork build (or a local snapshot of its three modified archives), and the official Xidi ZIP:

    & ".\Controller Config\Stage-ControllerMods.ps1" -BaselineGame "<clean Patch 6>" -ApprovedGame "<approved test build>" -XidiZip "<Xidi-v5.0.0.zip>"
    .\Installer_Source\Pack.ps1 -BuildOnly

Staging pins the three original and resulting archives, the generated delta bytes, and the required assets against the manifest. Unrelated bytes or unexpected targets must fail. Do not loosen hashes to build from an unknown copy.

Manual release acceptance: install to a separate new folder, open Play.exe, verify the existing Display Settings flow, confirm A selects in Practice, compare black button badges and the green player circles, then check on-field receiver badges and movement after changing direction. The first packaged installer is deliberately not run by the builder. To undo, use a fresh stock/previous installer destination instead of overwriting a working tree.

In 1.1.2.0, the font archive retains the 17 stock menu atlases byte-for-byte. The display DLL substitutes the HD texture only when the draw coordinates match one controller glyph. Other letters keep native sampling. The staging tool also accepts the previous exact all-atlas font snapshot and rebuilds the narrowed archive from it.

## Coin Toss and kickoff prompts

The player sees the same black A badge as Play Call; the CPU has no choice badge. The single controller font delta preserves the two Play Call/Configuration atlases and adds only the 0xA1 alias in font member 15, with no texture or existing character changes. The shared display DLL recognizes the fixed Coin Toss panel and replaces the player prompt using the existing PlayCall-Badges.png. It leaves normal text, field markers, and other shared uses of the circle texture alone. No second mod writes UIS_LIB_FONTS.dat and no extra installed asset or trace hotkey is needed.

## Play Now command rings

Play Now uses the shared circle with a lower-opacity tint in its command panel. Match only the white rim and gray fill shapes behind Ask Madden, Package and Flip Play, plus the two defensive Man Lock positions. Keep the black Xbox badges and green formation markers. The draw filter lives in the shared display DLL; this correction changes no font, team-logo archive, or clipping rule.
