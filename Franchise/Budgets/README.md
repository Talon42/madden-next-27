# Franchise budgets and contracts

> For live table edits and installer staging, use the [raw Database CSVs](../../Database/README.md). The older converters and staging commands below are research and migration tools, not a second production writer.

Separates league cap and salary rules from owner cash, and keeps experimental changes out of the installer. Start with the [staging guide](../../Database/Research/Budgets/STAGING.md) and its pinned inputs. Use a new test franchise to verify template changes; existing saves retain their own tables.

## Where the changes go

| System | Exact target and values |
|---|---|
| League cap, floors, and tenders | `data0/DB_TEMPLATES.dat` members **3** and **6**: `SLRI.SCAD` is raw dollars (**32 bits**); the 2026 target is **$301.2M**. `SLRI.RFA1–RFA4` and `SAYP.SMID` (19 `PYRP` grades) use dollars. |
| Annual growth | Template member **9**, `SAYR`, has **30** season-indexed rows. The 2026 settings use `SCIP` (cap) and `SLIP` (salary) to **8%** |
| Player demands | Template members **3** and **6** contain `SADP`. Signed-offer limits and generated demands are separate: `SLRI.SMAD` controls the global ceiling; `SADP.SIDO` and `SBID` contribute base/bonus asks. See [Demand Pilot](../../Database/Research/Budgets/Demand%20Pilot.md). |
| Team payroll and owner finances | `TEAM.TMSA` is **19 bits**, in **$10,000** units, like `PLAY.PCSA` and `TEAM.TCP0/TCP1`. Reconcile current charges and penalties without adding `TCP0` twice. Owner ledger amounts use **$50,000** units where verified; the price/upgrade catalogs are in `StreamedData.db`. |

## Safety and verification

- The [opening roster cap workflow](../../Database/Research/Budgets/Stock%20Roster%20Cap.md) balances all 32 clubs without seeding dead money. A controlled signing or release plus save/reload is a better check than the cached opening payroll label alone.
- Stock contract fields: `PLAY.PTSA` 16 bits ($655.35M max), `PLAY.PCSA` 14 ($163.83M), and `PLAY.PSBO` 13 ($81.91M). The experimental member-3 widened bonus changes `PLAY.PSBO` at bit 746 and `PLRS.PSBO` at bit 46 to 14 bits, relocating neighbors. Keep the experimental format separate from normal saves. **Do not package it or load a wide-format test save with the normal template.** See [binary research](Binary%20Research/README.md) for the raw layout experiments.
- Build through the existing Schedule archive composer when the same files are affected. Compare checksums, test a fresh opening franchise and at least one rollover, then restore the pinned archive pair if the test fails.

See [financial database inventory](Inventory/README.md), [technical plan](../../Database/Research/Budgets/Technical%20Implementation%20Plan.md), and [historical research](../../Database/Research/Budgets/Research%20Notes.md).
