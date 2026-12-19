# Madden 05 portable installer

The Windows installer is built here alongside the mod source. The baseline is still the existing US retail three-disc portable setup, the original official Patch 6 executable and verified patched engine, the existing portable version.dll and version.json, and the launcher. Only the mod stage is additional. Setup always creates a new folder and refuses an existing game directory.

## Build and run

Keep the supplied Madden27Next cover and exact portable loader in ignored Installer_Source/Local/BaselineAssets as cover.png and version.dll.bin (or set MADDEN_BASELINE_ASSETS). Supply the official Patch 6 as patch.exe beside them, with the environment variable MADDEN_OFFICIAL_PATCH, or via Pack.ps1 -Patch <path>. The build embeds and verifies the exact official executable; it does not commit it to Git. Players select the parent folder containing their three US retail disc images. No separately supplied patch is required.

1. Stage the mod payloads declared by the catalog into each mod's Local/Assets directory. For Borderless Window, run its Stage-ModAssets.ps1 against the tested release payload.
2. Set the next installer version in InstallerReleaseVersion.txt, then run Pack.ps1 to build Local/Releases/MaddenInstaller_<version>/MaddenNext27_Installer.exe. Use four dot-separated fields (major.minor.patch.build); bump minor for new features and patch for fixes, resetting lower fields. Packaging refuses to overwrite a version. After a successful package, it keeps the three newest local installer versions and prunes older generated releases only. The EXE is the entire setup distribution; copy it anywhere by itself. Compile.cmd uses the .NET Framework tools included with Windows and leaves the developer CLI and launcher build under Local/Build.
3. Setup embeds a verified catalog containing only discovered mod manifests and their declared, hash-checked assets. It never reads an adjacent Mods directory. Only the official Patch 6 is embedded from the original media inputs. CD images, original saves and playable installs are not bundled. If mod contents change, stage and validate the new assets and rebuild the setup.
4. In the GUI, select the original media folder and a new install directory. Choose Install game. Setup verifies the three discs and bundled official patch and installs every bundled mod automatically. Official Patch 6 may show its own progress dialog.
5. Run the installed MaddenNext27.exe (Play.exe on pre-1.2.1.0 releases). When included, the Borderless mod offers its Display Settings app once before the game starts. It will also remain available beside the launcher. Fresh game profiles can still show EA's stock Select Device dialog; keep Use desktop window selected. The installer does not suppress that dialog or write another player's hardware profile. When borderless mode is enabled, Play.exe sets the existing stock Windowed Mode switch to Yes before subsequent launches. It leaves first-run device setup, the mod's display preferences, and all other profile values alone. An initial small EA window can still appear until the borderless display opens. The launcher gives EA the game directory with a trailing separator, so relative defaults such as Music resolve inside the portable install. If an existing Audio path is exactly the malformed default for this install, Play.exe repairs it without changing custom MP3 paths. Stock soundtrack files are bundled game content in Music; the Audio path setting is also how EA lets players choose a custom MP3 folder.

## Developer CLI profiles

The profiles below are for the developer CLI. The public GUI always uses the Full plan and has no dry-run button.

- **Vanilla Portable:** the existing portable baseline only.
- **Core Only:** selects the catalog's Core mods and does not silently enable any Standard dependency.
- **Full:** selects all catalog mods, failing on missing dependencies, incompatible versions or conflicts.
- **Custom:** selects the chosen IDs and their required dependencies. Core mods are not implicitly forced. Duplicate mod IDs in a catalog are an error; v1 uses one locally staged version per stable ID.

Borderless Window and Resolution is Standard. There are no Core mods in this catalog yet. The official patch and portable loader are not mods.

## CLI examples

Use the developer CLI from Local/Build with an explicit catalog. It is not shipped alongside the standalone setup:

