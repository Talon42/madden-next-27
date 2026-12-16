# Financial database inventory

Read-only evidence for where the franchise finance values originate. The [research notes](Research%20Notes.md) explain the table joins and how to reproduce the checks.

- [Sources](Sources.csv), [Tables](Tables.csv), and [Fields](Fields.csv) identify the baseline, zero-based archive member, packed field type, bit offset, width, and observed range. Compare only like schemas.
- The main rules are in `DB_TEMPLATES.dat` members **3/6** (`SLRI`, `SAYP`, `SADP`) and **9** (`SAYR`). Save `TEAM.TMSA` is current payroll including `TCP0` when reconciled; `TCP1` is next year's penalty.
- `StreamedData.db` provides owner price and upgrade catalogs: `OWSP.OWGA` by stadium, `OWCP.OWGA` by city, `OSUI.STUC/STUM` for cost and signed maintenance adjustment. Match team and stadium IDs before interpreting an owner record. Do not use player payroll's $10,000 multiplier for owner accounting.
- From `Franchise/Budgets`, run `python -B inventory.py` with the sources listed above to refresh its CSV reports. It checks DB v8 headers, directory, and table CRCs. It does not modify source databases or saves.

See [budget staging instructions](../README.md) or the [verification results](Checks.csv).
