# Madden NFL 2005: Borderless Window and Resolution

The current Patch 6 mod puts Madden in a borderless window and controls the **actual** menu and field render resolution. It includes a monitor and resolution picker with automatic desktop sizing and presets through 3840×2160. It does not replace the game's executable or launcher.

## Use the preview

1. Close Madden. Use a separate working Patch 6 copy when testing, and back up any existing `d3d9.dll` or `MaddenDisplay.ini`. Do not stack another Direct3D wrapper with this DLL.
2. Extract the preview files next to `mainapp.exe`. Open **Madden 05 Display Settings.exe**, choose a monitor and resolution, then save.
3. Restart using your regular launcher. The tested portable install uses **Play.exe**, not the retired `Play Borderless.exe` sidecar.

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
