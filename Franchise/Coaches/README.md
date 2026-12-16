# Coaches

Updates the 2026 opening-week coaching staffs and head-coach career records through 2025. Existing saves and free-agent coaches are not converted.

Tampa Bay's stock defensive coordinator slot stays as a fallback. Salaries, likenesses, IDs, and playbooks are unchanged.

**Game data:** `COCH` in `data0/DB_TEAMS.dat` members 0–31, `data0/DB_TEMPLATES.dat` member 5, and `data0/StreamedData.db`. The name, age and years remaining are `CLNA`, `CAGE` and `CCLN`. Regular-season W/L/T use `CCWI`/`CCLO`/`CCTI`; playoff W/L use `CCPW`/`CCPL`. The game computes percentages.

**Edit and test:** Edit the [staff CSV](2026-week1-coaches.csv), [contract audit](2026-head-coach-contract-audit.csv), or [records CSV](2026-head-coach-records.csv) with sources. Keep one year when the term is unknown. Run the League Data stage; its ignored `Local/` holds candidates and backups. In a new franchise, check a head coach's name, age, term and record, then sim through the offseason coaching screens.

[Sources and technical details](TECHNICAL.md)
