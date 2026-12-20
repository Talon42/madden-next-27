Finance storage: capacity, contracts and display
================================================

What we investigated
--------------------

Early tests asked whether modern offers, stored contracts, annual charges and owner totals remained correct through native save/reload and transactions. The field declared in a file, the native offer queue, the final contract, and the screen formatter are different stages.

What we learned
---------------

| Experiment | Evidence and consequence |
| --- | --- |
| Save-only schema edit | A 14-bit PLAY.PSBO passed offline readback but native resave restored the 13-bit layout. In the Love fixture the high bit moved into the adjacent status field (PVCO 0 to 4). Editing stored schema alone does not change the live layout. |
| Wider PLAY alone | Baltimore's submitted ~$86.24M bonus still became $4.32M before installment allocation; the carried $29M plus that wrong new bonus reconciled to four $8.33M slots. This was a real write-path loss, not just a visual wrap. |
| Matched manual re-sign | Widening both the template's PLRS offer field and PLAY retained a submitted $86.24M bonus plus $29M carried into four $28.81M slots. Releasing the player moved $115.24M to next-season penalties exactly once and removed the $49.72M current charge. |
| Native CPU trade | The wide Love fixture carried $120.02M unpaid bonus. Green Bay's future penalty rose $22.64M to $142.66M and Cleveland received base salary only; both team payrolls reconciled. This did not test the next rollover. |
| Native unrestricted FA | Pending FAPL and SIOF held $90M, but a 13-bit PSTA queue recorded $8.08M and allocated the wrong $2.69M/year. Widening PLRS by itself did not fix that path. With the matching queue/layout the signed Jones deal retained $90M, added $30M per year to base, and raised Cleveland's current payroll by exactly $73.50M. |
| Stride changes and deleted rows | The native final-bit deletion flag is not padding. Moving only the row widths left a broken free chain despite clean CRCs. The corrected replay matched 485 original linked slots and their flags through 136 -> 140 -> 144-byte test layouts. Never copy an old migrated fixture into a new build. |
| Owner and billion-dollar display | Wide owner posting passed the measured 30-year income/shared revenue checks. Currency display independently formats >= $1B with two decimals; $2,132.21M becomes $2.13B while $999.99M stays in millions. Verified fixture: three-year $1.75B total, $900M bonus, $950M current player charge, and $2.45B league cap. The display change did not raise storage limits or alter accounting. |

Why this matters now
--------------------

The production guard checks the ten validated table bodies, not unrelated roster bytes. Keep the wide tables paired with the supported runtime. A legal-looking offer, passed checksum, or large-number label says nothing by itself about every transfer path, per-slot capacity, or persisted liabilities. The proven coherent annual single-player cap hit is bounded by $655.35M base plus $327.67M allocated bonus ($983.02M with these slots), even when the separate current-charge field can encode more.

Evidence and reproduction
-------------------------

Long Franchise Audit (Database/Research/Budgets/Long Franchise Audit.md) is the canonical detailed evidence for field widths, guard, and transaction paths. The two-run audit (Franchise/Budgets/Research/30-Year Audit/2026-12-18 Wide vs Baseline Follow-up.md) supplies historical career observations; owner runtime source (Franchise/Budgets/Source) and maintained unit tests (Franchise/Budgets/Tests) provide current code. The old save/template fixture writers were retired. Reproduce against a fresh matched, disposable checkpoint and verify offer, signed totals, decoded annual schedule and penalty ledger independently. No abandoned fixture is a supported install input.

Still unknown
-------------

Not every combined-build RFA, release, trade and rollover boundary has end-to-end coverage at late-year values. Existing narrow saves are not proven migratable. The owner-expense categories and residuals that the observed 30-year income pass did not settle still require matched source-stage accounting.
