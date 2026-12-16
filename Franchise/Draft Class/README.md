# Franchise Draft Class Research

Madden generates draft prospects. This folder audits the stock class and ratings; it does not install a custom draft class or alter saves.

**Scope:** Read-only. In data0/DB_TEMPLATES.dat, franchise member 3 contains DRPK (picks) and DRPL (prospects); member 9 contains DRPS (position parameters). Use TGID 1015 to identify the prospect rows in PLAY. The PLAY and DRPL overall ratings are different; preserve both.

**Verify:** Run python audit_draft.py Local/A.fra Local/B.fra on local DB v8 saves at equivalent stages. Compare against [stock rating evidence](Stock.md) and the [technical notes](TECHNICAL.md).
