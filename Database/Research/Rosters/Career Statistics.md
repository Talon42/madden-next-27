# Opening roster career statistics

## Native structure

The stock PC Patch 6 roster stores career data in `DB_TEMPLATES.dat` member 9 and mirrors the common fields of 32 club members (0–31) plus FA member 228 of `DB_TEAMS.dat`. In the stock roster, all 2,969 populated career records have exactly matching PGIDs and shared fields across the two archives. Team row layouts are narrower for PCDE, PCKI and PCOF; they are not byte-copy compatible. New franchise member 3 supplies the empty runtime table schema and capacity. The opening roster uses member 5 `PLAY` PGID identities; the import must use the actual current player IDs and never original stock player names/IDs. The editable [Table Dictionary](../../_TableDictionary.md) and [Table Index](../../_TableIndex.md) enumerate every per-table native field and member, including all new club/FA copies. Career records are not restricted to primary position when a real player has statistics in another category (e.g. a punter with a completed pass).

| Native table | Meaning | Opening records |
|---|---|---:|
| PCOF | Passing, rushing, receiving, fumbles, long plays, YAC, drops, broken tackles | 803 |
| PCDE | Tackles, sacks, TFL, passes defended, interceptions, fumble recoveries, return yards/TDs, blocks, safeties | 1,719 |
| PCKI | FG and PAT attempts/makes/blocks, distance bands, punts, kickoffs/touchbacks, long and net punt yards | 88 |
| PCKP | Kick/punt returns, yards, long and TDs | 346 |
| PCNG | Career games played (opening schema only) | 2,013 |
| PCOL | Pancakes and sacks allowed | 0 (not reliably sourced) |

Native career display queries the PC* tables directly by PGID (PCOF query VA 0x831EE0, PCNG 0x831940); the season-stat interface queries PS* separately. The game-stat posting path at VA 0x6F4070 reads the native career table pointer array (0x6F4217, data 0x8D52E0), reads the existing career row by PGID at 0x6F45AB, initializes only when the row is absent (0x6F45B5–0x6F45EE), maps the field prefix at 0x6F4630/3A, takes max for longest plays (0x6F4A14–0x6F4A1C), or adds the new game delta (0x6F4A28–0x6F4A30). Thus career-only baselines are compatible with normal game posting. The first trial left PS* historical rows empty; this was insufficient for the defensive player card. See the corrected native history import below. Existing franchise saves were not modified. The date labels are a separate presentation problem.

## Data and coverage

[Source workflow and receipts](../../../Rosters/Career%20Stats%20Sources.md); native transform `Rosters/career_stats.py` and PBP supplemental extract. All real REG seasons through 2025 only, not partial 2026, postseason or training camp. 2,379 of 2,381 opening identities and every veteran identity matched, 2,013 players with prior observed games across 9,067 player-seasons. No prior stats on 312 opening rookies; 56 experienced players have no qualifying prior game observations, not invented zero histories. GP uses the stronger observed stat or snap game count, not guaranteed official appearance for zero-snap games. 22 seasons / 878,844 REG plays extracted for missing long gains, return TDs, blocks/other specialist fields; rare ambiguous lateral return lengths omitted. The PFR advanced sidecar is used only if all relevant seasons reconciled to native source volume: drops 533/597 targeted players; 426/484 rushing players with after-contact yards and broken tackles. 285 FG seasons had complete reconciled distance lists including blocks. Data availability is field-specific; unknown remains native zero (not a claim of actual zero), no invented pancakes or offensive-line sacks allowed. Opening PCNG supports GP only, while franchise schema also has starts and downs; those extra fields start at native default. Sacks are integer native values: round half-up once at career aggregate (275 fractional sack totals). Total tackles follows NFL career page convention (solo + tackle assists, not adding with-assist recipient count again; some NFL leaderboards count that component differently).

| Player | Expected example through 2025 |
|---|---|
| Lamar Jackson | 116 observed GP; 22,608 pass yards, 187 pass TD; 6,522 rush yards |
| Matthew Stafford | 239 GP; 64,569 pass yards, 423 pass TD |
| Myles Garrett | 134 GP; 379 career-page tackles; 126 native sacks (real 125.5) |
| Jack Fox | 101 GP; 334 punts, 16,172 punt yards |
| Brandon Aubrey | 112/127 FG, long 65 |

