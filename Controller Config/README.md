# Xbox Controller Config and Artwork

For custom Play Call/Coin Toss and receiver graphics, use the [Xbox Artwork replacement guide](../Artwork/README.md). Controller mappings and runtime are maintained here.

**What it does:** Makes the approved Xbox layout the default Config 1. Xidi translates controller input and addresses the change-of-direction slowdown. The game uses matching Xbox prompts. You don't need reWASD or a custom profile. Triggers are not added as separate digital buttons.

**What it changes:**
- In `data0/DB_TEMPLATES.dat`, member index 4 (fifth entry), updates the `EVTX` label field in the `EVBN` table. The member begins at file offset `0x8DD00`. Within it, the two groups start at `0xBCCC` (10 labels) and `0xC154` (8 labels), 20 bytes apart. The patch writes a glyph byte and a zero terminator per label, then refreshes the 4-byte checksum at member offset `0xC294`. The labels aren't action bindings.
- In `data0/UIS_LIB_FONTS.dat`, updates menu font members 11 and 12 and adds the `0xA1` glyph alias in member 15 for Coin Toss. Indexes start at zero.
- In `data1/STADATA.dat`, updates the receiver `PASSICON` artwork bank (member index 153). The display DLL also reads the installed `ControllerArtwork/PlayCall-Badges.png`.
- Adds game-local Xidi files, including `dinput8.dll`, `Xidi.32.dll`, and `Xidi.ini`. It does not install a Windows driver.

**To make a change:** Start with [the binding reference](Config1Bindings.json) for input or [the source art](../Artwork/README.md) for labels and badges. Stage with [Stage-ControllerMods.ps1](Stage-ControllerMods.ps1), then test the affected prompts and buttons. Don't hand-edit the shared game archives. [mod.json](mod.json) pins the exact before/after file hashes. `Local/Assets` contains required installer payloads, not disposable test files.

See [artwork packaging](Artwork%20Packaging.md) and [technical notes](TECHNICAL.md) for the build and test details.
