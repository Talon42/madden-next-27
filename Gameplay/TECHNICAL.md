# Gameplay runtime - technical guide

The launcher checks the installed module and starts Madden with the receipt-owned MaddenMods.dll. The DLL uses the verified game factory call and shared Present/Reset paths. Runtime/Gameplay.cpp verifies the game version and settings; ModuleRegistry.cpp dispatches installed rules, InstalledFeatures.h reads the composed MaddenMods.NEXT feature flags, and Diagnostics.cpp writes MaddenMods.log. Changes are guarded in-memory patches, not a rewrite of mainapp.exe on disk. Without MaddenMods.ini, a display-only load leaves gameplay inactive.

## Rebuild and verify

From the repository root in PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File './Gameplay/Build-Test.ps1' -Release
Get-FileHash './Gameplay/Build Output/SimLateDownTrial/MaddenMods.dll' -Algorithm SHA256
```

This uses the pinned x86 Detours v4.0.1 source/static library in Borderless Window/Build Inputs/Detours401 and regenerates history, player awards, editor and tendency inputs. It runs synthetic checks without installing or launching Madden. Older isolated profile switches are for development; do not promote partial DLLs. The authoritative release pin is Database/Build Data/ReleaseRuntime/MaddenMods.dll, separate from the build output.

## Worked source edit

This is a hypothetical change, not the released behavior. To make a missing kickoff key default to the modern tee while keeping explicit 30, open Gameplay/Kickoff/KickoffTee.cpp. In both the initial and live-reload branches of Kickoff::Tick, change the ternary from `IsValue(..., L"35") ? 35u : 30u` to `IsValue(..., L"30") ? 30u : 35u`. Keep ApplyTee signature checks and placement constants untouched. Run the complete command above. In an authorized closed test build, compare a missing key versus explicit 30: normal tee should be 35 versus 30, and a safety kickoff must remain stock. Read MaddenMods.log. Restore the prior DLL or revert the two lines and rebuild. Normal tee customization requires no source edit; set the INI key instead.

See [display mechanics](../Borderless%20Window/TECHNICAL.md), [franchise finances](../Franchise/Budgets/Technical%20Guide.md) and the individual feature guides for their native behavior.
