# Gameplay runtime - technical guide

The launcher checks the installed module and starts Madden with the receipt-owned MaddenMods.dll. The DLL uses the verified game factory call and shared Present/Reset paths. Runtime/Gameplay.cpp verifies the game version and settings; ModuleRegistry.cpp dispatches installed rules, InstalledFeatures.h reads the composed MaddenMods.NEXT feature flags, and Diagnostics.cpp writes MaddenMods.log. Changes are guarded in-memory patches, not a rewrite of mainapp.exe on disk. Compiled gameplay settings no longer require MaddenMods.ini; the installer retains feature selection and the separate display configuration.

## Rebuild and verify

From the repository root in PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File './Gameplay/Build-Test.ps1' -Release
Get-FileHash './Gameplay/Build Output/SimLateDownTrial/MaddenMods.dll' -Algorithm SHA256
```

This uses the pinned x86 Detours v4.0.1 source/static library in Borderless Window/Build Inputs/Detours401 and regenerates history, player awards, editor and tendency inputs. It runs synthetic checks without installing or launching Madden. Older isolated profile switches are for development; do not promote partial DLLs. The authoritative release pin is Database/Build Data/ReleaseRuntime/MaddenMods.dll, separate from the build output.

## Required paired asset-signature preflight

An exact installer receipt proves what bytes are supplied, not whether a compiled runtime guard accepts those bytes. For every candidate asset revision, including controllers/labels, portrait/logo archives, native scenes, templates and streamed draft data, run this check against the actual paired object manifest after linking and **before** test installation or staging. A receipt-only or non-full profile is not a substitute for linked-object provenance.

~~~powershell
py -B '.\Gameplay\Tests\TestVerifyAssetGuards.py'
$manifest = 'F:\Madden 05\Madden Mods\<candidate>/Object and Pair Manifest.json'
py -B '.\Gameplay\Tests\VerifyAssetGuards.py' --manifest $manifest --profile normal --game-root 'F:\Madden 05\MaddenNext27'
if ($LASTEXITCODE -ne 0) { throw 'Paired asset-signature preflight failed' }
~~~

Use the manifest's **actual current normal/remote profile**; run both if supplying both. The explicit game root is used only for unmanaged baseline dependencies (mainapp.exe and UIS_GRP_POPUPS.dat). Use a verified baseline corresponding to the intended installation; never substitute unmatched stock assets. The tool validates the existing installation receipt and linked-object/source hashes; it checks whole-file native draft/history/UI guards, scoped finance table bodies, and the exact masked portrait layout and hashes. It inspects x86 COFF crypto relocations and all ordered digest bytes from the compiled object; an unknown crypto-bearing object, changed crypto-call census, missing dependency, unrecognized guarded scope, missing digest, or stale required pin fails closed. Review the exact feature and source/compiled object reported, prove archive/table/scene isolation and actual compatibility, and explicitly rebuild the affected object; never automatically update or bypass a pin merely to pass. SHA source/object attestations supplement, not replace, the remaining manifest/build guards.

After the authorized native launch, capture the freshly reset MaddenMods.log and verify the actual installed build and component activation:

~~~powershell
py -B '.\Gameplay\Tests\VerifyAssetGuards.py' --manifest $manifest --profile normal --game-root 'F:\Madden 05\MaddenNext27' --verify-installed --startup-log 'F:\Madden 05\MaddenNext27\MaddenMods.log'
if ($LASTEXITCODE -ne 0) { throw 'Paired asset or native activation failed' }
~~~

The startup gate is component-specific: e.g. prospect-pool ACTIVE is required, its HOLD is a failure, and specialist-draft ACTIVE containing the words stock fallback HOLD is **not** a failure. The owner-cash formatter is reported separately because it is not an archive hash guard; use --require-owner-cash when validating that feature. A supplied log is not cryptographically linked to the runtime, so only use the log from the just-completed launch. Native instruction signatures, in-memory scene canaries, runtime decoded texture fingerprints, feature flags and actual detour/renderer lifetime are explicitly unproven by the static check and retain their own fixture/visual checks. A full/runtime-aware release uses this check in addition to the existing stage and installer verification, never in place of those checks. Do not run this full-pair inventory against Vanilla/Core/custom partial profiles until their exact required guards are independently inventoried.

## Worked source edit

Edit Runtime/Configuration.cpp for a controlled source-only setting change, then rebuild the complete runtime. For example, change the compiled normal kickoff tee from 35 to 30, verify ordinary and safety kickoffs separately, and restore the approved value. No INI is read. The settings-only release was linked from the exact previously staged profile, with only Configuration and Gameplay initialization rebuilt; the original reconstruction matched all executable and data sections apart from the export timestamp. Keep experimental modules out of release builds.

See [display mechanics](../Borderless%20Window/TECHNICAL.md), [franchise finances](../Franchise/Budgets/Technical%20Guide.md) and the individual feature guides for their native behavior.

