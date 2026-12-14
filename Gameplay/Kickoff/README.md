# Kickoffs from the 35-yard line

Status: packaged for installer 1.1.9.0. The working test build was gameplay-verified; fresh-install gameplay is a separate manual check.

Change only the default spot for standard kickoffs from the kicking team's 30 to its 35 in US Madden NFL 2005 Patch 6. Protect opposing field-direction symmetry, penalty-adjusted kickoffs, safety kicks, touchbacks, and ordinary line-of-scrimmage placement. Do not change modern alignment rules, formations, or kick power.

The author of the [Madden 08 Upgrade reports an executable change](https://footballidiot.com/forum/viewtopic.php?p=156194&sid=d1b7b0778ea1973e7781b10b467d10bd) for that release. This is a precedent, not a portable offset. The Madden 05 archive inventory does not establish where the default is set; the on-disk game code cannot supply usable gameplay references directly. Scope any live inspection to the running test copy and its gameplay image. Keep all captured game bytes and tools in ignored Local storage.

Acceptance: compare tee and units against the painted line on a regular kickoff, then verify the other team, an after-score kickoff, an onside selection, a safety free kick, a penalty-adjusted kickoff, and a touchback. Add a versioned manifest only after confirming the rule and installer integration.

## Patch 6 live inspection (2026-12-14)

- Opening kickoff was paused with ?Ball On 30?; after the kick, the first offensive spot was 23. Both snapshots were acquired without writes to Madden. The capture process was stopped, and no mod was installed.
- The game uses a center-relative longitudinal float. Runtime RVA 0x433C0 initializes it to -20.0, adds a separately stored offset via RVA 0x4BE90, then hands the pair to the shared spot setter at RVA 0x129500. A separately selected neighboring routine at RVA 0x43420 initializes -30.0 without calling the same adjustment helper. This is consistent with distinct default kickoff and safety paths; confirm the caller branch before treating the second routine as proven.
- Two other -20.0 initializers at RVAs 0x5C71B and 0x5CF64 feed the same setter in game-state setup branches. Their runtime roles are not proven; do not include these indiscriminately. The two nearby integer-30 writes at RVAs 0x5A25F/0x5A633 target a frame countdown, not the ball.
- Next: read current and previous coordinate pairs near the pointer at RVA 0x510A20, and the setup state near RVA 0x4F7DF4, on an opening kickoff and ordinary scrimmage. Confirm the actual default branch before testing a narrowly version-guarded -20.0 to -15.0 change. Leave the displacement, distinct safety routine and other uses of the shared spot setter untouched.

## Live trial and touchbacks (2026-12-14)

- Verified the opening kickoff at 35 in the working test build. In the same running process, setting KickoffTrial.ini back to 30 and entering a new Play Now game produced the stock 30. Restored the trial setting to 35. No mainapp.exe or installer changes.
- A kickoff touchback on the stock rules put the ball at the receiving 20. The focused read-only capture found -30.0 in the current longitudinal field and first down set.
- The experimental 35-yard touchback DLL checks the standard 30/35 tee, down zero, a first-down touchback result, and the original 20-yard placement before changing the result. It intentionally does not cover penalty-moved tees yet; verify normal kickoffs, punts and turnovers separately before release.
- The Madden 08 community encountered a regression where a shared touchback edit also changed punts and interception touchbacks: https://www.footballidiot.com/forum/viewtopic.php?start=220&t=16466

## What a gameplay branch looks like

These are paths through the compiled game, not Git branches or editable playbook scripts. A disassembler shows instructions such as ?compare,? ?jump if equal,? and ?store this value.? A decompiler can make them look more like C, but the names and labels are reconstructed, not EA's source.

In plain English, the test rules are:

- **Before the kick:** Standard kickoff? Start at the usual tee spot plus any adjustment. The trial changes the usual spot to 35 and keeps the adjustment.
- **After the kick:** Did a regular kickoff from the 30 or 35 result in a touchback that would give the receiving team its first down at the 20? The trial moves that result to its 35. Otherwise leave the result alone. Jacob verified that regular kickoff touchbacks moved to 35 and a punt touchback stayed at 20.
- **Live settings:** The current module reads Gameplay.ini, which uses YardLine for the tee and TouchbackYardLine for the receiving spot. A setting change applies on the next relevant play, not retroactively.

## Direct EXE check

The verified runtime kickoff setter, touchback resolver and its caller each have no matching instruction sequence in the on-disk Patch 6 executable. Their corresponding on-disk positions do not match either. No direct EXE edit was made. The display/controller DLL was restored to its pre-gameplay-trial version, and the temporary DLL and settings remain in Local for reference. That earlier trial was superseded by the separate Gameplay.dll loaded by Native Display. The release uses startup-only settings.
