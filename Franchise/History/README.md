# Franchise History

Owner Mode shows the real regular-season record and winning seasons for each team through 2025, plus what happens in your 2026 franchise. Season Record is unchanged. This does not edit any table or save. Relocated teams keep their franchise history.

Edit baseline-2025.csv if you need to change a record. TOID is the original franchise ID from the live TEAM table, not the selected row or the team's current city.

## Build and stage

Use the full runtime profile from [AGENTS.md](../../AGENTS.md), including `-FranchiseHistory -TendencyTrial -PlayerAwardsTrial`. The awarded history is compiled into the existing Gameplay.dll; the permanent MaddenMods.NEXT bundle activates the history feature. No loose markers are needed. Pin the verified combined DLL in Database/Local/ReleaseRuntime and update FinanceRelease.json, then run Database staging and verify all installer profiles. Do not use the old partial history stage utility to replace the combined runtime.

## Technical

Patch 6 mainapp.exe: two verified Owner Mode header CALLs at RVA 0x27f607 and 0x27f61a. The first adds W/L/T to the native display record and recomputes percentage with ties worth half a win. The second adds winning seasons to the native count. No independent polling, external lookup, byte patch on disk, save migration, or historical OTRS rows. Native saves without the authored opening calendar keep their stock values. Madden retains its own timing for when a current season first counts.

Source: [2026 NFL Record & Fact Book](https://static.www.nfl.com/image/upload/league/apps/league-site/media-guides/2026/2026-Record-and-Fact-Book.pdf#page=338), printed pp. 337 and 383–417. A season counts when wins exceed losses. Use the league's franchise lineage and regular-season totals, including recognized AFL and AAFC records; combined wartime-team records are excluded from individual franchises to match the totals.
`Local/Sources/` holds the local copy of the NFL Fact Book and the history audit CSV. Neither is an installer input.

### Player Information historical awards (verified and staged)
The combined Gameplay runtime adds pre-2026 awards to the four Player Information counters (MVP, Pro Bowl, OPY/DPY, Off./Def. ROY). The native query runs first and returns simulated franchise awards; the patch adds only proven historical counts for the authored 2026 opening roster. It does not touch the detailed annual Awards list, saved AYPL/AWPL, weekly awards, or simulation logic. The AYPL template contains exactly 30 years of simulated award capacity and is queried outside the UI, so it is not used to preseed history.

- Official AP winners: [2026 NFL Record & Fact Book](https://static.www.nfl.com/image/upload/league/apps/league-site/media-guides/2026/2026-Record-and-Fact-Book.pdf#page=540), pp. 540–542. The 2004–2025 transcription covers all 110 award-year/category rows, maps to the verified opening identity file, and excludes players absent from the roster. Do not substitute honors the native card does not report.
- Runtime reconstructs identity from each active franchise PGID's POID and exact opening first/last names (no persisted PGID lookup or save changes). Checks the modern schedule anchor on positive matches. A team change does not remove history; a new or mismatched player identifier/name falls through to the original.
- Full native build opt-in: run Gameplay/Build-Test.ps1 with FranchiseCandidate, DepthChartRelease, SkipStartupVideos, FranchiseHistory, FinanceCandidate, TeamRatingTrial, EditPlayerTrial, TendencyTrial, and PlayerAwardsTrial. Output is Gameplay/Local/PlayerAwardsTrial/Gameplay.dll. Building does not enable the feature in an existing game.
- Manual smoke: a 2026 franchise player card should show Lamar Jackson with at least 2 MVPs, Matthew Stafford with at least 1, and Myles Garrett with his two DPOYs in OPY/DPY. Test a rookie with no history and a stock franchise as negative controls. After a simulated season, player card adds historical totals to in-save awards rather than replacing either.
- Stock lookup precedent: mainapp Patch 6 VA 0x84cc10 / call VA 0x6f06b0 reads DIOP into token 0x85 from active PLAY by DIGP. VA 0x80bb20 / call VA 0x70eb9b reads ANFP and ANLP into token 0x88 by the same DIGP. The combined read uses those same unsigned/string tokens. All four original native award argument sequences are validated before changing any callsite.

2026-12-19: Jacob confirmed the award counters and historical year headings in game. The paired career-stat/annual-history database and Gameplay 1.7.5 are verified and staged for the next installer; no installer rebuilt.