```powershell
.\Madden05ModTool.exe plan --mods "<catalog>" --profile Full --manifest "<new plan.json>"
.\Madden05ModTool.exe plan --mods "<catalog>" --profile Custom --select borderless-window --baseline "<clean patched portable copy>"
.\Madden05ModTool.exe install --media "<owned retail media folder>" --dest "<new game folder>" --mods "<catalog>" --profile Full
.\Madden05ModTool.exe verify --dest "<installed game folder>"
.\Madden05ModTool.exe catalog --mods "<repository root>" --dest "<new Mods folder>"
```

A developer CLI dry run does not create an installation, launch the patch, execute scripts or change the game. The GUI opens the embedded catalog in a temporary folder for profile selection and planning, then removes it when setup exits normally. The CLI dry run can optionally write a new plan JSON. It can check the first required file states against an existing clean portable baseline. Without a baseline, file-state checks happen after the actual retail extraction and patch, before any mod changes. Asset hashes and conflicts are checked in either case.

The installed madden05-build.json records the retail hashes, exact baseline component hashes, resolved mod order, mod versions and manifest hashes, payload hashes, resulting file hashes, and declared first-launch tools. The verifier compares the recorded mod outputs and critical baseline components on disk. A changed setting or edited mod output is correctly reported as drift; the verifier does not undo player changes. It is not a signature or a full hash list of untouched retail assets.

The standalone installer does not bundle installation scripts. A reviewed developer-only installation script can be run through the CLI against an explicit catalog and only with its exact trusted mod ID. Even then it is local code, not an OS sandbox. The runner exposes a disposable work folder containing only declared inputs and will not copy undeclared outputs into the installation. Multiple mods claiming the same Windows path, including one archive, are rejected instead of silently composed. Built-in archive support is ZIP and BIGF/BIG4; Madden's TERF files require a reviewed adapter script or a verified complete replacement.

## Controller release packaging

The shared installer launcher invokes the version-pinned Config 1 module only when the supported Patch 6 engine, official Win32 Xidi binaries, and an approved Xidi.ini are present. Vanilla Portable without those optional assets keeps its original launch behavior. See [Controller Config](../Controller%20Config/README.md) and [controller artwork packaging](../Controller%20Config/Artwork%20Packaging.md) for sources, attribution, staging and manual acceptance.

Use Pack.ps1 with -BuildOnly when the recipient will do the installer test. The build still validates the manifest catalog as part of embedding it, but skips the separate bundle verification command and does not install or start Madden.

## Fresh-install display acceptance

The bundle verifier checks the catalog and its hashes, not the game screens. For changes to the launcher, display DLL, or controller art, check the packaged EXE in a new destination without copying an existing Saves or display profile. On the first launch at 1440p or higher, verify both logos on Select Teams and Select Sides, both logos on Practice Setup, the player/CPU Coin Toss prompts, and the Play Now command panel on both offense and defense (including Man Lock). Confirm the Audio path resolves to Music inside the chosen installation folder. Repeat once after closing and reopening Play.exe: the existing settings can switch the stock frontend to a different resolution path. A pass in the working test copy is not a fresh-install pass.

## Verification commands

- Tests/Run.ps1: synthetic dependency, profile, conflict, path, patch, ZIP/BIG and trusted-script tests, including a 5,000-mod dependency chain.
- Madden05ModTool.exe verify-bundle --setup <setup.exe>: checks the isolated embedded catalog and validates Vanilla Portable, Core Only and Full without game media.
- Test.ps1 -PreviewOnly: writes a GUI preview under Local/Integration from an existing build. With -Media it verifies extraction in scratch and removes the extracted files when the test ends.
- RollbackTest.ps1 -Media <owned-media-folder>: substitutes a wrong disc after discovery and checks that the incomplete destination is removed before the patch runs.
- LiveTest.ps1 -Media <owned-media-folder> -Profile Full -Catalog <staged-catalog>: verifies a complete install, saves its verification log and build receipt in Local/Integration/Logs, and removes the automatically created game copy in a finally block and removes the scratch parent if it is empty. For interactive gameplay, pass an explicit new -Destination outside Installer_Source; the caller owns and removes that copy.

