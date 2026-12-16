# Team identity

Updates the four legacy display names: Las Vegas Raiders, Los Angeles Chargers, Los Angeles Rams and Washington Commanders. Team IDs, legacy abbreviations and schedule joins stay intact; this is not a new logo, stadium or commentary pack.

Existing saves can still contain older names.

**Game data:** `TEAM.TLNA` and `TEAM.TDNA` in `data0/DB_TEAMS.dat` members 0–31, `data0/DB_TEMPLATES.dat` member 5 and `data0/StreamedData.db`; Washington also updates `TEAM.TMNC` and the exact `CTLC.TDNA`/`CTLG.CTDN` lookup strings in StreamedData. Lookup resource IDs and historical teams stay unchanged.

**Edit and test:** Change [teams-2026.csv](teams-2026.csv), stage via League Data and keep candidates and backups in its ignored `Local/`. Check Play Now team select and a fresh franchise, particularly that both LA clubs still display and identify separately. Verify schedule joins before installer packaging.

[Source and integration details](TECHNICAL.md)
