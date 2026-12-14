# Madden 05 overtime feasibility and test plan

## Evidence

[2026 NFL Rule 16, printed pages 65?66](https://media.nfl.com/content/dam/communications/Official%20Playing%20Rules/2026%20Official%20Playing%20Rules.pdf#page=72) defines opportunities, clock limits and how to finish a turnover play. Check Rule 11 for tries and Rule 4 for extensions. Full parity also requires timing, timeouts, replay, and CPU decisions.

[FootballIdiot, updated Calhoupe scripts 1.69](https://www.footballidiot.com/forum/viewtopic.php?p=156152) describes changing Madden 08's opening-TD termination on November 16. The author flags limited testing. This is a behavioral precedent from the post, not verified source or compatible addresses. [Earlier user reports](https://www.footballidiot.com/forum/viewtopic.php?p=141937) describe silent fallback to sudden death. Test actual outcomes and log hook status. [Madden08 Explorer](https://github.com/futurepr0n/Madden08-Explorer) documents EA database access but does not establish 05 exhibition resume semantics.

## Reproducing regulation expiry

The user confirmed that Local/OTQ4v2.exh loads at Q4, 0:05 in game. Keep this master separate from the playable copy. With a disposable portable build closed, copy only that file into its Saves/Saved directory. Use a clean save list to avoid collisions with internal save names. Load the exhibition and check both menu and on-field values. Expect 0?0, Q4, 0:05, five-minute quarters. Complete a short inbounds return or run and let the clock expire. Confirm the OT toss and kickoff, then force a first-drive field goal with both teams manually controlled if possible. Record stock behavior before enabling any rule. Repeat from a fresh load three times. Preserve a separate native pre-OT save if possible. Never save over the master.

TestGame.exh is EA DB v8 with 36 tables. GINF starts at 0x1688, its single row at 0x18FC. Only GTIM (300 to 5), GQTR (1 to 4, upper nibble) and the table data CRC changed. GASC/GHSC remain zero. GFOT and GBIN are unchanged. All 74 CRC-32/MPEG-2 checks passed before and after. Run python make_fixture.py to verify the existing master or regenerate it if absent. The script checks the original SHA-256 and refuses overwrites.

If only the menu changes, or the game resumes at kickoff in an inconsistent state, discard the copy. Capture native saves at successive dead balls in the same quarter with known times and again across a quarter boundary. Compare GBIN subfields GDSM/GSSM/GSRS/GCTS/GPTS with GINF, isolating clock from quarter. Confirm candidates on a held-out save. Avoid replacing every 300 or forcing Q5, which can bypass initialization. Independent control fixture: shortest available quarters, two local sides, run clock inbounds and punt without scoring, save tied before regulation expires. If saving is restricted, keep the preceding legal save. Establish separate postseason coverage in franchise.

## Implementation sequence

1. Target mainapp.exe SHA-256 D809321038AEFA0E0CEBA439475820293F5DC17A5096A52D4F0E5DD4F133CFEB only. Proposed Gameplay/Overtime rule registered in Runtime/ModuleRegistry.cpp. Keep the loader unchanged. Start in observation mode on a disposable build. The executable contains ?End of Overtime Quarter? as a possible presentation landmark only. No decision address confirmed.
2. Compare traces for a regulation TD, OT TD, OT FG, scoreless change of possession and period expiry. Trace score commit through next-play selection and game finalization. Find the earliest irreversible winner decision, the try/kickoff routing and period manager. Verify both the scoreboard and final results. A single score suppression patch could leave no try or fail to end after a failed fourth down. Validate all required instructions before enabling together. Keep stock behavior on unsupported builds or modes.
3. Feed finalized plays to a deterministic rules function. Track mode, opening receiver, opportunities, possession transitions within the play, pending try, period and clock. Separate opening drive, reply, sudden death and final. Apply penalties and replay corrections before committing. Repeated callbacks must be idempotent. Never infer the phase solely from tied scores. Verify recovery on resume or limit the prototype to regulation starts and flag OT reloads as unsupported. Simulated franchise games need independent investigation.
4. Log play ID, clock, score, transitions, original decision and replacement. Replay captured events offline, then repeat in game with each side opening. Check CPU fourth-down and conversion choices separately.

## Acceptance cases

| Sequence | Expected |
|---|---|
| A TD with time left | Try then kickoff to B |
| A 7, B TD | Allow try. Kick ties into sudden death, successful two wins, failed try loses |
| A FG, B TD | B wins without try |
| A FG, B FG | Sudden death |
| A FG, B fails fourth down or throws interception | Finish play, then A wins if still ahead |
| A punts, B scores | B wins immediately |
| Opening defensive TD or safety by kicking side | Defense wins |
| A scores then legally recovers kickoff | B had its opportunity, evaluate final score |
| Muffed punt beyond line recovered by A | Count B opportunity under Rule 16 |
| Nullified turnover | Preserve prior phase |
| Regular OT expires during reply | After required extensions, leader wins or tie at 10 minutes |
| Playoff OT expires during reply | Continue reply in next 15-minute period, no reset or tie |
| Regulation score and disabled rule | Same behavior as stock |

Use exhibition as the regular-season prototype by explicit design choice. Verify mode detection before extending to franchise. For Madden regular-season overtime, use the configured quarter length capped at 10 minutes. This is a game-specific adaptation; postseason clock behavior remains a separate decision. Treat scores at 0:00 separately from ordinary opening scores.

## December 14 follow-up ? supplied TB36j trainer

Static review of the extracted Cheat Engine table, without launching the executable. The container format was checked against [Cheat Engine OpenSave.pas](https://github.com/cheat-engine/cheat-engine/blob/master/Cheat%20Engine/OpenSave.pas). Table entry 802 is New OT Rules. NCAA OT Rules is separate.

* Madden 08 mainapp+139A03B compares scores. The override routes a protected opening lead to the same continuation as a tie at +139A044, preserving the real score. It does not directly script a kickoff. Confirm try and kickoff routing independently in 05.
* The initialization path sets seconds from configured minutes and clears otA, bhad and bdone. The active newcheck path skips possession sampling on downs 0 and 6 but still evaluates scores. It samples possession at +48 and scores at +4C/+4E relative to the 08 structure (hex). If nobody was recorded, the first leader becomes A. Once B is observed and A gets the ball back, the protection ends. A B lead always uses stock logic once A is known. Ignore legacy differential code bypassed by jumps.
* AI sites +F5A3E and +F5A52 pass quarter 4 for 5 and change an AI input to 30 on fourth down with a three-point gap in either direction. The second change does not cover trailing by seven. Test AI independently.
* Verify a failed B try after A leads 7?6, a B turnover with no subsequent snap, opening safety, kick recovery and OT reload. Sampling the next offense can miss opportunities and end-of-drive events. Check reset on consecutive games. These are risks, not observed failures.
* The archived Madden 05 kickoff-before.text.bin contains no exact 66 3B 50 4E 74 03 match. The known kickoff site aligns at RVA 433C0. Compare live 05 score reads around stock OT finalization before selecting any hook. No 05 OT address verified.

Original OTQ4.exh failed in game (Q1 5:00). It edited descriptors, not the record. Disregard that file. Version 2 preserves the schema and changes record bytes 0x1904, 0x1905 and 0x1921 plus CRC. The user verified version 2 in game.

## Madden 05 prototype and first stock trace

The prototype build flags and INI keys below are historical. Installer 1.1.11.0 uses the normal Gameplay build and the release settings documented at the end of this note.

The standalone C++ model in OvertimeRules.h is not wired into Gameplay.dll. Its test events are synthetic. It expects settled plays, including the legal end of an initial opportunity even if a kick was recovered or possession changed twice. It does not infer this from the next offense, alter scores, or patch the executable. Madden must still supply verified results and paths for the try, kickoff, period continuation and finalization. Postseason intermissions, goal changes and timeouts, CPU strategy, replay and save compatibility are outside the model until the engine adapter covers them. Build with MSVC C++17 by compiling and running OvertimeRulesTests.cpp on its own.

The working-save hash matched the OTQ4v2 master. The first read-only capture observed Q4 0:05, the overtime coin toss, and the Patriots' first possession after a kickoff touchback at the 35. The stock OT clock showed 5:00 with this five-minute fixture, not the NFL's 10:00 regular-season target. One 4-to-5 dword from Q4 to the toss dropped back to 4 on the first OT possession; its references lead to presentation and should not be used as the gameplay quarter gate. Actual scoring and game-finalization gates remain unverified. No trainer was executed.

### Candidate engine paths after the baseline capture

The archived Patch 6 gameplay image has a period accessor at RVA 0x286D0: it reads the first dword through the pointer at RVA 0x4ED0D0. The clock accessor at RVA 0x28780 uses the same object, and clock index 1 reads offset +0x24. Score accessor RVA 0x129AC0 reads the two score words at +0x4C and +0x4E through the same state pointer used by the kickoff module (RVA 0x510A20). These match the field shapes in the 08 research, not its patch addresses.

Candidate early-ending gate: RVA 0x288E7 reads period 5 and compares both score words through the accessor. On a difference, RVA 0x2890E adds bit 1 to a return value and the clock-state flags at +0x7C. A separate clock-zero path above it must remain authoritative. The period-transition routine at RVA 0x1245C0 distinguishes tied regulation from finalization, sets period 5 and two timeouts for the OT path, then initializes clock index 1 from its nominal duration. Disassembly supports these as observation points, not permission to change them yet: verify the scoring path, second opportunity, try routing and end-state call separately.

The stock opening Patriots touchdown immediately ended the game in the live test. No try or reply drive was offered. The observer captured the final screen and exited. The opt-in Build-Test.ps1 -OvertimeTrace build adds bounded event logging for clock decisions and period transitions, with both entry signatures required before attaching. It writes to Gameplay.log, forwards original calls and return values, and does not alter overtime scoring or timing. Enable it only in the test copy with [Overtime] Trace=1. The release build omits this trace module. The next replay should check the clock/end flag on a shorter stock scoring drive; do not confuse successful loading of the trace with a modern rules patch.

### Instrumented stock finish and opening-TD trial

The traced replay reached Q5 at 300 seconds and remained tied until an opening touchdown. It then recorded Q5, 209 seconds left, down/mode 6, possession 0, score 6-0, clock flags/result 0x1. The immediately following period advance set Q6 (Final) at the same 209 seconds. The timer did not expire. This confirms the decision path is distinct from the clock-zero condition.

The optional test setting [Overtime] OpeningScoreTrial=1, with Trace=1 and the trace build only, uses the configured quarter length capped at 600 seconds on a witnessed tied regulation-to-OT transition; the five-minute save keeps 300 seconds. It withholds the non-expiry game-end flag for an opening TD matching the trace. It does not fake the score or call a try directly. Stop the test at the try prompt or ensuing kickoff and record whether stock routing survives. The trial does not implement the reply possession, opening field goals, playoff overtime, or tournament/franchise mode detection. It must not be bundled in the installer. Trace-only mode remains available without OpeningScoreTrial=1.

The capped build started OT at 5:00 in the five-minute fixture. The CPU first snap had possession 1 and scored 0-6 on mode 6. The older trial had already registered the stale Q4 down (mode 2, possession 0) before the opening kick, so it refused to protect the actual opening drive. The fix requires seeing kickoff mode first, then the initial scrimmage first down at the unaltered tied score. In-flight changes of the possession indicator are deliberately ignored. The offline test reproduces exactly that CPU-opener sequence.

Live CPU-opener verification: the patched trial withheld the stock end flag on the away touchdown at 277 seconds, allowed the extra point (0-7), and kicked off. Finalization then fired on the receiving team's clean first down at 273 seconds because the opening-only trial explicitly stopped there. The reply trial now carries protection into that first down and normal drive. It ignores possession changes during kickoff mode and only uses the next first-down award to distinguish ordinary reception from kicking-team recovery. Offline tests replay both results, opening field goals, and reply try outcomes. The wider reply trial is still experimental: validate settled turnovers, replay and accepted penalties in the engine before release.

### Verified reply-drive pass

The in-game OTQ4v2 trial opened at 5:00. The CPU scored a touchdown and kicked the extra point (0-7). The user kept the ball after the kickoff, completed the reply drive, and kicked the tying try (7-7). The CPU next scored a touchdown (7-13) at 2:25, and the native period transition finalized the game without another try. The trace confirms all four transitions. This verifies the tied-reply/sudden-death sequence, not every regular-season or postseason case.

Priority live checks before packaging: reply possession lost on a settled turnover (including clean reception versus kickoff fumble/recovery), a reply field goal after an opening field goal, a missed reply try, and a 15-minute configuration capped at 10:00. Penalties, replay, overtime save/resume and playoff continuation remain separate validation gates.

### Reply turnover and installer 1.1.11.0

The follow-up run confirmed that an opening CPU touchdown and extra point (0–7) did not end the game, a clean kickoff gave the user a reply drive, and the settled turnover ended it 0–7 at 3:17. A separate drive went scoreless before possession changed; the next touchdown ended overtime immediately. These are live working-copy results. The installer replay is a separate check.

The released Patch 6 module is enabled by [Overtime] Enabled=1, with per-play tracing off by default. Set Enabled=0 and restart Madden to restore stock overtime while retaining the kickoff changes. Trace=1 is for local diagnostic work only. No trainer, save, trace, or changed mainapp.exe ships. Regulation hands off to one period of min(configured quarter length, 10 minutes); the five-minute clock was checked live, longer caps in offline tests.

This is a regular-season-style rules module, not complete Rule 16 coverage. Madden did not expose a verified postseason mode flag to this adapter; do not assume playoff games keep 15-minute periods or repeat overtime periods. Opening/reply field goals, kickoff recovery, and reply try outcomes have synthetic coverage; penalty/replay edge cases and resuming an already-started overtime remain unverified. Apply only on the known Patch 6 executable and exact matching live code signatures.

## Opening AI development trial

Build with Gameplay/Build-Test.ps1. In a disposable US Patch 6 portable install with the gameplay loader, stage Gameplay.dll and Gameplay.ini from Overtime/Local/OpeningAI-Trial beside mainapp.exe. Set Enabled=1, ModernAI=1 and Trace=1 under Overtime. Restart with ModernAI=0 for the control. Restore the original pair after testing.

Following the Calhoupe precedent, the trial changes the offensive decision record only. The three signatures match the archived Patch 6 capture. The shared builder at RVA 117810 returns to 117B88 for offense. The defense path is excluded. The offense dispatcher at 117C70 does not establish controller ownership. Ask Madden may share this decision. Test human offense with Ask Madden and CPU offense separately using OTQ4v2. Compare OT offense log entries, actual play selections and the real down shown on screen.

For a tied opening possession above 15 seconds the trial presents Q4. On fourth with six or fewer yards to go at or inside the opposing 35 it presents third down to seek a conversion. Longer fourth downs and fourth downs farther out retain native choices. Verify both directions, a scoreless possession change and a scored reply. Offline rules and synthetic x86 detour tests passed. Live behavior remains unverified.

## Deficit-aware playcalling development build

The optional ModernAI startup setting uses the Patch 6 offense context from the Codex opening-drive trial. The stock builder's score margin is offense minus defense. The hook compares it to the live scoreboard and changes only the temporary offensive decision record. The opening strategy is unchanged. A one- or two-point reply deficit leaves the native winning-kick decision available. At three points it uses the opening touchdown preference and allows a tying kick on longer fourth downs or with 15 seconds or less. For four through eight it supplies scrimmage context on all four downs without a distance or score-clock exception; it removes the immediate end-of-clock kick cue from the temporary record. Actual clock, yards to go, scoreboard, down and manual calls are not edited. If an AI path does not consult that record it may still choose a kick: confirm the actual selections, not just the log.

Offline policy tests cover both offenses and every requested deficit, fourth-and-long, one second left, regulation, post-reply ties, and the synthetic x86 hook. Live acceptance uses the existing OTQ4v2.exh (Q4, 0:05, 0–0). First score seven on the opening drive and take the CPU to fourth down; check actual play and the must-go line. Then reverse the scoring side and check Ask Madden on a fourth down while trailing by seven, and deliberately select a special teams play manually without snapping to confirm manual play remains available. Also check a three-point reply in kick range and a tied sudden-death possession. Ask Madden coverage and the native selector's final decision are not yet verified. Set ModernAI=0 and restart to restore prior playcalling while retaining the overtime rules. The installer is not part of this trial.

## Red-zone opening-drive live check

The dev-only RedZoneFixture spots the first tied, five-minute OT opening touchback on the receiving offense's opponent 20; the trace confirmed it fired exactly once. In the live drive the CPU started at 0–0 and 5:00 and called scrimmage plays on first, second and third down. On fourth-and-1 from the 11 at 4:41, the decision builder received third-down context and the CPU went for it. The defense took over on downs at 4:27, still 0–0, and the decision returned to native sudden-death context. Keep this separate from the prior third-and-1 kick at 3:27 and the independent Ask Madden tying-FG check. This pass does not establish all opening choices or a 4–8-point reply on fourth-and-long. The in-game OTRedzone.exh and trace are local only. Reloading the native save does not restore the mod's possession tracker; start from OTQ4v2 for an equivalent test until a fixture-specific restore is verified.

## Revised red-zone playcalling, verified in game

On the tied OTRedzone reload, the dev-only tracker restored the opening drive. The CPU ran scrimmage plays on first through third and made a field goal on fourth-and-18 from the 28 with 4:23 remaining. The reply was preserved. This replaces the earlier opening-drive policy that forced short fourth-down conversions; fourth down now uses the native decision.

On the OTRedzone7 reload (separate synthetic save; originals unchanged), the trace restored a CPU reply drive trailing 7–0 at the opponent's 20. The CPU went for fourth-and-14 from the 14 at 4:03, rather than kicking or punting. When the defense took over, Madden ended overtime 7–0 at 4:00. This checks one live seven-point deficit in field-goal range, not every deficit, field position, or late-clock case. The Ask Madden test while down three matched expectations, but its call path was not verified. Keep fixture-only resume out of release builds. Installer unchanged.

Installer 1.1.12.0 ships the score-aware playcalling from these tests. The fixture source and intermediate builds were archived locally; production Gameplay.cpp and KickoffTouchback.cpp no longer contain fixture code. The native OT saves and trace evidence remain in ignored local storage.