First-launch tools and the game run from the normal-user launcher. Windows UAC is still used for a short-lived copy of the same launcher that owns the temporary 32-bit HKLM entry, following Microsoft's [administrator broker model](https://learn.microsoft.com/windows/win32/secauthz/administrator-broker-model). The helper never launches the game. The normal launcher creates the portable Saves junction and removes it on exit; the helper removes the temporary registry entry. Open MaddenNext27.exe normally, not with Run as administrator. For the live test, verify the main menu, the game's non-elevated status, and cleanup after a normal exit. The installer's official Patch 6 path remains elevated.

Test scripts keep disposable game files in _Installer Test Scratch next to Madden Mods, not under Installer_Source. Normal success and failure remove each owned run. If PowerShell is killed outright, remove the orphaned run only after verifying its ownership marker and that it is no longer in use.

## Migration validation

- Staged the tested Borderless package and exercised all four profiles. Vanilla Portable and Core Only selected no mods in this catalog; Full and the applicable Custom selection resolved the same Standard package.
- Built the installer and CLI, passed the synthetic engine and first-launch suites, and installed a Full copy from the verified retail discs plus official Patch 6. The generated receipt verified the portable baseline and all four Borderless outputs. Planning against that already-modded copy correctly rejected an attempt to overwrite the existing DLL.
- Normal Play.exe showed the one-time confirmation, opened the declared display settings tool without changing the defaults, and remembered the choice. A second launch skipped the settings tool. Accepting EA's stock desktop HAL selection let the isolated Full copy render at 2560×1440 and reach Select Teams; a full match was not independently verified for that fresh installer profile. The existing borderless package's previous separate tests reached gameplay. The regular installed game was not modified.

## Gameplay release check (1.1.9.0)

The Full installer includes the Gameplay rules module and its startup-only settings. Confirm an opening tee at 35, a kickoff touchback at the receiving 35, and a punt touchback at the receiving 20. These cases passed in the working test build. Packaging and hash verification do not replace the fresh-install gameplay check.


### MaddenNext27 1.2.1.0

The local numbered installer includes the isolated franchise candidate. The setup window reads its displayed version from the embedded InstallerReleaseVersion.txt. The installed MaddenNext27.exe includes the multi-size launcher shield icon. Build it using
`Pack.ps1 -Patch <official-patch.exe> -Catalog <staged-franchise-catalog>`.
See [Franchise installer merge](../Franchise/Schedule/Installer%20Merge.md) for
rebuilding that catalog from local, verified inputs. Without -Catalog, Pack uses
the regular root manifests instead. This is a candidate until its fresh-install
franchise gameplay checks pass.

Verified: the packaged resources match the supplied cover and official patch SHA-256 hashes. A disposable install sourced only the three disc images, applied the embedded patch, and verified the portable baseline and all 20 mod outputs. The game was not launched in this installation test.

## Draft GitHub releases

Use the [approval-only release workflow](RELEASING.md) for an exact numbered installer Jacob has tested and approved. It uploads only the installer to a GitHub draft and never publishes.

### Historical roster and depth-chart packaging

Earlier roster-balance, Xidi and depth-chart catalogs independently verified archive ownership, asset hashes, synthetic native tests and all four installer profiles. The current build **does not use those historical work orders**: the canonical Database stage supersedes their archive deltas and pairs one full Gameplay runtime with the current roster. The split launcher replaced a prior cross-process-memory implementation and avoids shipping that earlier launcher. The individual feature guides retain implementation evidence.

## Xidi x86 runtime prerequisite

The Full setup prompts only when its frozen plan contains controller-config and the machine does not have a usable Microsoft Visual C++ x86 runtime. This happens after media/plan verification and before game folder creation. The launcher also validates the installed x86 runtime when both controller wrapper files are present; it does not install anything on launch. The 32-bit service files checked are msvcp140.dll, vcruntime140.dll and msvcp140_atomic_wait.dll. Check the actual x86 system files, not the x64 redistributable.

