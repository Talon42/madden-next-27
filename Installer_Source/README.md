# Madden 05 portable installer

The Windows installer is built here alongside the mod source. The baseline is still the existing US retail three-disc portable setup, the original official Patch 6 executable and verified patched engine, the existing portable version.dll and version.json, and the launcher. Only the mod stage is additional. Setup always creates a new folder and refuses an existing game directory.

## Build and run

Keep the existing installer cover and exact portable loader in the ignored Installer_Source/Local/BaselineAssets directory. Required filenames: cover.png and version.dll.bin. Alternatively point MADDEN_BASELINE_ASSETS at a folder containing those files. Keep owned retail disc images and Patch 6 outside Git; select their parent directory in the GUI, or use --media. Setup finds and verifies all four original files by SHA-256.

1. Run Compile.cmd on Windows to build the GUI, CLI and launcher into Local/Build. The .NET Framework tools included with Windows are used; no new package manager or internet download is required.
2. Stage the desired mod payloads into each mod's Local/Assets directory. For Borderless Window, run its Stage-ModAssets.ps1 against the tested release payload.
3. Run Pack.ps1 -Label preview from this folder. It creates Local/Releases/Madden05-Setup-preview with the programs, the verified companion Mods catalog, and resolved plans. Keep Mods beside Madden05Setup.exe. It contains only the mod payloads, not retail images, saves, or an installed game.
4. In the GUI, select an original media folder, new install directory, and profile. Use Dry run to review the intended changes; then Install. Official Patch 6 may show its own progress dialog.
5. Run the installed Play.exe. When included, the Borderless mod offers its Display Settings app once before the game starts. It will also remain available beside Play.exe. Fresh game profiles can still show EA's stock Select Device dialog; keep Use desktop window selected. The installer does not suppress that dialog or write another player's hardware profile. If a freshly generated profile later opens to a black window, close Madden and verify Windowed Mode [Yes/No] = Yes in the installed copy's Saves/madden.ini. This switch is separate from the mod's resolution picker.

## Profiles

- **Vanilla Portable:** the existing portable baseline only.
- **Core Only:** selects the catalog's Core mods and does not silently enable any Standard dependency.
- **Full:** selects all catalog mods, failing on missing dependencies, incompatible versions or conflicts.
- **Custom:** selects the chosen IDs and their required dependencies. Core mods are not implicitly forced. Duplicate mod IDs in a catalog are an error; v1 uses one locally staged version per stable ID.

Borderless Window and Resolution is Standard. There are no Core mods in this catalog yet. The official patch and portable loader are not mods.

## CLI examples

From the packaged directory, or from Local/Build with an explicit catalog:

```powershell
.\Madden05ModTool.exe plan --mods "<catalog>" --profile Full --manifest "<new plan.json>"
.\Madden05ModTool.exe plan --mods "<catalog>" --profile Custom --select borderless-window --baseline "<clean patched portable copy>"
.\Madden05ModTool.exe install --media "<owned retail media folder>" --dest "<new game folder>" --mods "<catalog>" --profile Full
.\Madden05ModTool.exe verify --dest "<installed game folder>"
.\Madden05ModTool.exe catalog --mods "<repository root>" --dest "<new Mods folder>"
```

A dry run does not create an installation, launch the patch, execute scripts or change the game. If requested, it writes only a new plan JSON. It can check the first required file states against an existing clean portable baseline. Without a baseline, file-state checks happen after the actual retail extraction and patch, before any mod changes. Asset hashes and conflicts are checked in either case.

The installed madden05-build.json records the retail hashes, exact baseline component hashes, resolved mod order, mod versions and manifest hashes, payload hashes, resulting file hashes, and declared first-launch tools. The verifier compares the recorded mod outputs and critical baseline components on disk. A changed setting or edited mod output is correctly reported as drift; the verifier does not undo player changes. It is not a signature or a full hash list of untouched retail assets.

Scripts are not executed unless the player enters the exact trusted mod ID. Even then they are local code, not an OS sandbox. The runner exposes a disposable work folder containing only declared inputs and will not copy undeclared outputs into the installation. Multiple mods claiming the same Windows path, including one archive, are rejected instead of silently composed. Built-in archive support is ZIP and BIGF/BIG4; Madden's TERF files require a reviewed adapter script or a verified complete replacement.

## Verification commands

- Tests/Run.ps1: synthetic dependency, profile, conflict, path, patch, ZIP/BIG and trusted-script tests, including a 5,000-mod dependency chain.
- Test.ps1 -PreviewOnly: writes a GUI preview under Local/Integration from an existing build. With -Media it tests verified disc extraction into a disposable folder.
- RollbackTest.ps1 -Media <owned-media-folder>: simulates the wrong Patch 6 input and checks that the incomplete destination is removed.
- LiveTest.ps1 -Media <owned-media-folder> -Profile Full -Catalog <staged-catalog>: creates and verifies a fresh, local integration test copy. Launch its Play.exe, not the live game, to verify runtime behavior.

First-launch tools are opened before the portable game process requests elevation; this follows Microsoft's [administrator broker model](https://learn.microsoft.com/windows/win32/secauthz/administrator-broker-model). If Play.exe is itself started as administrator, it offers to defer the settings tool rather than launch it elevated.

## Migration validation

- Staged the tested Borderless package and exercised all four profiles. Vanilla Portable and Core Only selected no mods in this catalog; Full and the applicable Custom selection resolved the same Standard package.
- Built the installer and CLI, passed the synthetic engine and first-launch suites, and installed a Full copy from the verified retail discs plus official Patch 6. The generated receipt verified the portable baseline and all four Borderless outputs. Planning against that already-modded copy correctly rejected an attempt to overwrite the existing DLL.
- Normal Play.exe showed the one-time confirmation, opened the declared display settings tool without changing the defaults, and remembered the choice. A second launch skipped the settings tool. Accepting EA's stock desktop HAL selection let the isolated Full copy render at 2560×1440 and reach Select Teams; a full match was not independently verified for that fresh installer profile. The existing borderless package's previous separate tests reached gameplay. The regular installed game was not modified.
