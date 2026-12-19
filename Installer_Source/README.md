# Building the installer

This folder builds `MaddenNext27_Installer.exe`. The public installer always installs the full bundle into a new folder. The game launcher it installs is `MaddenNext27.exe`.

1. Put the authorized cover, portable loader, official Patch 6 and the pinned Microsoft x86 runtime in `Local/BaselineAssets`. Keep them out of Git.
2. Stage the tested payloads from each mod. Its `mod.json` says which paths it owns and gives the expected SHA-256 values. A hash is a file fingerprint, not an edit made to the game.
3. Set the next four-part version in `InstallerReleaseVersion.txt` and run `Pack.ps1`. The numbered installer lands under `Local/Releases`.
4. Verify the generated bundle and all declared file changes. Don't publish or draft a release without the approved local build; follow [Releasing](RELEASING.md).

**Where game edits happen:** the installer applies the mod catalog. Check each [mod guide](../docs/MODS.md) for the specific file, archive member, table, or byte range. Don't add a second owner for a shared file just to get a build through.

**What is in Local?** Inputs, build products, and release copies. Don't delete the whole folder: some files are required to rebuild. See the [technical build and verification guide](TECHNICAL.md) for commands and rollback.

## Include updated database tables

Edit the CSVs in the repo's Database folder, then run Database\_Stage Installer.cmd. It checks the data and prepares three binary deltas; it does not write to Madden or build a setup EXE.

Pack.ps1 checks that the staged CSV hashes still match. It combines the three deltas with the full local finance catalog at Franchise\Budgets\Local\Finance2026\Catalog (or a catalog explicitly supplied with -Catalog). Each database archive gets one writer, while the controller fonts and other non-database operations stay in the catalog. The canonical stage supplies the pinned unified Gameplay runtime and the installer composes the permanent MaddenMods.NEXT bundle rather than adding loose feature markers. The installer applies deltas to the verified Patch 6 originals; it does not bundle the complete EA archives.

If Pack says the Database is missing or stale, rerun _Stage Installer.cmd. If the baseline or catalog files are missing, restore the verified local inputs rather than adjusting hashes. Staging does not approve a release.
