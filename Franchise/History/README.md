Franchise History
=================

Owner Mode adds historical regular-season wins, losses, ties and winning-season counts through 2025 to the authored modern franchise. Relocation keeps original franchise history. The current Season Record stays native. Player Information adds verified MVP, Pro Bowl, Player of the Year and Rookie of the Year counters. Detailed awards and save history tables are not prepopulated.

Assets/ owns authored CSVs, Tools/ compiles them into the shared DLL, Source/ runs the display overlays, Tests/ validates totals and identity, Research/ preserves audit evidence. Stock-origin careers and unmatched players retain native data.

Worked example: in Franchise/History/Assets/baseline-2025.csv, change Chicago TOID 1 wins 809 to 810 in a hypothetical test. Retain losses 652, ties 42 and winning seasons 59. Use the complete build and test rollback in Franchise/README.md. The authored franchise's all-time wins should rise one while its current season is unchanged. Restore 809 and the previous DLL. See Technical Guide.md for IDs and source provenance.
