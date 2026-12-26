# Overtime

Regular-season-style overtime allows a first possession for each team, then sudden death after a tied reply, with a ten-minute clock cap. Modern AI recognizes a tying/winning field goal and goes for it when down four to eight and three points cannot save the game. This is not a postseason overtime rewrite.

The modern rule is compiled into the runtime. Change Runtime/Configuration.cpp and rebuild for a controlled test; no installed gameplay INI is required.

Overtime.cpp owns version-guarded in-memory hooks for clock (RVA 0x28810), period transition (0x1245C0) and playcalling (0x117810). OvertimeRules.h, PossessionRules.h and PlaycallingAI.h isolate decisions covered by the two named tests. See [evidence and limits](Research.md) and the [shared runtime build](../TECHNICAL.md).
