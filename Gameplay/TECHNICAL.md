# Gameplay runtime - technical guide

The launcher checks the installed module and starts Madden with the receipt-owned MaddenMods.dll. The DLL uses the verified game factory call and shared Present/Reset paths. Runtime/Gameplay.cpp verifies the game version and settings; ModuleRegistry.cpp dispatches installed rules, InstalledFeatures.h reads the composed MaddenMods.NEXT feature flags, and Diagnostics.cpp writes MaddenMods.log. Changes are guarded in-memory patches, not a rewrite of mainapp.exe on disk. Compiled gameplay settings no longer require MaddenMods.ini; the installer retains feature selection and the separate display configuration.

## Rebuild and verify

From the repository root in PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File './Gameplay/Build-Test.ps1' -Release
Get-FileHash './Gameplay/Build Output/SimLateDownTrial/MaddenMods.dll' -Algorithm SHA256
```

This uses the pinned x86 Detours v4.0.1 source/static library in Borderless Window/Build Inputs/Detours401 and regenerates history, player awards, editor and tendency inputs. It runs synthetic checks without installing or launching Madden. Older isolated profile switches are for development; do not promote partial DLLs. The authoritative release pin is Database/Build Data/ReleaseRuntime/MaddenMods.dll, separate from the build output.

## Worked source edit

Edit Runtime/Configuration.cpp for a controlled source-only setting change, then rebuild the complete runtime. For example, change the compiled normal kickoff tee from 35 to 30, verify ordinary and safety kickoffs separately, and restore the approved value. No INI is read. The settings-only release was linked from the exact previously staged profile, with only Configuration and Gameplay initialization rebuilt; the original reconstruction matched all executable and data sections apart from the export timestamp. Keep experimental modules out of release builds.

See [display mechanics](../Borderless%20Window/TECHNICAL.md), [franchise finances](../Franchise/Budgets/Technical%20Guide.md) and the individual feature guides for their native behavior.
