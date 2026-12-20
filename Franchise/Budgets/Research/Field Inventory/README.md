Finance field inventory
=======================

What we investigated and found
------------------------------

This is a source and join map for the historical stock-scale MaddenNext27 build and three SalaryTest snapshots (not a current archive dump). The scan checked 2,506 tables in 248 databases. An editor label or observed match is not proof of which value the executable enforces.

| Area | Verified observations |
| --- | --- |
| League settings | Template members 3 and 6 contain SLRI (cap dollars and global ceiling), SAYP (19 experience floors in dollars), and SADP (170 group-band rows). Member 9 SAYR has 30 independent cap and salary growth rows. |
| Player and team payroll | PLAY.PCSA and TEAM.TMSA/TCP0/TCP1 use $10,000 units. SalaryTest's opening TMSA cache was stale for all clubs but reconciled in both later checkpoints. |
| Owner prices | All 704 opening prices matched. Join template team ID to save TEAM.TOID first. All 192 seating matches use stadium SGID + category OWGT (OWSP); the remaining 512 use city CYID + category OWGT (OWCP). Do not join raw team IDs across both contexts. |
| Maintenance and upgrades | Per stadium, OWSM.OWEM + OSUI.STUM predicts 32/32 opening, 32/32 offseason and 31/32 Year 2 records. NYJ stadium 16 stored 170 vs predicted 180. Solar/passive ventilation/rainwater adjustments decode as signed -20/-12/-28. All 17 measured offseason purchase costs match OSUI.STUC against OWTI.OWEU. |
| TV and venue deals | Year 2 TV amount/term examples: CIN 80/1, DEN 82/3, BAL 104/3. All three matched OTVI. Stadium naming rows matched 8/8 offseason and 11/11 Year 2 deals. |
| Shared revenue and tag leads | In the old snapshots, OWRI 1,610 and 1,899 are consistent with 20% of the $80.5M and $94.99M caps in $50,000 units. The offseason held earlier revenue despite a newer cap. In 51 group observations SFAT matched the truncated top-five current cap-charge average; QB raw sample 865, 865, 853, 853, 853 gave 857. |

Why it matters and what remains unknown
---------------------------------------

Use the correct join before changing prices; cross-check opening template values against posted native transactions and cash. A ledger name, zero field or native table match does not say how fees, debt, advertising or a tag offer are actually enforced. Construction and relocation joins and unusual maintenance postings remain leads, not established formulas. The full owner evidence and dollar/units distinctions are in Owner Accounting (Database/Research/Budgets/OwnerAccounting.md). Active wide storage and public release behavior are separate from these early inventory extracts.

Evidence and reproduction
-------------------------

Sources (Sources.csv), Tables (Tables.csv), Fields (Fields.csv), and Checks (Checks.csv) record the input inventories, zero-based archive member, row schemas, bit widths and sample checks. Clubs (Clubs.csv), Markets (Markets.csv), Prices (Prices.csv), UpgradeCosts (UpgradeCosts.csv), TV (TV.csv), and TagBasis (TagBasis.csv) are compact validated extracts. Offsets are bits from record start; raw observed numeric ranges are bit patterns (signed or float decoding may be separate).

The exact old source package is no longer kept as a repeatable workflow, so the fixed-source scripts were retired. For current finance checks, read the database dictionary (Database/_TableDictionary.md) and use the maintained read-only tools (Franchise/Budgets/Tools/README.md) against known saves or a verified template. Do not regenerate the historical CSVs from a different build and call them the same test.
