# In State Teams logos

> Prototype chronology, not installer instructions. See the [feature guide](../README.md) for the shipped bundle and remaining limits.

The prototype reads the selected state and native count in the relocation picker, then draws a row of installed EA thumbnails when the relocation map is drawn and the count agrees. Zero teams or an unknown state fall back to the existing number. The list is prepared from OwnerMode.fra; for another league with relocated clubs, regenerate the local strips from that save. The prototype does not yet query the live club identities.

The opt-in OwnerStateLogos.poc file lives next to the test executable. The runtime checks the stock call bytes at RVA 0x279A72 before intercepting the relocation count. The native count is left intact, and the render code is gated by the relocation map clip. The display wrapper shares the render entry point, but this feature's source and research live here.

Generate the strips with build_state_logo_strips.py, passing the game folder, save, and a new output path. Require all 32 stock club IDs and confirm Nevada has the Raiders and California the Chargers, Rams, and 49ers for this reference. The temporary strips and DLL are only local build assets.

For the live check, open OwnerMode → Stadium → Relocate → Select Location → Other. Compare Nevada, California, and a state without an NFL club, then close the picker and check ordinary menus. No relocation should be submitted. Close Madden to roll back the DLL from the prototype backup and remove the local opt-in file.

## Transparent logo and City Information experiment

V2 removes edge-connected white pixels from the installed thumbnails, keeps white logo interiors, and alpha-blends the strip over the game background. It substitutes the matched count text on both screens and leaves zero or unmatched states as numbers. City Information uses its own count/format callbacks; verify that it redraws continuously during a live menu visit. This is still opt-in, uses the reference save membership map, and is not staged.

## Metro Area in City Information

Only Owner Mode City Information (UIS_GRP_ALL.dat group 22 scene 19, string 48) uses the Metro Area label. Twelve teams start in a different venue municipality from the principal city of their metro. The display-only substitution matches the live team, stadium, city key and original city/state text. Other reports, the relocation picker, stadium location, weather and franchise data use the originals. An unmatched site, including a club that moved away, displays its current venue city/state. Compare the market geography in Database/Research/Markets/Owner Markets Method.md with Census Vintage 2025 place and metro estimates.

The patched native calls are at Patch 6 RVAs 0x145B25, 0x145B74 and 0x145CBC, all exact-target verified before activation. Only the last copy substitutes a display string. Table and UI-archive preflight verified all twelve starting links and that just the City Information scene changed relative to the previous UI build. In-game validation: open the Jets or Giants in City Information, check the separate Stadium Information location, then verify a relocated club after save and reload. Do not relocate a production save just to check this.

## Intermittent fallback trace and release staging

The live failure returned native error 17 while fetching the selected team and error 23 during the following stadium lookup, which then read the FogStadium sentinel (SGID 127). The approved candidate retries only that failed Stadium Information selection. It declares a temporary native TEAM cursor using the same TORD order, fetches the same visible row, then releases its cursor. No persistent table, franchise save or relocation rule is changed. The next game run confirmed the repair initialized; a natural recovery was not observed in that run.

The approved candidate is in the default installer catalog. Full and Owner Mode-only plans resolved; the planner rejected a synthetic competing UI writer and a changed logo payload. The documented integration test is still a local installer test before any release approval, not a published build.


## Installer consolidation (1.2.4.0)

The four retail-install Owner Mode POC files are now one 377,324-byte MaddenMods.NEXT data bundle. Its OUIM section preserves every original logo byte. The existing display DLL reads it; the Owner Mode UI archive delta, signing rules, saves and Gameplay.dll did not change. There were no .installed mod payloads in the staging catalog. Existing Gameplay module markers and the installer receipt are separate and were left alone.

Native cross-language tests verified the packaged logo data and rejection of corrupted, truncated, oversized-section and duplicate-tag inputs. Vanilla Portable, Core Only, Full and Owner Mode Custom plans passed; the embedded installer catalog and assets verified. No in-game run or GitHub release was performed. The old loose marker assets were removed from active staging; one copy and the prior manifests/DLL are retained locally for rollback.
