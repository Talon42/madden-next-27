# Opening-roster Player Acquisition History

The modern default roster now has a reviewed acquisition-history **candidate**. This is the History tab on Team Management and Player Information, not the Career stat grid. The scope is the 1,760 players on the 32 teams and the 621 free agents in the shipping modern roster. Historical/all-time teams, rosters, ratings, depth charts, contracts and saves are not rewritten.

## What the game reads

Patch 6 uses PLAY.PDRO/PDPI for original draft round/pick within the round, PYWT for years with the team, and PPTI for acquisition method or source club. The card at VA 0x5578e0 uses the native SEAI.SEYR and computes 2004 + SEYR − PYWT; the secondary presenter at 0x64e100 has a separate formatter. The former is why a correct one-year tenure looked like 2003 in franchise Year 1. Both display-only call sites are now covered by an isolated patch for the existing calendar module. It checks the existing authored-calendar signature, adds 22 to pre-opening as well as current-year labels, and leaves stock franchises and the underlying transaction calculations unchanged.

| Native PPTI | Meaning in Player History |
| --- | --- |
| A native team TGID | Trade source for a rostered player; former team for someone currently in FA |
| 1009 | Free agent signing, also used for documented free-agent practice-squad signings |
| 1015 | NFL draft |
| 1017 / 1021 | Fantasy / expansion draft (neither manufactured for opening players) |
| 1023 | N/A; no stale acquisition year displayed on modern calendar |

In new-franchise initialization the native game remaps valid template TGID values through its own team mapping at 0x704a00–0x704a86; it explicitly preserves method codes 1009–1023. Native roster updates at VA 0x700410/0x7005b0 still write PYWT when moving a player. Rollover increments years on the same club: in a previously completed sim, Dallas Goedert moved from SEYR 0 / PYWT 8 to SEYR 1 / PYWT 9 on the same team, without changing the displayed acquisition date. No live game test, sim restart or existing-save write was performed for this candidate.

## Sources and coverage

The cutoff is the end of September 8, 2026, immediately before the [official September 9 regular-season kickoff](https://media.nfl.com/football-information/2026/news/2026-nfl-schedule-announced). This is a historical snapshot of the public data and a mapping onto the project's existing club assignments, not an assertion that every game club is the NFL club at kickoff. Transactions in the source can be assigned to different NFL league years near the offseason; the UI's year uses the actual calendar year.

- [NFL-derived transaction feed](https://github.com/nflverse/nflverse-data/releases/tag/transactions) (2007–2026), [weekly roster snapshots](https://github.com/nflverse/nflverse-data/releases/tag/weekly_rosters) (2024–2026), [draft picks](https://github.com/nflverse/nflverse-data/releases/tag/draft_picks), and the reviewed career-stat identity crosswalk. Original draft selections are matched by GSIS and/or independently verified PFR identity. A draft acquisition uses its established season; no pick day is invented.
- Supplemental picks and discrepancies were checked against official sources: [Jalen Thompson, only supplemental selection in 2019](https://www.nfl.com/news/cards-take-jalen-thompson-in-supplemental-draft-0ap3000001035470), [Mo Alie-Cox undrafted](https://www.colts.com/news/2022-nfl-free-agency-mo-alie-cox-re-signs-signed-tight-end), [Malik Turner undrafted](https://www.seahawks.com/news/seahawks-promote-receiver-malik-turner-from-practice-squad). The two incorrect draft origin codes were removed. The mapping preserves original draft information independently of a later team acquisition.
- League-feed coverage gaps, especially reserve/future and undrafted signings, were supplemented with official club transactions and published team bios. Same-team role changes and extensions do not reset original acquisition where continuity is documented. Practice squad or later promotions are not mislabeled as trades. The finance, simulation and other franchise modules were not altered.
- All 2,381 identities and 621 FA former clubs are mapped; 1,841 player draft origins are verified. Among rostered players, 828 are draft acquisitions, 613 free-agent signings, 65 practice-squad signings, 94 trades and 43 waiver claims. The game has no native waiver-only code, so the 43 remain N/A in the method panel while their verified season is retained in PYWT. A further 117 game-club acquisitions are not known as of the cutoff (71 are verifiably later than kickoff). These stay neutral rather than inventing a move. No players are moved between rosters.

Examples: [Spencer Shrader](https://www.colts.com/news/colts-sign-k-spencer-shrader) remains undrafted and is now 2025 free agency for the Colts, Sauce Gardner keeps round 1/pick 4 and becomes 2025 trade with the Jets, and Jonathan Taylor retains round 2/pick 9 within the round, acquired by the Colts via the 2020 draft.

## Verify or reproduce

In Rosters/Working Data/Player Acquisition History, the reviewed official overrides, map_history.py and build_history.py are run from the repo root with Python -B. NFL inputs and hashes are kept there and outside Git. The final isolated archive candidate and per-player mapping/receipt are in this feature's Build Output/Player Acquisition History. The exact parent archive names and hashes are in the candidate receipt. The only mutated player lanes are PPTI, PYWT, PDRO and PDPI, plus the native PLAY payload checksum in template member 5 and the 33 matching team/FA copies. Archive metadata, all other tables, unrelated rows and unused bits were compared byte-for-byte.

The isolated final candidate was sealed on December 27 and handed to the combined test build, not the installer. Both native UI instruction windows and the native method switch were checked against the exact Patch 6 image. The x86 callback/stack fixture passed 7,684 stock, modern, valid-year, method and fallback checks. Verify the resulting UI in a **new default-roster franchise**; an existing save retains its saved source codes. Illustrative smoke checks are the three Colts above plus an existing stock-origin save, a modern later-year veteran and a FA with verified former team.

