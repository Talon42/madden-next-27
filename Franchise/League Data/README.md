# League Data

Combines the 2026 [team names](Teams/Identity/README.md), [stadiums](../Stadiums/README.md), [Owner Mode markets](Franchise/Markets/README.md) and [coaches](../Coaches/README.md) without competing writes to the same archives.

Existing franchise saves keep the data they started with.

| Game file | Where the changes go |
| --- | --- |
| `data0/DB_TEAMS.dat` | Members 0–31: `TEAM` display branding and `COCH` active staff and records. |
| `data0/DB_TEMPLATES.dat` | Member 5: `TEAM`, `COCH`, `STAD` venue and seats, and `CITY` location, population, temperature and region. |
| `data0/StreamedData.db` | `TEAM`, `COCH`, Washington name keys in `CTLC`/`CTLG`, and `OWCI` Owner Mode climate and market values. |

**Edit and test:** Change the appropriate source CSV first. Run `compose_2026.py` and `stage_owner2026.py` against their exact pinned inputs, writing candidates into ignored `Local/`, never overwriting a live archive during staging. Check receipts and preserve unrelated roster, schedule and controller data. Verify Play Now names and a fresh franchise's Stadium Information, markets, coaching records and offseason. Keep one installer writer per archive.

[Build, field ownership and rollback](TECHNICAL.md)
