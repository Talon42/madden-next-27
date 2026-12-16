# Opening cap sweep candidate

CapSweep26.fra is a new opening test save, not a game-wide implementation.
It derives from the verified Waddle control, preserves current colleges,
and retains Waddle's separately validated Miami/DEN split. Eight original
overages clear; all clubs have at least $4M of opening room in the saved
ledger. Reconciliation: Local/CapSweep-2026/teams.csv and players.csv.

211 individually verified schedules, 14 previously researched charges,
and six bounded reserve-only reflows are represented. Only reserve reflows
are discretionary: the same amount moves to the following year, with no
cut to total or bonus. The exception rows use verified later playing-year
charges where available, keeping the native schedule otherwise. Those rows
do not model arbitrary old-club dead money or void years; only the tested
Miami Waddle penalty is included. PAYROLL reconciliation is for this save,
not a validation of startup generation or future cap behavior.

Test: load CapSweep26, compare Team Salaries against teams.csv, transact
or sign one minimum free agent, save-as and reload, then simulate into the
2027 re-sign period. Check year-two balance particularly on the six teams
with a reserve reflow. Do not merge into the stock roster, installer, or
other saves until the annual-slot initialization has its own validation.
