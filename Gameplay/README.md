# Gameplay rules

One `MaddenMods.dll` contains the display runtime plus kickoff, touchback, overtime, franchise schedule/history, depth-chart, startup, owner finance, team-rating display and Edit Player modules. The portable launcher loads the receipt-verified shared runtime when Madden opens.

- **What ships:** The combined `MaddenMods.dll` and `MaddenMods.ini`. The historical base [mod.json](mod.json) identifies the legacy package; the current resolved catalog gives DLL ownership to borderless-window and INI ownership to gameplay-kickoff; the current paired runtime hash is resolved from Database/Local/Staged/receipt.json, not the historical base payload. The DLL checks the US Patch 6 executable’s SHA-256 before doing anything.
- **What changes:** the running copy of `mainapp.exe` in memory, not the executable on disk. Each rule below lists its exact patch site. No roster or stadium tables are edited here.
- **How to adjust:** close Madden, edit `MaddenMods.ini` beside the launcher, then relaunch. Check `MaddenMods.log` for the status of each rule. Keep traces and build outputs out of the installer.

| Rule | Where to start |
|---|---|
| [Kickoff](Kickoff/README.md) | `[Kickoff] YardLine`: standard tee at 30 or 35 |
| [Touchbacks](Touchbacks/README.md) | `[Kickoff] TouchbackYardLine`: regular kickoff result at 20 or 35 |
| [Overtime](Overtime/README.md) | `[Overtime] Enabled` and `ModernAI` |

See the [technical guide](TECHNICAL.md) for the Windows build, supported executable, module registry, and testing steps.

Rebuilt installer 1.2.7.0: `MaddenMods.log` is the single built-in runtime diagnostic log for Gameplay, Display and Schedule. It resets once per launch, uses timestamped component prefixes and serializes record writes. Log failures do not prevent game hooks; third-party and developer tracing logs are independent. Isolated concurrency tests passed; live verification pending.
