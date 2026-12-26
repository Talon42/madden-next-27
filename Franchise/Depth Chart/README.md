Franchise Depth Chart
=====================

Refreshes CPU-managed lineups before Play or Sim. On the human team, Reorder Depth Chart = User preserves manual lineups; CPU delegates them. Teams with no changed inputs in the same week are not rewritten. No new save or separate DLL is required.

The related team Overall adjustment is display-only. It uses the weighted starters and does not replace the native grade used to simulate outcomes. There is no slider for the team rating.

CPU teams normally keep one healthy kicker and one healthy punter. They can carry an injured specialist and a healthy replacement. Extra healthy specialists are the first cuts when making room, and a weekly check can release extras even when no other cut is needed. User-controlled teams are not automatically cut.

Offseason cleanup preserves healthy free-agent kickers and punters for open jobs plus up to five spares per position, when players and database room allow. It does not create players or restrict signings.

Source/ holds the native Patch 6 lineup transaction, week cache and display scaling. Tests/ holds bounded-write and rating checks. Research/ retains native observations.

Worked check: manually swap two healthy players in a disposable franchise with Reorder Depth Chart = User, then Play or Sim and verify that order stays. Repeat with CPU enabled and a clearly better eligible reserve; the CPU-managed lineup may reorder. Undo by restoring User and restoring the manual slots or discarding the disposable save. Technical Guide.md gives a code-level display example.
