# Gameplay rules

One `Gameplay.dll` contains kickoff, touchback, overtime, franchise schedule/history, depth-chart, startup, owner finance, team-rating display and Edit Player modules. The Borderless Window loader starts it when Madden opens.

- **What ships:** `Gameplay.dll` and `Gameplay.ini`. The base [mod.json](mod.json) identifies ownership; the current paired runtime hash is resolved from Database/Local/Staged/receipt.json, not the historical base payload. The DLL checks the US Patch 6 executable’s SHA-256 before doing anything.
- **What changes:** the running copy of `mainapp.exe` in memory, not the executable on disk. Each rule below lists its exact patch site. No roster or stadium tables are edited here.
- **How to adjust:** close Madden, edit `Gameplay.ini` beside the launcher, then relaunch. Check `Gameplay.log` for the status of each rule. Keep traces and build outputs out of the installer.

| Rule | Where to start |
|---|---|
| [Kickoff](Kickoff/README.md) | `[Kickoff] YardLine`: standard tee at 30 or 35 |
| [Touchbacks](Touchbacks/README.md) | `[Kickoff] TouchbackYardLine`: regular kickoff result at 20 or 35 |
| [Overtime](Overtime/README.md) | `[Overtime] Enabled` and `ModernAI` |

See the [technical guide](TECHNICAL.md) for the Windows build, supported executable, module registry, and testing steps.
