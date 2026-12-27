Franchise
=========

Paths are relative to the Madden Mods repository. Use each feature's README for settings and examples: Franchise/Schedule, Franchise/Depth Chart, Franchise/Edit Player, Franchise/History, Franchise/Owner Mode, Franchise/Budgets, Franchise/Player Progression, Franchise/Sim Stats and Franchise/Simulator. The Simulator is standalone; features that change runtime code use MaddenMods.dll, not separate installed DLLs. The desktop test build uses the replacement progression engine (Trial53). Its tuning guide and technical reference are under Franchise/Player Progression; native rules are historical research. Test installation is separate from installer staging.

Start with Franchise/Franchise Audit Checklist.md before judging or tuning an outcome. It owns the versioned acceptance targets. Franchise/Franchise Audit Technical Guide.md explains how to measure them. Report each run against its checklist version and keep results with that run.

For the native negotiation score and archived free-agent evidence, see Franchise/Player Interest/README.md.

Shared build and controlled verification
----------------------------------------

From the repository root in PowerShell:

    & ./Gameplay/Build-Test.ps1 -Release

The complete x86 runtime is Gameplay/Build Output/SimLateDownTrial/MaddenMods.dll. This builds and tests; it does not install. For an authorized native test, close Madden, keep a hash-verified predecessor DLL under the project root, pair the new runtime with the guarded test database, restart and verify the relevant module in MaddenMods.log. Test a disposable franchise and the stated stock/negative control. Close Madden and restore the original DLL to undo. Do not touch the release runtime pin or staging unless staging was requested. Database-only edits use Database/_Test Import.cmd instead.

Retained evidence
-----------------

Retired experiment archives were removed after their findings were documented. Results that depended on the original retired fixtures cannot be reproduced exactly from those removed snapshots. Schedule/Research Inputs contains the verified archived inputs still used by documented Database research; Simulator/Run Data contains the active screen fixtures and resumable journals. Neither is an installer release base.
