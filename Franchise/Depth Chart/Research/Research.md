Depth refresh native findings
=============================

Question: can the CPU rearrange appropriate depth slots without overwriting a human's manually selected lineup?

In the Bears control, the manual Reorder action changed five chart slots and eleven TEAM ratings but no PLAY rows. OVR/OFF/DEF went from 70/70/76 to 89/90/87. A later Titans checkpoint changed team ratings together with roster membership and three slots, so it does not isolate the trigger. Coach ownership CFUC and Reorder setting CFRR are distinct fields; user-controlled does not necessarily mean manual depth. A CPU delegation check must inspect both.

The production hook uses verified native Play/Sim routes, snapshots relevant inputs and constrains its transaction to planned records. The same-week cache keys both week context and inputs, not merely a save display label. Native chart order is not a standalone PIMP argument: importance uses the actual roster and positional OVR context. See Database/Research/Rosters/Durability/README.md and Franchise/Depth Chart/Technical Guide.md.

Verification: favor a matched User/CPU control, repeat Play and Sim, and save/reload without making an unrelated change. Distinguish a visible team overall from the native simulation grade and from whether a starter is available. Tests/ verifies the bounded transaction and cache offline. A raw probe or partial DLL is not part of the current build.
