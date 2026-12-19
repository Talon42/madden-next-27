# Borderless window and resolution

**What it does:** Runs Madden in a borderless window and lets you choose a monitor and the actual render resolution. The full installer includes it.

**To change a setting:** Close Madden, open **Madden 05 Display Settings.exe**, pick a monitor and resolution, and save. Launch Madden normally. The setting is stored in `MaddenDisplay.ini`.

**What it changes:** Adds the shared `MaddenMods.dll`, the settings app, the INI, and a license notice next to the game. Installer 1.2.7.0 leaves `d3d9.dll` available for optional ReShade; the no-ReShade candidate passed, while live ReShade and fresh-install acceptance are pending. It does not edit any game database, save, or executable on disk. [mod.json](mod.json) describes the legacy package; the current database-stage resolver pins the combined runtime.

**To rebuild:** Start in [Native Display](Native%20Display/README.md). Keep `Local/Assets`: it contains the verified files the installer needs. See [technical notes](TECHNICAL.md) for staging, rollback, and verification.

Rebuilt installer 1.2.7.0: `MaddenMods.log` is the single built-in runtime diagnostic log for Gameplay, Display and Schedule. It resets once per launch, uses timestamped component prefixes and serializes record writes. Log failures do not prevent game hooks; third-party and developer tracing logs are independent. Isolated concurrency tests passed; live verification pending.
