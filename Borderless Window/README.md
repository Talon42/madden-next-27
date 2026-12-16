# Borderless window and resolution

**What it does:** Runs Madden in a borderless window and lets you choose a monitor and the actual render resolution. The full installer includes it.

**To change a setting:** Close Madden, open **Madden 05 Display Settings.exe**, pick a monitor and resolution, and save. Launch Madden normally. The setting is stored in `MaddenDisplay.ini`.

**What it changes:** Adds `d3d9.dll`, the settings app, the INI, and a license notice next to the game. It does not edit any game database, save, or executable on disk. [mod.json](mod.json) lists the exact file names and SHA-256 hashes.

**To rebuild:** Start in [Native Display](Native%20Display/README.md). Keep `Local/Assets`: it contains the verified files the installer needs. See [technical notes](TECHNICAL.md) for staging, rollback, and verification.
