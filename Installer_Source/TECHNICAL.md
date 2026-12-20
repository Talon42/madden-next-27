# Madden 05 portable installer

The Windows installer is built here alongside the mod source. The baseline is still the existing US retail three-disc portable setup, the original official Patch 6 executable and verified patched engine, the existing portable version.dll and version.json, and the launcher. Only the mod stage is additional. Setup always creates a new folder and refuses an existing game directory.

## Maintained build workflow

From the repository root:

~~~powershell
# Do not restage merely to fix a failed guard; review the source change first.
& '.\Database\_Stage Installer.cmd'
& '.\Installer_Source\Build-FromStage.ps1' -PlanOnly
& '.\Installer_Source\Build-FromStage.ps1' -PlanOnly -Profile Custom -Select borderless-window
# After the next four-part release number is set, and only when a build is requested:
& '.\Installer_Source\Pack.ps1' -BuildOnly
~~~

Supply the four files listed in the README under Build Inputs/Baseline Assets (or set MADDEN_BASELINE_ASSETS to a verified alternative). Pack accepts -Patch for the exact official Patch 6 file. The build uses the Windows .NET Framework C# compiler. The canonical Database stage supplies the three archive deltas and pinned runtime; the base catalog supplies remaining reviewed manifests and payloads. The resolver rejects stale source hashes, unsupported baseline states, duplicate owners, conflicting writes and mismatched schema/runtime pairs. The numbered installer never overwrites an existing version. Development builds and CLI outputs go to Build Outputs without publishing a numbered release.

The portable launcher checks the install receipt before loading MaddenMods.dll with its approved hash. The displaced d3d9.dll slot is not installer-owned; optional ReShade may use it. Vanilla Portable and Core Only remain direct-launch profiles when the combined mod is absent. Temporary registry setup and the portable save link are scoped to the session; existing registry/saves paths are not overwritten. Player.cs and XidiRuntime.cs own the launcher behavior.

## Developer CLI profiles

The profiles below are for the developer CLI. The public GUI always uses the Full plan and has no dry-run button.

- **Vanilla Portable:** the existing portable baseline only.
- **Core Only:** selects the catalog's Core mods and does not silently enable any Standard dependency.
- **Full:** selects all catalog mods, failing on missing dependencies, incompatible versions or conflicts.
- **Custom:** selects the chosen IDs and their required dependencies. Core mods are not implicitly forced. Duplicate mod IDs in a catalog are an error; v1 uses one locally staged version per stable ID.

Borderless Window and Resolution is Standard. There are no Core mods in this catalog yet. The official patch and portable loader are not mods.

## CLI examples

Use the developer CLI from Build Outputs with an explicit resolved catalog; use Build-FromStage.ps1 -PlanOnly for the canonical compose-and-plan check. It is not shipped alongside the standalone setup:

```powershell
.\Madden05ModTool.exe plan --mods "<catalog>" --profile Full --manifest "<new plan.json>"
.\Madden05ModTool.exe plan --mods "<catalog>" --profile Custom --select borderless-window --baseline "<clean patched portable copy>"
.\Madden05ModTool.exe install --media "<owned retail media folder>" --dest "<new game folder>" --mods "<catalog>" --profile Full
.\Madden05ModTool.exe verify --dest "<installed game folder>"
.\Madden05ModTool.exe catalog --mods "<repository root>" --dest "<new Mods folder>"
```

A developer CLI dry run does not create an installation, launch the patch, execute scripts or change the game. The GUI verifies its embedded Full catalog before installation. The CLI dry run can optionally write a new plan JSON. It can check the first required file states against an existing clean portable baseline. Without a baseline, file-state checks happen after the actual retail extraction and patch, before any mod changes. Asset hashes and conflicts are checked in either case.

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
- Test.ps1 -PreviewOnly: writes a GUI preview under Test Outputs/Integration from an existing build. With -Media it verifies extraction in scratch and removes the extracted files when the test ends.
- RollbackTest.ps1 -Media <owned-media-folder>: substitutes a wrong disc after discovery and checks that the incomplete destination is removed before the patch runs.
- LiveTest.ps1 -Media <owned-media-folder> -Profile Full -Catalog <staged-catalog>: verifies a complete install, saves its verification log and build receipt in Test Outputs/Integration/Logs, and removes the automatically created game copy in a finally block and removes the scratch parent if it is empty. For interactive gameplay, pass an explicit new -Destination outside Installer_Source; the caller owns and removes that copy.

First-launch tools and the game run from the normal-user launcher. Windows UAC is still used for a short-lived copy of the same launcher that owns the temporary 32-bit HKLM entry, following Microsoft's [administrator broker model](https://learn.microsoft.com/windows/win32/secauthz/administrator-broker-model). The helper never launches the game. The normal launcher creates the portable Saves junction and removes it on exit; the helper removes the temporary registry entry. Open MaddenNext27.exe normally, not with Run as administrator. For the live test, verify the main menu, the game's non-elevated status, and cleanup after a normal exit. The installer's official Patch 6 path remains elevated.

Test scripts keep disposable game files in _Installer Test Scratch next to Madden Mods, not under Installer_Source. Normal success and failure remove each owned run. If PowerShell is killed outright, remove the orphaned run only after verifying its ownership marker and that it is no longer in use.

## Xidi x86 runtime prerequisite

The Full setup prompts only when its frozen plan contains controller-config and the machine does not have a usable Microsoft Visual C++ x86 runtime. This happens after media/plan verification and before game folder creation. The launcher also validates the installed x86 runtime when both controller wrapper files are present; it does not install anything on launch. The 32-bit service files checked are msvcp140.dll, vcruntime140.dll and msvcp140_atomic_wait.dll. Check the actual x86 system files, not the x64 redistributable.

The bundled Xidi 5.0.0 x86 binary reports linker 14.44. Treat 14.44 as the minimum toolset family; 14.52.37025.0 is the tested corrective package, not a claimed minimum build revision. The laptop reproduced an access violation in msvcp140.dll 14.32.31332.0. Bypassing the Xidi entry DLL let the same game reach the menu; updating x86 to 14.52.37025.0 and restoring the unchanged wrapper let the game launch. No display or gameplay fix is implied.

Build input: place Microsoft’s signed x86 redistributable in Installer_Source/Build Inputs/Baseline Assets/vc_redist.x86.exe (or the selected baseline assets directory), acquired from the [Microsoft x86 permalink](https://aka.ms/vc14/vc_redist.x86.exe). Staged input is 14.52.37025.0, 6,917,368 bytes, SHA-256 067B997E8E2D444EDA6F5ADCE816FCAB23154192C4C04F8EEBB24B01A757F4BF. The permalink can advance; verify Microsoft Authenticode, review the new pin and repeat the prerequisite test before deliberately updating it. The build verifier checks the embedded resource. The setup checks the extracted bytes again before elevation and verifies installed files afterwards. It never adds the redistributable to the game folder or requests an automatic restart. Developer CLI installation with controller-config requires the runtime to be installed beforehand.

Release checklist: exercise missing/old runtime (accept, decline, and cancelled elevation), a machine with only x64 installed, and a machine with an adequate x86 runtime (skip). Verify reboot-required handling, first launch with controller input and keyboard, and that copied installs with an old runtime get an actionable message. No fresh end-to-end run of the staged setup has been performed.
