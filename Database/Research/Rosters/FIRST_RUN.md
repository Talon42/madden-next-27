# 2026 Rosters · first run 0.1.0

> Archived standalone roster prototype, not the current default-roster staging path. Use the [Database guide](../../README.md) and [roster guide](../../../Rosters/README.md).

The staged mod is [Local/Catalog/Rosters](../../../Rosters/Local/Catalog/Rosters). Use Local/Catalog as the catalog root and rosters.2026 as the Standard mod ID. This isolated catalog keeps the experimental archive replacement out of the production Full bundle. The two hash-pinned assets are in Local/Assets under that staged folder. They replace data0/DB_TEMPLATES.dat and data0/DB_TEAMS.dat together on a disposable US Patch 6 baseline. Test with stock roster loading and a new franchise. Rebuild the vanilla copy to roll back.

## Dots integration

Controller Config 1.1.1 also owns DB_TEMPLATES.dat. The standalone manifest declares a conflict. For the controller build, use [the merged templates](../../../Rosters/Local/ControllerCombined/DB_TEMPLATES.dat) with DB_TEAMS.dat from the standalone package. The merged file starts from the verified controller hash 37efb84feef0953bd2d259069bb9b3a96fa25ccc18921b795dd6070630b45aea. Output SHA-256 is d6352856559628cd9cf61de80bd141ac790f6164c5df62c31e940a54bf2a7d59. Give the combined file one installer owner. If integrating the schedule, compose its changes too. The roster edits zero-based template members 1, 2, 5 and 9. Schedule changes in member 3 require separate integration.

Run python build_roster.py from Rosters with the local converted data and licensed PC baseline described in README.md. The optional controller output requires the verified controller archive at the installed game path. Sources include the locally supplied Madden 27 RL5 file, stock PC archives, matched ratings, bios and body trials. Keep all generated and licensed files local.

## Scope and remaining checks

* 1,932 club players and 300 free agents. Preserve all 2,009 reused PSXP values. Expansion slots use zero. [Portrait lookup](../../../Rosters/Local/M27/portrait_slots.csv) includes source IDs, actual stored names and previous slot occupants. [Converted rows](../../../Rosters/Local/M27/converted_PLAY.csv) expose every field.
* Legacy team identities, coaches, uniforms and special teams such as AFC/NFC squads remain from stock. Normal NFL depth charts retain stock slot counts and prefer modern primary-position ranks, then approximate by position and Overall. Specialist roles need review. Free agents use depth index zero. All players start healthy, including source IR players. Old player career and season stats and PICO entries are cleared.
* First-pass contracts, college codes and several accessories inherit stock position/Overall templates. Salary cap balance needs testing. Commentary uses 999. Long names are shortened. Face, skin, hair and equipment are approximate. Face IDs come from stock pairs with the corresponding estimated skin code. Visors, mouthpieces, neck rolls and eye paint use modern equipment names. Verify in Create-a-Player.
* Template capacities are 75 players and 22 injury slots per team, doubled in member 1. Runtime limits are unverified. Check Arizona (67 players), free agency, depth charts, exhibition loading and new franchise creation, AI cuts, simulation and save/reload. Check Kansas City QB Patrick Mahomes, PGID 1425, PSXP 424. This build has passed archive readback and standalone installer planning. Gameplay acceptance is pending.
