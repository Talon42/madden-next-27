# Borderless display and resolution

Madden defaults to borderless on the Windows primary monitor, using that monitor's desktop size. Set another monitor, a fixed render size or ordinary windowed mode with Madden 05 Display Settings.exe. The utility updates MaddenDisplay.ini only. Menu and gameplay render sizes can differ; Alt+Enter switches window mode without rewriting the saved profile.

The display layer is part of MaddenMods.dll. Windows supplies Direct3D9, and the game-folder d3d9.dll filename is left free for optional ReShade. Do not put our old proxy in that slot. No roster edit or fresh franchise is needed.

## Customize

Close Madden. In the settings app choose Fixed and 1920x1080, leaving menu size on its default. Restart through MaddenNext27.exe, check the logged gameplay back buffer, and verify menu pointer alignment and an exhibition. Restore Desktop and restart to undo. No runtime rebuild is needed.

| Key in installed MaddenDisplay.ini | Default | Meaning |
|---|---|---|
| Mode | 3 | 0 passthrough; 1 diagnostics; 2 windowed; 3 borderless |
| ResolutionMode | Desktop | Desktop uses selected monitor; Fixed uses Width and Height |
| Monitor / PrimaryMonitor | Primary / 1 | Choose monitor by name, primary, or nearest through the app |
| Width / Height | 0 / 0 | Valid fixed pairs 640x480 to 4096x2160 |
| FrontendWidth / FrontendHeight | 0 / 0 | Optional separate menu pair; zero keeps the native preference, explicit minimum 800x600 |

Native Display owns the runtime source, settings app, and optional Direct3D smoke fixture. Release/MaddenDisplay.ini is the reference default. Research preserves measured behavior. Build Inputs contains pinned Detours and legacy reference assets; Game is the protected Patch 6 baseline used by other tools, never a deployment target. See the [native mechanics and build guide](TECHNICAL.md).
