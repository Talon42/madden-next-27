# Native Display

Active source for the Windows x86 Madden NFL 2005 Patch 6 display mod. The DLL uses the system Direct3D 9 runtime and statically links the pinned Microsoft Detours 4.0.1 source. The settings executable writes mod configuration only. Neither tool modifies the game or its original settings file.

## Build and verify

1. Install Visual Studio C++ x86 build tools and the Windows SDK. Run `BuildNative.cmd`. For an offline build, point `MADDEN_DETOURS_ROOT` at the pinned Detours checkout. Expected outputs: `bin/d3d9.dll` and `bin/Madden 05 Display Settings.exe`.
2. Run `BuildSmoke.cmd` to build the separate fixture at `bin/mainapp.exe`. This is a test executable, not the game. The settings tool's `--self-test` checks configuration writes and size validation.
3. Run the fixture in a scratch directory with its own copy of the built `d3d9.dll` and a `MaddenDisplay.ini` set to Mode=3. Use the [release defaults](../Release/MaddenDisplay.ini) for desktop sizing, or set `ResolutionMode=Fixed` and explicit gameplay/frontend sizes to repeat a 720p or 4K check. Close Madden first, because the fixture also uses the name mainapp.exe.
4. For a real game check, use the separate Patch 6 copy and its regular Play.exe. Confirm menu mouse clicks, Select Sides, and match startup. The log records the actual swap chain and render measurements rather than inferring resolution from the window size.
5. Run the [preview packager](../Release/) to make a distribution ZIP. It takes only the two built mod files, config, docs, and license. Build artifacts and the fixture are not shipped.

`MaddenDisplay.example.ini` is for development; `Mode=1` traces startup without forcing a mode. The release starts in borderless desktop-match mode. In fixed mode, Width/Height control gameplay and FrontendWidth/FrontendHeight control menus. `Mode=0` disables the patch on the next launch. See the [current player instructions](../README.md) and [research and test history](../Research/Implementation%20and%20Test%20History.md) for limitations and earlier experiments.

## Controller artwork runtime

The headers in [Controller Config/Display Runtime](../../Controller%20Config/Display%20Runtime/) extend the same display DLL (there is no competing d3d9 wrapper). The installed controller artwork activates the verified selective button path by default; Vanilla/Borderless-only builds without the artwork file do not activate it. The optional developer MaddenTextureLab.ini keeps Ctrl+F10 and file reloads available. Do not ship the developer INI, texture captures, or diagnostic marker files. See [gray circle findings](../../Artwork/_Research/Controller/README.md).
