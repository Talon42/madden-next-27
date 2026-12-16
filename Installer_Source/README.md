# Building the installer

This folder builds `MaddenNext27_Installer.exe`. The public installer always installs the full bundle into a new folder. The game launcher it installs is `MaddenNext27.exe`.

1. Put the authorized cover, portable loader, and official Patch 6 in `Local/BaselineAssets`. Keep them out of Git.
2. Stage the tested payloads from each mod. Its `mod.json` says which paths it owns and gives the expected SHA-256 values. A hash is a file fingerprint, not an edit made to the game.
3. Set the next four-part version in `InstallerReleaseVersion.txt` and run `Pack.ps1`. The numbered installer lands under `Local/Releases`.
4. Verify the generated bundle and all declared file changes. Don't publish or draft a release without the approved local build; follow [Releasing](RELEASING.md).

**Where game edits happen:** the installer applies the mod catalog. Check each [mod guide](../docs/MODS.md) for the specific file, archive member, table, or byte range. Don't add a second owner for a shared file just to get a build through.

**What is in Local?** Inputs, build products, and release copies. Don't delete the whole folder: some files are required to rebuild. See the [technical build and verification guide](TECHNICAL.md) for commands and rollback.
