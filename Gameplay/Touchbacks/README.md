# Kickoff touchbacks

Puts the ball at the receiving team's 35 on an eligible regular kickoff touchback. Punt touchbacks stay at the 20. The rule does not move the tee or change the alignment.

- **What ships:** part of [Gameplay.dll](../README.md).
- **Exact change:** in the running US Patch 6 `mainapp.exe`, the rule hooks the down resolver at RVA `0x32D60` after checking its bytes and the caller at `0x33457`. The incoming flags must match `(flags & 0x1C0) == 0x140`. It updates the four-byte field at down result offset `+0x08`, changing the coordinate magnitude from `0x41F00000` to `0x41700000` and preserving the direction bit. No on-disk bytes or tables change. [Hook](KickoffTouchback.cpp) · [Rule](TouchbackRule.h).
- **To change it:** set `TouchbackYardLine=20` or `35` under `[Kickoff]` in `Gameplay.ini`, restart, and test both a kickoff touchback and a punt touchback.

[Technical notes](TECHNICAL.md).
