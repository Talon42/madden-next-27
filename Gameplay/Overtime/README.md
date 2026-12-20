# Overtime

Regular-season-style overtime allows a first possession for each team, then sudden death after a tied reply, with a ten-minute clock cap. Modern AI recognizes a tying/winning field goal and goes for it when down four to eight and three points cannot save the game. This is not a postseason overtime rewrite.

In installed MaddenMods.ini, [Overtime] Enabled=0 restores stock overtime. ModernAI=0 keeps the extended possessions and clock but uses stock AI. Restart and start a new game after a change; saves made during overtime do not restore the custom tracker.

Example: keep Enabled=1 and change ModernAI from 1 to 0. In a new exhibition, after an opening overtime field goal the other team should still get the ball. Restore ModernAI=1 and restart to undo. One CPU play choice is not a policy test.

Overtime.cpp owns version-guarded in-memory hooks for clock (RVA 0x28810), period transition (0x1245C0) and playcalling (0x117810). OvertimeRules.h, PossessionRules.h and PlaycallingAI.h isolate decisions covered by the two named tests. See [evidence and limits](Research.md) and the [shared runtime build](../TECHNICAL.md).
