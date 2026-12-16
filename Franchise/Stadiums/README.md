# Stadiums

Updates home stadium names, opening-season ages and seating for all 32 teams plus five existing alternate records. Jacksonville uses the normal EverBank Stadium capacity of 67,838. Models, roof/surface behavior, and venue IDs remain unchanged.

**Game data:** `data0/DB_TEMPLATES.dat` member 5, `STAD`: `SNAM` name, `SCAP` capacity, `SYRO` age, `TMNA` Washington nickname, and seat buckets `SCUE`, `SCLL`, `SCML`, `SCUL`, `SCCS`. Existing luxury-box allocation and stadium-to-team IDs are preserved.

**Edit and test:** Edit [stadiums-2026.csv](stadiums-2026.csv). Headers name the Madden field or say reference only. Keep the headers as-is, then stage via [League Data](../League%20Data/README.md). Candidates and rollback copies belong in its ignored `Local/`. Use a new franchise and verify Owner Mode → Stadium Information; check location, name, capacity and age together. Do not edit the FogStadium placeholder or use a saved franchise as proof of new-franchise seeding.

[Sources and technical details](TECHNICAL.md) · [Owner Mode test history](Owner%20Mode%20Audit.md)
