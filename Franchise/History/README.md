# Franchise History

Owner Mode shows the real regular-season record and winning seasons for each team through 2025, plus what happens in your 2026 franchise. Season Record is unchanged. This does not edit any table or save. Relocated teams keep their franchise history.

Edit baseline-2025.csv if you need to change a record. TOID is the original franchise ID from the live TEAM table, not the selected row or the team's current city.

## Test

Build Gameplay.dll using Franchise/Edit Player/Implementation/Build-MappedEdit.ps1 with -ProductionDryRun, -FranchiseHistory, and -StockUiArchive pointing to the stock Patch 6 UI archive. Put FranchiseHistory.enabled beside the test DLL to opt in on the next launch. Remove that marker with the game closed to disable the feature. The shared display DLL is untouched.

## Stage for the installer

From the repo root, run Gameplay/Build-Test.ps1 with -FranchiseCandidate, -DepthChartRelease, -SkipStartupVideos and -FranchiseHistory. That builds the installer-profile Gameplay DLL without the Edit Player dry run. Then run Franchise/History/stage_installer.py to promote the pinned release candidate and check the installer plan. The script does not build setup.

## Technical

Patch 6 mainapp.exe: two verified Owner Mode header CALLs at RVA 0x27f607 and 0x27f61a. The first adds W/L/T to the native display record and recomputes percentage with ties worth half a win. The second adds winning seasons to the native count. No independent polling, external lookup, byte patch on disk, save migration, or historical OTRS rows. Native saves without the authored opening calendar keep their stock values. Madden retains its own timing for when a current season first counts.

Source: [2026 NFL Record & Fact Book](https://static.www.nfl.com/image/upload/league/apps/league-site/media-guides/2026/2026-Record-and-Fact-Book.pdf#page=338), printed pp. 337 and 383–417. A season counts when wins exceed losses. Use the league's franchise lineage and regular-season totals, including recognized AFL and AAFC records; combined wartime-team records are excluded from individual franchises to match the totals.
`Local/Sources/` holds the local copy of the NFL Fact Book and the history audit CSV. Neither is an installer input.
