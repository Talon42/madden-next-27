# Madden NFL 2005: Borderless Window and Resolution

The current Patch 6 mod puts Madden in a borderless window and controls the **actual** menu and field render resolution. It includes a monitor and resolution picker with automatic desktop sizing and presets through 3840×2160. It does not replace the game's executable or launcher.

## Current combined release

As of installer 1.2.7.0 the display runtime is linked into `MaddenMods.dll`, not a local D3D9 proxy. See [Gameplay technical guide](../Gameplay/TECHNICAL.md) for the complete release profile. The standalone legacy preview below remains a test/reference workflow, not the current installer payload.

## Legacy split-DLL manifest installation

The standalone installer always includes this Standard mod. The developer CLI can also exercise individual profiles. See mod.json for the current version. The manifest adds the Direct3D DLL, settings picker, default configuration, and Detours notice beside the game; it will reject any existing file at those paths rather than replace another wrapper or a user's settings.

Stage the release bytes without touching any game directory. From this folder:

```powershell
.\Stage-ModAssets.ps1 -VerifiedPackage '.\Local\DisplayRelease\Package'
# Or use Native Display\bin plus the checked-in config/license:
.\Stage-ModAssets.ps1
```

`-VerifiedPackage` can point to any directory containing the extracted, verified release ZIP; for relative paths, run from the mod folder. The script verifies all four original hashes before copying to ignored `Local/Assets/` and refuses to replace locally staged bytes that differ. A fresh C++ build may produce different binaries because of toolchain or linker metadata. For this version, retain the verified release package and use it in preference to changing hashes. For a new release, test the exact compiled files and preview, bump the mod version, update the asset and operation result hashes, retain the new package, and rerun staging and integrated verification.

From the repository root, with the installer compiled and a clean portable baseline available:

```powershell
& '.\Installer_Source\Local\Build\Madden05ModTool.exe' plan --mods . --profile Custom --select borderless-window --baseline '<clean portable game>'
```

For a fresh install and rollback, follow the [project instructions](../README.md). Preserve any customized `MaddenDisplay.ini` separately before rebuilding. The manual preview steps below remain a separate option for a disposable test copy.


## Use the preview

1. Close Madden. Use a separate working Patch 6 copy when testing, and back up any existing `d3d9.dll` or `MaddenDisplay.ini`. Do not stack another Direct3D wrapper with this DLL.
2. Extract the preview files next to `mainapp.exe`. Open **Madden 05 Display Settings.exe**, choose a monitor and resolution, then save.
3. Restart using your regular launcher. The tested portable install uses **Play.exe**, not the retired `Play Borderless.exe` sidecar.

Press **Alt+Enter** while Madden has focus to switch to a movable window. Drag it by its title bar, then press **Alt+Enter** again to fill the new monitor. This changes presentation for the current session, not the configured resolution or saved monitor.

`Match monitor (automatic)` uses the monitor's physical desktop resolution up to the render limits. A disconnected selected display falls back to the primary monitor at the next launch. The picker does not change Windows display settings. Madden's old in-game resolution list is not extended; keep the stock gameplay request at 1024×768 or higher with this override. Original textures and movies, camera aspect ratio, and a native 4K menu control are separate work.

## Folder map

| Folder | Contents |
| --- | --- |
| [Native Display](Native%20Display/) | Active x86 DLL, settings app, build scripts, and Direct3D smoke fixture |
| [Release](Release/) | Player instructions, automatic-resolution defaults, and preview ZIP builder |
| [Research](Research/) | Startup measurements, external references, and implementation and test history |
| [Archive/Legacy Sidecar](Archive/Legacy%20Sidecar/) | Retired prototype kept for reference, not part of the release |
| `Game/`, `Local/` | Local test copy, traces, rollback files, and build artifacts; ignored by Git |

## Verified

- 2560×1440 borderless menu rendering and working mouse input; Select Teams, Select Sides, and a match launch verified.
- The picker saved 3840×2160, and the game measured that render size in the menus and loaded match on the 2560×1440 test monitor.
- The Direct3D fixture also passed 720p, automatic sizing across mixed-DPI displays, and fallback when the selected display was missing.

See [build and test instructions](Native%20Display/README.md) and [verification history](Research/Implementation%20and%20Test%20History.md). There are no game files, proprietary assets, saves, or binaries in Git.

On a clean install, Madden can show its stock first-run device dialog. Choose **Use desktop window** if prompted. If the freshly generated profile opens to a black window on a later launch, close the game and check that `Windowed Mode [Yes/No] = Yes` in the local `Saves/madden.ini`. Choose actual render resolution in the separate display settings app.

Installer 1.1.11.0 also includes the Native Display Play Call atlas cache fix. It recycles old atlas entries so new matches can reuse colored Xbox glyphs. Coin Toss artwork and the separate green player markers are unchanged.
