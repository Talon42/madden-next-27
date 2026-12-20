# Budget tools

These optional tools read financial data without changing the game or saves. Run commands from Madden Mods. Replace the example save names with your own paths.

## Audit cap and payroll

python -B Franchise/Budgets/Tools/audit_budget.py earlier.fra later.fra

Reports each team's cap, payroll, penalties, discrepancies and future commitments as CSV.

To inspect annual growth in the test game:

python -B Franchise/Budgets/Tools/audit_budget.py "../MaddenNext27/data0/DB_TEMPLATES.dat"

## Compare successive seasons

python -B Franchise/Budgets/Tools/rollover.py earlier.fra later.fra

Use saves from the same stage in consecutive seasons. Reports cap room, payroll, penalties and available owner totals.

## Compare free agent markets

python -B Franchise/Budgets/Tools/compare_market.py first-ufa.fra second-ufa.fra

Use two active UFA saves in chronological order. Reports actual changes in cap and contract demands. Add --expected-growth 6 to compare against 6% annual growth.

Fields ending in _raw are not dollar amounts. See Technical Guide.md for units.
