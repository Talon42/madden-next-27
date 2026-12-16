# Owner Mode markets

Updates the 2026 franchise's market population, growth, average household income and climate display. A team's market and stadium municipality can differ.

NOAA weather figures are for the Owner Mode display, not on-field weather. Madden shows mean household income; the source also keeps the median for reference.

**Game data:** `data0/DB_TEMPLATES.dat` member 5 `CITY` holds `CYNM`, `CYST`, `CYAJ`, `CYAS`, the Rams' `CTIZ`, and Owner Mode `CPOP`/`CREG`. `data0/StreamedData.db` `OWCI` holds `CASH`/`CASO` and `CADH`/`CADO` (September and December high/low), `CGPT` (growth), `CAVI` (income), and `CWTY` (weather label).

**Edit and test:** Edit `market_sources.csv` and regenerate the datasets with `refresh.py` and `refresh_owner_markets.py`; stage through [League Data](../../README.md). Keep candidates and backups in its ignored `Local/`. Check the Owner Mode market screen in a fresh franchise, including Los Angeles, New York and one cold-weather city.

[Market method](Owner%20Markets%20Method.md) · [Source details](TECHNICAL.md)
