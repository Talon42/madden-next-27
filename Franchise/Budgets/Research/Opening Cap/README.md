Opening cap and payroll reconciliation
======================================

What we investigated and found
------------------------------

The roster conversion needed a playable opening cap without scaling every existing contract. The control reconciled annual player charges against recorded salaries and bonuses before comparing the cached team totals, not the other way around. The old $80.5M stock-scale opening snapshot had 55 players per team and all 32 cached TMSA values disagreed with the current player charges. They matched all 32 teams in the later offseason and Year 2 snapshots after the accounting refreshed. An opening cache mismatch alone is not proof that cap enforcement failed.

| Item | Interpretation |
| --- | --- |
| SLRI.SCAD | League limit in dollars, not a player or owner unit. The current opening value is $301.2M. |
| PLAY.PCSA | Current charge in $10,000 units; cross-check active annual base and allocated bonus. |
| TEAM.TMSA | Cached team payroll. In reconciled samples it equals player charges plus current penalty TCP0. Count TCP0 once; TCP1 is next year's penalty. |
| Owner cash | Different ledger and, where verified, $50,000 units. Cap room cannot fund an owner's cash purchase. |

Why this matters now
--------------------

Verify a new franchise before interpreting player-deal medians or changing salary bands. Opening roster contracts, penalties and native cap settings are separate inputs. Reconcile the charged contract slot and compare the same league phase before deciding a team overspent or the cap failed.

Evidence and reproduction
-------------------------

Rollover.csv is a compact matched club-level export of the old snapshots; it is not the current payroll. The database cap and roster research (Database/Research/Budgets/Research Notes.md) retains the controlled opening examples and detailed caveats. To inspect a fresh counterpart use audit_budget.py and rollover.py (Franchise/Budgets/Tools/README.md) on a saved opening or matched consecutive seasons. The fixture-specific sweep, external cap snapshot downloader, and ledger writers were retired with their pinned sources; these procedures do not recreate the exact old fixture.

Still unknown
-------------

Cache refresh timing in every UI path, current roster signing-market behavior, and complete contract comparability with live NFL data were not established by the opening checks. Late-year overflow needs transaction-specific tests; see Finance Storage (Franchise/Budgets/Research/Finance Storage/README.md).

Original 2026 inflation and price model
---------------------------------------


The original build tested a $301.2M opening cap, an 8% annual cap and salary baseline increase, new experience floors and RFA tenders, and a one-time CPI adjustment on selected owner prices. The historical CPI multiplier was 336.040 / 197.6 = 1.700607287. That multiplier was not an annual escalation rate or a blanket rule for all expenses.

GlobalTargets.csv records the chosen opening floors and tender targets. CapProjection.csv compounds $301.2M at 8% for up to 29 increases, with bookkeeping-unit and signed-dollar headroom; it is arithmetic, not a live engine test. Inflation.csv is the stock template extract, not the packaged 6% table.

The status matters because the current production growth is 6% in the canonical Database CSVs. The installer consumes a maintained base catalog plus canonical stage; it does not regenerate the old 8% catalog. Historical findings and later validation are in the database finance research (Database/Research/Budgets/Research Notes.md) and the two-career audit (Franchise/Budgets/Research/30-Year Audit/2026-12-18 Wide vs Baseline Follow-up.md).

Only outputs and design evidence are retained. To reproduce the projection, apply opening_cap * (1.08 raised to season_index), round to nearest dollar for display, and floor unrounded shared units separately. The obsolete writer and its local output path were removed rather than leave a second release procedure. Whether every expense category grows at a particular rate and whether the current 6% market balances over 30 seasons remain separate empirical questions.
