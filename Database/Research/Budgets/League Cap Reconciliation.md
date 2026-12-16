# League-wide 2026 opening cap reconciliation

Read-only comparison of CapSweep26's modeled opening ledger to all 32 clubs
in the December 15, 2026 [Over the Cap league snapshot](https://overthecap.com/salary-cap-space).
Local/LeagueCapReconciliation-2026/LeagueCapAudit.csv contains every team,
the current-year bridge, and separately labeled 2027 projections.
Receipt pins the source and game audit inputs. NFL active spending and
Madden player charges are not necessarily the same population.

14 teams have at least $25M more opening room than the source, six at least
$50M more. Adding the full source dead-money totals to the current opening
payroll while keeping the universal Madden cap puts 27 teams over; even
including the teams' inferred adjusted caps leaves 18 over. Salary-only
gap includes different active/reserve/practice population, cap components
and conversion differences; do not label it missing salary by default.

Miami's original test display can show $172.09M because the fixture's
TEAM.TMSA excludes the $23.23M TCP0 even though the verified native rollover
and Waddle split include current dead money in TMSA. Actual test-model
headroom is $148.86M after that charge. The generator now writes the inclusive
TMSA for future test builds; the existing test save was not changed.

Proposed next step: reconcile the mod's actual player pool to current-year
charges while keeping documented dead money and cap adjustments separate.
If Madden has no per-team cap-credit field, evaluate a clearly labeled
2026-only opening cap adjustment after accounting for roster differences;
do not pass negative credits through unsigned TCP0 or bake them into
contracts. Use known following-year dead obligations in TCP1 only after
a control validates that they roll into TCP0 once. Do not copy the $327M
real-world projection over the configured Madden growth curve. Test premium
free-agent bidding with matched controls after making cap space comparable.
