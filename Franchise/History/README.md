Franchise History
=================

Owner Mode adds historical regular-season wins, losses, ties and winning-season counts through 2025 to the authored modern franchise. Relocation keeps original franchise history. The current Season Record stays native. Player Information adds verified MVP, Pro Bowl, Player of the Year and Rookie of the Year counters. Detailed awards and save history tables are not prepopulated.

Assets/ owns authored CSVs, Tools/ compiles them into the shared DLL, Source/ runs the display overlays, Tests/ validates totals and identity, Research/ preserves audit evidence. Stock-origin careers and unmatched players retain native data.

Worked example: in Franchise/History/Assets/baseline-2025.csv, change Chicago TOID 1 wins 809 to 810 in a hypothetical test. Retain losses 652, ties 42 and winning seasons 59. Use the complete build and test rollback in Franchise/README.md. The authored franchise's all-time wins should rise one while its current season is unchanged. Restore 809 and the previous DLL. See Technical Guide.md for IDs and source provenance.

## Historical records and Super Bowl history

The staged candidate now includes 1,024 verified team records for the 1966–2025 seasons (regular-season totals and regular/postseason game records), including all week metadata, and 64 verified individual league records. Team total offense/defense uses actual net passing plus rushing yards; eligible league rate statistics use their native scaled precision. The overlays compare these verified historical values with native franchise records without altering native saved record tables. Super Bowl history contains 60 complete games through LX, with a paired historical logo archive and native selector preserving the stock future-franchise logo.

The factual source datasets are under Assets: team-records-1966-2025.csv, league-records-through-2025.csv, super-bowl-39-60.csv and its source receipt. The two maintained compiler utilities reproduce Source/VerifiedTeamRecords.h and Source/LeagueRecordHistoryData.h byte-for-byte; the compiled headers are normal build inputs. The Super Bowl data comes from official NFL gamebooks, official Fact Book quarter scores, and independent statistical crosschecks. Database SBHY uses both template copies; never independently change a historical logo or ordinal without reconciling them. No original NFL media guides, stock game files or licensed logo images are distributed in Git.

See Technical Guide.md for the exact source pins and compilation commands. Prior historical record UI and Super Bowl manual checks and final production staging are separate from a fresh installer test.
