# Overtime

Gives both teams a chance to possess the ball in regular-season-style overtime, restores sudden death after a tied exchange, and caps the clock at 10 minutes. The AI can take a winning or tying field goal, but goes for it when trailing by four to eight. This is not a postseason overtime replacement.

- **What ships:** part of [Gameplay.dll](../README.md), controlled by `[Overtime]` in `Gameplay.ini`.
- **Exact change:** hooks the running US Patch 6 `mainapp.exe` at RVAs `0x28810` (clock), `0x1245C0` (advance) and, for modern AI, `0x117810` (playcalling). The original byte signatures are `clockBytes`, `advanceBytes` and `builder` in [Overtime.cpp](Overtime.cpp). These are in-memory hooks, not file offsets. No roster or schedule table changes.
- **To adjust:** set `Enabled=0` for stock overtime, or `ModernAI=0` to keep the new overtime rules with stock AI. Restart before testing. Use a fresh game; resuming a save made in overtime is not supported by this module.

See [research and tested scenarios](Research.md) for edge cases, including Ask Madden.
