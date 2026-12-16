# Rosters

Maintains the built-in MaddenNext27 roster and its matching depth charts. Existing franchise saves own their rosters and do not inherit these edits.

## Edit and stage

1. Run `python -B current_roster.py check 'F:\Madden 05\MaddenNext27'` from this folder. The canonical editable file is `Local/Current/MaddenNext27.ros`; the accompanying archive pair and receipt are the baseline. Do not edit an older Roster00 export.
2. Edit the underlying ratings in the roster, not the displayed Overall. Run `python -B current_roster.py stage-ratings 'F:\Madden 05\MaddenNext27' --out Local/NextRatings` using an unused output directory.
3. Review the changed players and charts in the receipt. The tool stages both archives without installing them. Verify a fresh franchise and check a played game before distributing; retain the matching prior archive pair for rollback.

## What changes

- `data0/DB_TEMPLATES.dat`, zero-based member **5**, holds the built-in `PLAY`/ `DCHT` tables. `data0/DB_TEAMS.dat` mirrors clubs in member **TGID − 1** for stock TGID **1–32** and free agents in member **228**. The tool matches `PLAY.PGID`, guards team and role references, and verifies both archives together.
- Ratings staging recomputes `PLAY.POVR` with the conversion model and preserves `PIMP`. It reranks affected `DCHT` slots, preserves unrelated charts and tie order, and flags ambiguous specialist slots. This is not a claim that the game uses precisely the same Overall formula.
- The roster balance pass caps clubs at **55**, keeps one K and P, and protects minimum position groups without imposing an FB minimum. See the evidence notes for conversions, free agency, colleges, appearance, and ratings studies.
- The separate opening-payroll tool updates only `TEAM.TMSA` (unsigned **19 bits**, **$10,000** per unit) and checksums in the roster/archive pair. Its charge source is a pinned native opening franchise. Do not substitute a later save or mix an unmatched archive.

See [research and reproducible experiments](Research%20Notes.md), [college corrections](CollegeCorrection.md), and [franchise budgets](../Franchise/Budgets/README.md).
