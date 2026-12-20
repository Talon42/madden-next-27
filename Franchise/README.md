Franchise
=========

Paths are relative to the Madden Mods repository. Use each feature's README for settings and examples: Franchise/Schedule, Franchise/Depth Chart, Franchise/Edit Player, Franchise/History, Franchise/Owner Mode, Franchise/Budgets, Franchise/Player Progression, Franchise/Sim Stats and Franchise/Simulator. The Simulator is standalone; features that change runtime code use MaddenMods.dll, not separate installed DLLs. Player Progression currently uses the stock native rules while its calibration is being established.

Shared build and controlled verification
----------------------------------------

From the repository root in PowerShell:

    & ./Gameplay/Build-Test.ps1 -Release

The complete x86 runtime is Gameplay/Build Output/SimLateDownTrial/MaddenMods.dll. This builds and tests; it does not install. For an authorized native test, close Madden, keep a hash-verified predecessor DLL under the project root, pair the new runtime with the guarded test database, restart and verify the relevant module in MaddenMods.log. Test a disposable franchise and the stated stock/negative control. Close Madden and restore the original DLL to undo. Do not touch the release runtime pin or staging unless staging was requested. Database-only edits use Database/_Test Import.cmd instead.

Retained evidence
-----------------

Retired experiment archives were removed after their findings were documented. Results that depended on the original retired fixtures cannot be reproduced exactly from those removed snapshots. Schedule/Research Inputs contains the verified archived inputs still used by documented Database research; Simulator/Run Data contains the active screen fixtures and resumable journals. Neither is an installer release base.
