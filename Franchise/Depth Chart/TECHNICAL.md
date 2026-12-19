# Franchise Depth Chart

Madden NFL 2005 US Patch 6 Franchise mod. It prepares CPU-managed depth charts before the first playable or simulated game of a week. Later games only reconsider involved teams when their roster, injuries, lineup or ratings changed. Coach Management’s **Reorder Depth Chart** option is respected: **User** protects a manual lineup; **CPU** allows the game to reorder it even on a human-owned team.

- `PregameDepthChart.cpp`: current pregame development entry point.
- `ChartTransaction.h` and `ChartTransactionTests.cpp`: existing-slot updates, verification, and rollback tests.
- [Research and test history](Research.md): native paths, evidence, and acceptance tests.
- `Local/`: ignored prototypes, binaries, build logs and gameplay traces. Do not ship or commit these.

Run `./Build-Dev.ps1` from PowerShell to run the synthetic rollback suite and produce a new x86 test DLL under `Local/`. It requires the pinned x86 Detours library from Native Display and the MSVC x86 C++ build tools. The script never installs, launches, or writes to a game or save.

The wrapper forwards the original Gameplay DLL from a preserved local copy. This is not an installer payload. Existing saves and the main test installation are not part of this source folder.

**Status:** Regular-season testing verified the first Sim refresh, same-week Play, and both User and CPU settings on a human-owned team. Same-week reload was verified live: a single new league pass before Sim, with no repeat on subsequent Play. Packaged in installer 1.2.5.0; the older test results above describe the verified paths, not a claim that every fresh-install variant was retested.


For release, run Gameplay/Build-Test.ps1 -FranchiseCandidate -DepthChartRelease.
It links this code into the primary Gameplay DLL through the module registry.
It requires the verified Patch 6 executable and the Franchise 2026 bundle membership (or legacy Franchise2026.enabled marker). It never loads the development wrapper or its extra DLL, and it does
not generate RosterWeekTrace.log. Package only the main Gameplay DLL through
the installer catalog; keep developer binaries and traces local.