The bundled Xidi 5.0.0 x86 binary reports linker 14.44. Treat 14.44 as the minimum toolset family; 14.52.37025.0 is the tested corrective package, not a claimed minimum build revision. The laptop reproduced an access violation in msvcp140.dll 14.32.31332.0. Bypassing the Xidi entry DLL let the same game reach the menu; updating x86 to 14.52.37025.0 and restoring the unchanged wrapper let the game launch. No display or gameplay fix is implied.

Build input: place Microsoft’s signed x86 redistributable in Installer_Source/Local/BaselineAssets/vc_redist.x86.exe (or the selected baseline assets directory), acquired from the [Microsoft x86 permalink](https://aka.ms/vc14/vc_redist.x86.exe). Staged input is 14.52.37025.0, 6,917,368 bytes, SHA-256 067B997E8E2D444EDA6F5ADCE816FCAB23154192C4C04F8EEBB24B01A757F4BF. The permalink can advance; verify Microsoft Authenticode, review the new pin and repeat the prerequisite test before deliberately updating it. The build verifier checks the embedded resource. The setup checks the extracted bytes again before elevation and verifies installed files afterwards. It never adds the redistributable to the game folder or requests an automatic restart. Developer CLI installation with controller-config requires the runtime to be installed beforehand.

Release checklist: exercise missing/old runtime (accept, decline, and cancelled elevation), a machine with only x64 installed, and a machine with an adequate x86 runtime (skip). Verify reboot-required handling, first launch with controller input and keyboard, and that copied installs with an old runtime get an actionable message. No fresh end-to-end run of the staged setup has been performed.

## Installer 1.2.5.0

The built wide finance runtime and template are pinned together; the template
preserves the 133-slot AWPL reserve. The installer folds the three verified
franchise/history/startup marker inputs into the single MaddenMods.NEXT file
and retains the exact Owner Mode logo data. Developer profiles retain their
original feature selections. The VC++ x86 prerequisite is included. The
schedule runtime creates one Saves/ScheduleRanks.bin only when it captures
the first standings snapshot, and never reads or imports obsolete root files.
The standalone simulator, test saves, audit exports, and developer tools
are not installer payloads. For current finance build/stage differences and test-only exclusions, see the [finance guide](../Franchise/Budgets/README.md).


### Next installer stage — 19 December (not rebuilt)

The canonical `Database/Local/Staged/receipt.json` and verified Full plan now contain the exact reviewed 2026 opening roster and 57-player polish, two native 170-row SADP curves, $90M offer ceiling, $301.2M opening cap, 6% growth, 17/18-bit finance layout, and 133 AWPL slots. Gameplay 1.7.3 is a single paired runtime including team-overall presentation recalibration, restored Franchise Edit Player, existing franchise/history/depth/skip and gameplay rules, and the corrected owner finance template guard. The staging resolver validates the protected finance table bodies and required module markers; exact runtime pin is recorded by the stage receipt. The Full, Vanilla, Core and Custom Franchise plans passed; three stock-to-reviewed archive deltas passed independent byte readback. All 21 mod-owned planned output files match the desktop test build except user-specific MaddenDisplay.ini resolution values. No extra markers or loose mods. Built and verified on 19 December: 18,791,424 bytes, SHA-256 `5df128233bd051498dc37101f8b36e74028c6089354e2f9bb1798354b449e0b6`. The embedded catalog independently matches all three staged database output pins and Gameplay 1.7.3. Synthetic database tests (12, one optional skip), planner/engine, first-launch and workspace tests passed; the test harness was corrected to include XidiRuntime.cs. The installer was not installed or launched, and team display/editor still require in-game acceptance. No GitHub release was published. Numbered path: `Local/Releases/MaddenInstaller_1.2.6.0/MaddenNext27_Installer.exe`.
