# Gameplay runtime

## Current shared runtime (installer 1.2.7.0)

Build the complete release with the contributor-guide profile including `-CombinedDisplayTrial`. Its verified output is `Gameplay/Local/CombinedDisplayTrial/MaddenMods.dll`; pin it in `Database/Local/ReleaseRuntime/MaddenMods.dll` with finance-release schema 3. The launcher validates the installed receipt, starts the game with that DLL, and the runtime delegates graphics factory calls to Windows-selected Direct3D9. The installer leaves the D3D9 filename free for ReShade. Display owns the DLL; the gameplay selection supplies `MaddenMods.ini` and the composed feature bundle. Existing graphics settings remain in `MaddenDisplay.ini`. Without gameplay config, display-only selections do not activate gameplay rules. The no-ReShade candidate passed at 2560x1440 with all 12 modules active. Fresh-install and ReShade acceptance are pending.

The older split-DLL method below is historical, not current staging guidance.

Gameplay rules live here instead of in the graphics DLL. Native Display looks for Gameplay.dll beside mainapp.exe using an absolute path and calls the versioned MaddenGameplayTickV1 entry point outside DllMain. The module is optional; it rejects unknown executable hashes and checks the expected live code for each rule. The executable file is not changed.

## Build and stage

Run Build-Test.ps1 on Windows after the Native Display build has provided its pinned x86 Detours dependency. It compiles the development DLLs into Local/RuntimeTest, checks the gameplay export, and runs rule and startup-log tests without starting Madden. Local/SplitTest is the historical 1.1.9.0 release input; development builds do not overwrite it or any pinned installer payload. Detours 4.0.1 is statically linked; the Native Display mod ships its MIT license. Keep generated binaries and game captures in ignored Local folders.

Installer 1.1.9.0 used the two DLLs from the original gameplay test. Installer 1.1.10.0 uses the modular Gameplay.dll from Local/RuntimeTest with the existing Native Display loader. Compare their SHA-256 hashes to the manifest pins before copying. Stage Gameplay.dll in Gameplay/Local/Assets and the loader-enabled d3d9.dll in Borderless Window/Local/Assets. Borderless Window remains the only mod that owns d3d9.dll; Gameplay/mod.json depends on Borderless Window 1.2.7 or later in the same major version and owns only Gameplay.dll and Gameplay.ini. The installer rejects missing, altered or overlapping payloads. Bump the appropriate mod version and pins together when either binary changes.

## Rules and validation

The installer ships Gameplay.ini with 35-yard standard kickoffs, 35-yard standard kickoff touchbacks and development live reload disabled. Punt touchbacks stay at the 20. The kickoff touchback rule intentionally applies only to regular 30/35 tee spots; it is not a full modern kickoff ruleset. Jacob verified the 35/35 kickoff behavior and the 20-yard punt touchback in the working test install. The standalone bundle is checked separately from gameplay; a fresh-install gameplay check remains manual.

For development only, copy Runtime/Gameplay.example.ini next to Play.exe as Gameplay.ini and set Development/LiveReload=1 to reread settings twice a second. Settings take effect on the next applicable play. The stock settings are YardLine=30 and TouchbackYardLine=20; close and relaunch the game after setting them with LiveReload=0 to disable the changes. To isolate the module entirely, close Madden and remove only Gameplay.dll and Gameplay.ini from a disposable install. The display and controller remain separate from gameplay.

For a wider regression pass, check both field directions, after-score and onside kickoffs, safety kicks, unusual penalty spots, interception touchbacks and ordinary scrimmage. For a fresh install, repeat the verified kickoff and punt test using Play.exe.

The loader follows Microsoft's documented explicit-path LoadLibraryExW approach:
https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-loadlibraryexw

## Adding a rule

Gameplay.cpp owns startup and tick timing, not gameplay settings. Configuration.cpp opens the INI, GameVersion.cpp identifies supported builds, Diagnostics.cpp writes a small startup report, and ModuleRegistry.cpp contains the ordered list of compiled-in rules. Kickoff/ owns the tee; Touchbacks/ owns the kickoff-only touchback logic. Both still use the existing [Kickoff] keys for compatibility. Add folders only when they contain rules.

A new rule owns its keys and defaults, allowed game versions, expected code/data checks, patch state, and status/details. Add its source to Build-Test.ps1 and its callback to ModuleRegistry.cpp. Startup-only rules stop receiving callbacks after a final status; pending rules may retry within the existing three-second startup window. Live reload is development-only. Document overlapping game code/data before registering a rule; give shared changes one owner. Keep a single Gameplay.dll and the existing MaddenGameplayTickV1 export.

## Startup diagnostics

Starting in installer 1.1.10.0 (gameplay-kickoff 1.1.0), Gameplay.log lives beside Play.exe and is replaced on each game launch. It reports the game build/hash, whether Gameplay.ini was found, the live-reload setting, and a separate outcome for each rule. For example, an active 35-yard tee and a failed kickoff touchback hook are reported separately; the final line warns that not all rules applied. If the log cannot be written, diagnostics fall back to Windows debugger output. The release records no per-play trace by default. Do not bundle the log.

## Overtime (installer 1.1.11.0)

The release enables the reply-possession rules by default. After an opening touchdown the opponent can answer; once both have had a chance with the score tied, the next score wins. A settled reply turnover can end the game if the other team still leads. The clock uses the configured quarter length up to 10 minutes. This implements regular-season-style overtime on US Patch 6; postseason continuation and resuming a save made in overtime are not supported by this module. See [Overtime research and verification](Overtime/Research.md) for tested cases and limits.

To use stock overtime, close Madden, set [Overtime] Enabled=0 in Gameplay.ini, and restart. This does not change the 35/35 kickoff rules or the 20-yard punt touchback. Keep Trace=0 unless collecting a local diagnostic. The existing Gameplay.log still reports startup status.

## Score-aware overtime playcalling (installer 1.1.12.0)

On the initial possession, the offensive playcaller favors scrimmage plays through third down and uses Madden's native kick decision on fourth. A reply offense down one or two can kick to win. Down three, it favors a touchdown while retaining the tying kick. Down four through eight, it asks the offense selector for a scrimmage play even on fourth down. Regulation, manual play selection, and native sudden-death playcalling are unchanged.

In the development test, the CPU took a fourth-down field goal on the tied opening drive and went for fourth-and-14 while down seven on the reply. The installer has the same decision logic but none of the fixture shortcuts, save bootstraps, or test saves. A complete inspection of all native selection paths, especially Ask Madden and edge-case special teams decisions, remains unverified; see the overtime research notes. To use stock playcalling with the overtime rules still active, set [Overtime] ModernAI=0 and restart. Trace is off by default.

Rebuilt installer 1.2.7.0: `MaddenMods.log` is the single built-in runtime diagnostic log for Gameplay, Display and Schedule. It resets once per launch, uses timestamped component prefixes and serializes record writes. Log failures do not prevent game hooks; third-party and developer tracing logs are independent. Isolated concurrency tests passed; live verification pending.
