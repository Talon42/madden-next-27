# Franchise budgets and contracts

> For live table edits and installer staging, use the [raw Database CSVs](../../Database/README.md). The older converters and staging commands below are research and migration tools, not a second production writer.

Owner cash and the league salary cap are separate. Template edits affect new franchises, not tables already embedded in existing saves.

## Release status

| Status | What is included |
| --- | --- |
| Built installer **1.2.5.0** (Franchise 2026) | $301.2M opening cap, **8%** annual cap and salary growth, paired wide-finance runtime and template, and the one-time ~70% CPI adjustment to selected owner prices. The price pass includes upgrade purchase/upkeep, base maintenance, team/city/stadium price rows and fixed local TV values. It does not change the owner's $50,000 accounting unit or establish a recurring rate for every expense. |
| Built installer **1.2.6.0** (offline package verified; live acceptance pending) | **6%** cap and salary growth in all 30 SAYR rows; $301.2M opening cap, $90M global offer ceiling, frozen native 170-band SADP curves in both copies, 2026 experience minimums ($885K rookie floor), widened fields and verified owner prices retained. Unified Gameplay runtime restores owner-finance guard compatibility after roster edits. |
| Test only, **not staged** | [Veteran Balance V1 and QB curve](Veteran%20Balance%20V1.md) experimental runtime hooks and earlier variants; the approved frozen native SADP tables are in 1.2.6.0. Keep experiments and saves out of release inputs. |

Verify the package through the [current Database staging workflow](../../Database/README.md) and [installer guide](../../Installer_Source/TECHNICAL.md), not historical catalog scripts. Treat the wide template and matching Gameplay runtime as a pair.

## Where the changes go

| System | Exact target and values |
|---|---|
| League cap, floors, and tenders | `data0/DB_TEMPLATES.dat` members **3** and **6**: `SLRI.SCAD` is raw dollars (**32 bits**); the 2026 target is **$301.2M**. `SLRI.RFA1–RFA4` and `SAYP.SMID` (19 `PYRP` grades) use dollars. |
| Annual growth | Template member **9**, `SAYR`, has **30** season-indexed rows. Installer 1.2.6.0 sets `SCIP` (cap) and `SLIP` (salary) to **6%**. The opening cap is unchanged. Prior 8% audit saves keep their original growth tables. |
| Player demands | Template members **3** and **6** contain `SADP`. Signed-offer limits and generated demands are separate: `SLRI.SMAD` controls the global ceiling; `SADP.SIDO` and `SBID` contribute base/bonus asks. See [Demand Pilot](../../Database/Research/Budgets/Demand%20Pilot.md). |
| Team payroll and owner finances | `TEAM.TMSA` is **19 bits**, in **$10,000** units, like `PLAY.PCSA` and `TEAM.TCP0/TCP1`. Reconcile current charges and penalties without adding `TCP0` twice. Owner ledger amounts use **$50,000** units where verified; the price/upgrade catalogs are in `StreamedData.db`. |

## Evidence and open checks

- **Opening payroll:** [Cap sweep](../../Database/Research/Budgets/Stock%20Roster%20Cap.md) and [league reconciliation](../../Database/Research/Budgets/League%20Cap%20Reconciliation.md). Reconcile player charges plus current penalties on new builds rather than relying on cached labels alone.
- **Shipped widths verified in the packaged template:** PLAY.PTSA 18 bits; PLAY.PCSA and PSBO 17 bits (all $10,000 units); OWMI.OWRI and OTIS.OWIS/OWES 17 bits ($50,000 units). The early 14-bit experiments are [historical](Binary%20Research/README.md), not the template to package or use for current saves.
- **Career evidence:** [Wide vs. baseline 30-year audit](Research/30-Year%20Audit/2026-12-18%20Wide%20vs%20Baseline%20Follow-up.md). The observed 8% wide run is not proof of every possible transaction or of a 6% career with retuned demands. At 6%, the modeled 2055 cap is about $1.632B. Verify the actual tuned economy separately.
- **Deferred salary work:** Veteran demands and contract balance are frozen while ratings are evaluated; do not stage the experimental QB curve. If salary tuning resumes, compare matched careers against the active cap growth. Rookie wage scale, other deal mechanics, and automatic migration of old saves are not claimed as shipped. Verify any future owner repricing against posted charges and not just menu quotes.

[Research index](../../Database/Research/Budgets/Research%20Notes.md) · [Field inventory](Inventory/README.md) · [Contract mechanics](../../Database/Research/Budgets/Negotiations.md)
