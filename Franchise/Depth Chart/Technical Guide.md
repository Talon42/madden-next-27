Depth Chart technical guide
===========================

The Franchise 2026 membership and tested Patch 6 Play/Sim call sites gate native DCHT refreshes. ChartTransaction.h bounds writes and WeekCache.h avoids repeat work. Roster, ratings and injuries guide selection. Normal franchise saving handles persistence.

Source/TeamRatingScale.h sums 22 native starter weights to 100 (QB 13, HB 11, WR 6 each, K and P 1 each). Scale() rounds half up: 83 + 2.5 * (weighted average - 84), then clamps 0-99. TeamRatingTrial.cpp confines this replacement to verified UI routes. Missing or invalid inputs retain the native display.

Hypothetical customization: in Scale(), change "-25300" to "-25100" and update the comment's center from 83 to 84. An all-84 lineup now displays 84, not 83; 0 and 99 still clamp. Update Tests/TeamRatingTests.cpp and run the full command and disposable verification in Franchise/README.md. Check the visible Overall without changing the native simulation grade or the roster. Undo the source/test edits and restore the previous DLL. The old partial build was retired.

Native findings and round-trip cases: Franchise/Depth Chart/Research/Research.md.
