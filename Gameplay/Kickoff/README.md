# Kickoff tee

Moves a standard kickoff from the kicking team's 30 to its 35. It doesn't change kick power, formations, safety kicks, or the receiving spot after a touchback.

- **What ships:** part of [Gameplay.dll](../README.md); there is no separate kickoff installer file.
- **Exact change:** `mainapp.exe` **in memory**, US Patch 6, RVA `0x433D5`: one byte changes from `A0` to `70`. The full four-byte value changes from `00 00 A0 C1` (−20.0) to `00 00 70 C1` (−15.0), measured from midfield. No on-disk file bytes or database tables are changed. [Source](KickoffTee.cpp).
- **To change it:** set `YardLine=30` or `YardLine=35` under `[Kickoff]` in `Gameplay.ini`, restart, and check the tee at opening kickoff.

[Technical notes and original tests](TECHNICAL.md).
