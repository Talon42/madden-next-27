# Controller Config 1 and Xbox prompts

The approved Xbox layout is the default Config 1 on the supported Madden NFL 2005 Patch 6 build. There is no Custom.1 requirement and no dependency on reWASD. Xidi supplies one virtual DirectInput controller to Madden from XInput. This is game-local, not a Windows driver install.

## Behavior and source

- Button order is A, B, X, Y, LB, RB, View, Menu, LS, RS. The virtual left stick is squared at 100% via Xidi. This eliminated the reproduced slowdown when changing direction on the verified setup. LT and RT are not mapped to new digital buttons; no new trigger or right-stick actions are promised.
- Play Call shows A to select the play under the applied mapping. Confirmed in Practice with the approved layout; not a claim of coverage across every controller or game mode. Gray sprite and artwork changes are documented separately under Artwork/Controller.

## Launcher and staging

Installer_Source owns the supported launcher. Controller Config/Display Runtime
is included by the shared display/runtime build; it does not produce an
independent controller DLL. The font and texture patches are owned here.

From the Madden Mods root, prepare required payloads from three known inputs:

    & ".\Controller Config\Stage-ControllerMods.ps1" -BaselineGame "<stock Patch 6>" -ApprovedGame "<approved test snapshot>" -XidiZip "<Xidi v5 ZIP>"

The stage supplies Controller Config/Build Inputs/Legacy Catalog for the pinned historical manifest. The current installer uses its own composed catalog. Version and hash checks
are intentional; never bypass them. Tools/Make-PlayCallLabels.py edits EVTX
prompts, Tools/Make-NativeMenuFonts.py narrows font changes to owned entries,
and Tools/Make-CoinTossFont.py adds the player alias. The tools are called
by Stage-ControllerMods.ps1; Make-PlayCallLabels.py is also imported by
Installer_Source/Stage-DatabasePayload.py. The shared runtime build consumes
Display Runtime/PlayCallCacheTests.cpp as a focused regression test.
See Controller Config/Artwork Packaging.md for draw rules and verification.

## Xidi provenance and packaging

Use the Win32 DInput8 wrapper and core library from [Xidi v5.0.0](https://github.com/samuelgr/Xidi/releases/tag/v5.0.0), not the x64 files or HookModule variant. Preserve the upstream license and bundled third-party notices in ThirdParty/Xidi with redistributions. Runtime binaries are installer assets in ignored local storage, not source-control inputs.

| File | Verified SHA-256 |
| --- | --- |
| Win32/dinput8.dll | 7F2A1C7616515153D899B726C8ECF72D5FA81C27A9D14B5C394CDD2E09F325C5 |
| Win32/Xidi.32.dll | 771C991CFBF7D02DC58EB1A83CA39A68B1A029446CFEF1F8875150DE6ACA38A8 |
| Xidi.ini | A2B56F846DC70BFB150B1EF18C4206691BF8FBE0EC895FD690A8FF8307C467BD |
| Verified test Play.exe | 2E90E756E52A29822E77EDFD541EBD9EEF502E7598708AC008AF6D44A223E9E0 |

Launch MaddenNext27.exe as usual. Xidi handles the virtual buttons and stick correction; EVTX and PASSICON show the physical labels. The production launcher does not read or write the game process memory. The Launcher folder is historical; do not build or package its files.
