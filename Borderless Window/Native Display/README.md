# Native Display source

This is where the borderless runtime and the display settings app are built. Players use the installed settings app, not this folder.

1. Run `BuildNative.cmd` with Visual Studio C++ x86 tools and the Windows SDK. It produces `bin/d3d9.dll` and `bin/Madden 05 Display Settings.exe`.
2. Use `BuildSmoke.cmd` to create the separate smoke-test executable. It is not Madden and does not ship.
3. Stage only the verified outputs from the [main display mod](../README.md).

The settings app writes `MaddenDisplay.ini` only. The DLL changes rendering and presentation while the game runs; it does not rewrite the game executable. The installer hashes are in [mod.json](../mod.json). See [technical notes](TECHNICAL.md) for build inputs and test procedure.