Sources: [NFLverse player statistics dictionary](https://nflreadr.nflverse.com/articles/dictionary_player_stats.html), [NFLverse data assets](https://github.com/nflverse/nflverse-data/releases), [NFL Garrett career record](https://www.nfl.com/players/myles-garrett/stats/career), [NFL Jackson career record](https://www.nfl.com/players/lamar-jackson/stats/career). Input receipts preserve exact URL/hash; no raw PBP downloads retained.

## Storage and promotion

A previous completed 30-year run had 4,389/4,400 PCDE slots occupied in 2055; adding real career defense rows would risk running out even if a veteran never records new simulated stats. Reserve PCDE to 11,064 in empty member 3, equal to native PLAY capacity and above the theoretical 2,381 opening + 30×257 generated player count. The PCDE table is sparse and the expansion changes the header/checksum, not archive row size, field layout or gameplay. No 4400 literal found in decoded executable. Actual future save capacity and rollover must still be verified. PCOL was already near its pre-existing cap (1,178/1,200) in the old run; no OL rows imported here, so leave that unrelated capacity unchanged pending draft/progression design. Other PC capacities unchanged. Finance guard and AWPL unchanged.

Independent native archive comparison confirmed only career tables in member 9 and the 33 club/FA members, plus this exact sparse PCDE capacity change in member 3. Both live test archives and canonical seed published; 393 editable files including 204 new career table CSVs, byte-exact compile readback, matching IDs and common fields, signed raw data bit patterns preserved. Test hashes: DB_TEMPLATES a44801d19aef6ae19d9dd440a49631c79523ab89bbbfe020467acdbd62740cf2; DB_TEAMS 143821cb12eb70c674156fc01102793c8b2d8c19b3b746d9d33a9f9336700a13. Gameplay.dll, previous installer stage and existing saves are unchanged. This was the initial career-only trial, superseded by the following corrected import.

## Native annual history and full franchise field correction (2026-12-19)

The first fresh franchise remapped all 2,381 player identities correctly, but the narrower club PCDE/PCOF/PCKI tables lost five defense fields (including passes defended), three offense fields and two kicking fields when imported. The Team Management defense card also queries PSDE.sdpd, and absent annual rows suppress its entire career display. Restored the three club schemas to the exact existing global/stock franchise field layouts and supplied actual regular-season history (not synthetic rows). No new stat categories or fields invented. `Rosters/career_history.py` and `Rosters/publish_career_history.py` reproduce and validate this correction.

| Native annual table | Historical rows | Runtime reserve |
|---|---:|---:|
| PSOF | 2,870 | unchanged |
| PSDE | 6,574 | 45,000 |
| PSKI | 520 | 5,000 |
| PSKP | 735 | 6,500 |
| PSNG | 9,353 | 62,000 |
| PSOL | 0 | unchanged |

SEYR uses `(NFL season - 2026) & 63`; PSNG team identifiers are native one-based club IDs. 8,995 exact snap club-season allocations, 271 split club-seasons, 71 fallback recent-club allocations and one incompletely documented split. Unknown stats remain zero, not fabricated. Reserves accommodate the historical baseline plus observed 30-year simulation occupancy; defense career reserve stays at 11,064. Finance and AWPL data were not modified. Exact current native test archive SHA-256: DB_TEMPLATES `82f2cbaac9396840235ade0b3dd6257eac9433f5771ebffd8241478efad99653`, DB_TEAMS `7e3cef487815023f2291860f3c98da70a5415863c30b659dcfa8d3378f28d1ab`. 597 editable CSVs round-trip byte-exact. User confirmed the historical stats display after the native correction. First year-label trial at RVA 0x2706BE did not affect the Player Information career grid (confirmed live). The actual active scene is UIS_GRP_ALL group 7/9 (same bytes as 4/20), with Player Information and Rushing labels and command 9 at scene+0x9BE4F. Live memory independently matched that exact 641,460-byte scene. Its command-9 callback at RVA 0x24EE8A returns the base year into D4 for the visible row labels. The native stat lookup independently calls the unmodified 0x24E600 helper from 0x24E790 and subtracts 2004 for native season indexing; never change that lookup or underlying SEYR. The revised combined award/year candidate redirects only the command-9 presentation call, uses the authored calendar guard and retains the top card hook. The earlier irrelevant 0x2706BE historical mapping was reverted. Full regression passed. On 2026-12-19 Jacob confirmed the corrected year labels and historical awards in game. Long-run retention of the newly seeded history across offseason rollover remains unverified.

## Player Information award counters (verified and staged)

Native `AYPL` is annual history, not weekly `AWPL`. It has 4,290 slots (143 rows × 30 seasons), is read by non-display paths, and is not seeded by the native opening roster copy. Leave it unchanged. Four exact Player Information display queries (RVA 0x156D0D, 0x156D38, 0x156D62, 0x156D92) add the pre-2026 baseline to the native counters. Match the current PGID through its POID and exact opening player name, and require the authored franchise calendar. The detailed award list and underlying award tables are untouched. No new installed file.

The baseline maps the AP MVP, offensive/defensive Player of the Year, and offensive/defensive Rookie of the Year from the [2026 NFL Record & Fact Book](https://static.www.nfl.com/image/upload/league/apps/league-site/media-guides/2026/2026-Record-and-Fact-Book.pdf#page=540). Match only current opening identities; exclude retired or absent winners. The Pro Bowl baseline uses historical event roster indexes (original selections plus named replacements, not merely final participants), cross-checked against the [2026 NFL initial selection release](https://media.nfl.com/news-and-releases/pbg/rosters-announced-for-2026-pro-bowl-games-). Event 2026 counts as season 2025. All 85 official original 2025 selections with opening-roster identities matched; the other three are absent from this roster. Earlier event indexes can have incomplete coverage; unverified names are not guessed. Do not substitute AP All-Pro selections for Madden's Best QB/RB/etc. category. Player examples: Humphrey 4 Pro Bowls, Hamilton 3, Jackson 4 Pro Bowls and 2 MVPs, Stafford 3 Pro Bowls and 1 MVP. The local source receipt pins inputs, and `Rosters/career_pro_bowl_sources.py` regenerates the Pro Bowl input. The user confirmed the awards display; the opening history contains 777 honors across 284 players (729 Pro Bowl selections, 10 MVPs, 16 offensive/defensive Player of the Year awards, 22 offensive/defensive Rookie of the Year awards).


## Installer stage (2026-12-19)

Gameplay 1.7.5 and franchise-2026 1.2.2 resolved from the pinned native database stage. All 597 CSVs, archive hashes and paired runtime verify; no protected finance tables or current AWPL capacity changed. The Full plan matches all 21 mod-owned desktop outputs except personal MaddenDisplay.ini, and Vanilla Portable, Core Only, and custom franchise-2026 plans resolve. Gameplay SHA-256 `a11995af07795c9b46bfb0a5ec757a705cfded39d3c4278f3e627828ada14ebb`. Career history, year formatting and award display ship together on the next build. The installer itself was not rebuilt or launched.
