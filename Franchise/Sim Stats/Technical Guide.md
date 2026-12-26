Sim Stats technical guide
=========================

Approved release profile
------------------------
The complete runtime is built by Gameplay/Build-Test.ps1 -Release. The exact current local stage is identified by Installer_Source/Release Candidate Pins.json; its native startup and source equivalence have been verified, with the combined candidate's final manual UI/lifecycle checks pending. The sequential sim patch trials, including the third allocation (4_PlayerEndA/B), are historical evidence, not the currently staged runtime, and not instructions to activate experimental flags.

Baseline

Native team records BTES.tspa and tsra are pass plays including sacks and rushing attempts. Verified in 1,632 team-game reconciliations against BOFF.gaat + gasa and guat. Three full 30-season careers each averaged 65.09, 65.19 and 65.25 offensive plays per club/game; 2022-25 NFL reference 62.38. First candidate aims for 62-63, not a hard cap. Passing frequency is already close to NFL; rushing frequency is excessive. See the complete league and coach baseline in Database/Research/Rosters/Sim Trait Evidence.md.

Native mechanism (US Patch 6, image base 0x400000)

- VA 0x4085ED initializes the simulation clock to 900 seconds; 0x407DB0 resets each quarter.
- VA 0x40A7FE calls 0x4045B0 once from the quick-sim event dispatcher. EAX supplies the duration, ESI points to the game context.
- The stock routine sometimes changes the duration to 8 seconds (event 11/12 or 13-of-100 random branch). Otherwise a zero entry skips jitter. For nonzero duration, three separate random draws in 0..9 are used with the center 5. The first and second test the lower 1 and upper 60 bounds; the third sets the duration when neither bound branch fired. These are independent draws; the final output is not simply clamp(base + jitter).
- It halves some durations late in a half based on the 180-second guard and score/quarter logic. At VA 0x4046BF it subtracts EDI from the per-quarter clock and writes possession time and elapsed-event time. Quarter overrun adjusts accumulated time. Do not change the quarter length or post-process stats.
- Trial changes only the three native immediates at RVAs 0x45F8, 0x461E, 0x463D, from 5 to 6 seconds. This translates typical event durations by one second, with native timing branches preserved. Near bounds and hurry-up the exact result can differ. A candidate is not a guarantee of a particular count; it can alter RNG trajectory where native branches change.
- The 75-byte instruction block and 5-byte dispatcher call are pinned to the existing decoded Patch 6 image. The runtime verifies both before writing; it modifies only the three bytes and restores protection. The patch is startup-only; the final configuration is included in the complete runtime. It does not patch mainapp.exe on disk or the played-game clock.

Worked customization and verification

In Franchise/Sim Stats/Source/PacePatch.h change TrialCenter from 6 to 7 only if the preceding matched simulation requires further reduction. Valid trial values are 5-8 (5 is stock). Update the test expectations and observed trial log text if a new value is selected. From the repository root, run the entire approved release profile for a controlled change:

    & ./Gameplay/Build-Test.ps1 -Release

The build output is Gameplay/Build Output/SimPlayerAllocationTrial/MaddenMods.dll, separate from the pinned release runtime. Do not stage experimental changes. Close Madden, back up the current installed DLL and madden05-build.json, install the verified candidate into the existing test build, and update only the matching local runtime receipt hashes. Check startup MaddenMods.log for franchise-sim-pace-trial Active. Use the same fresh Reg2026 save (one untouched seed and two replicated end-of-season saves per arm), no progression/roster or coaching changes between arms. Count all 272 regular-season games, verify clock/possession totals and all stat identities, compare per-game mean, p10/median/p90, pass/rush shares and check overtime remains functional. A one-second change outside the intended 62-63 range warrants future controlled adjustment. Roll back by closing Madden and restoring the exact paired DLL and receipt. No bare new installed files.

The following sections record the sequential calibration experiments; see the third allocation results and current release-stage verification at the end for the approved configuration.


Pace test results

On the exact Reg2026 seed from Run-20261219-203935-15711, native startup logged Active. Two full 272-game regular seasons at clock center 6 averaged 61.95 and 62.02 plays per club/game, versus 64.80 at stock center 5 and 62.38 NFL. p10/median/p90 were 53/62/72 and 51/62/73, stock 54/64/76. Possession time per game 3621/3627 seconds, stock 3614; overtime adds time. All 1,632 sample team game play counts reconcile with individual stats. Keep center 6 as the tested pace baseline. Pass share remains 54.14-54.30%, vs NFL 56.73%. Coach tuning is separate.

Passing probability trial

Native 0x409A71 forms the completion threshold with additive constant 43, including QB/receiver/defender working traits and context. At 0x409B0D a 0-99 draw is compared with this threshold; success enters completion production and the native stat posting path. Failed completions flow into the interception threshold at 0x409DEB, which adds 10 to a distinct trait/context-derived value; 0x409DEF draws 0-255. A failed interception proceeds into deflection/drop logic using the same value plus 100. A cap on displayed stats would not be equivalent.

PaceEndA/B completion was 55.46/56.05%, INT 4.28/4.37% per attempt. The implied failed-completion conditional interception threshold was 24.62/25.48 of 256, not an exact per-play threshold. NFL mean 64.58% completions and 2.25% interceptions yields an implied 16.26 of 256. A first two-gate candidate increases the completion additive constant 43 -> 52 (9 percentage points before clipping) and decreases conditional interception 10 -> 2 (8 ticks out of 256). All relative rating/context coefficients remain unchanged. The simple estimate is completion 64.75%, INT 2.34%; subsequent RNG paths and player progression can change outcomes. The native deflection/drop branch reuses the interception threshold, so collect pass defenses and drops too. No changes to throws resulting in sacks or completion yardage yet.

Source/PassingPatch.h holds pinned signatures and the two values. Source/PassingTrial.cpp requires the active pace bytes and both exact passing gate paths; modifies only two immediate operands during startup. Tests/PassingTests.cpp exercises probability bounds and monotonicity. Use the same complete runtime build command above with -SimPaceTrial -SimPassTrial; separate output Gameplay/Build Output/SimPassTrial/MaddenMods.dll. Test two reloads of the unchanged Reg2026 seed through Wild Card; no playoffs. Compare completion, INT, sack, YPA, YPC, scoring, drops, pass defense, play volume and pass share. Retain both saved controls. Not staged.


Passing results and next efficiency candidate

The two passing trials used the identical 2026 regular season opening save, and both logged the pace and passing modules Active. A/B completion 65.52/65.41%, INT 2.35/2.31%, YPA 7.162/7.035, points per club/game 21.69/20.88, and plays per club/game 60.386/60.265. Compare pace-only 55.46/56.05%, INT 4.28/4.37%, YPA 5.776/5.813, points 19.04/18.56, volume 61.947/62.020. NFL targets 64.58%, INT 2.25%, YPA 7.05, plays 62.38, points/team/game 22.39. Official season standings totals and source links are in Database/Research/Rosters/Sim Trait Evidence.md. Drop rates per attempt 3.386/3.448% vs 4.170/3.615%, pass defenses 13.247/13.386% vs 18.453/18.107%. Both candidate seasons yielded three 4000-yard passers. Possession time remains 3614/3609 seconds including extra time. Retain completion 52 and conditional interception 2; pace needs final recalibration after the other efficiency levers.

Sacks remain 8.65/8.86% vs NFL 6.90%; rushing efficiency 3.824/3.776 YPC vs NFL 4.36. Native quick-sim passing entry 0x409400 computes a clean-pocket threshold, using the additive 217 at 0x4094B5 (RVA operand 0x94B8); the 256-outcome draw at 0x4094CD selects the normal pass path or pressure branch at 0x40A0D0. Pressure may result in a sack, scramble or throwaway, depending on existing blocker, defender and QB traits. Raising 217 to 223 gives an extra 6/256 clean pockets before clipping, not a guaranteed direct 6/256 reduction in sacks. Preserve the conditional escape/throwaway and rush chances.

Native rushing entry 0x408650 has an initial failed-run route that produces a loss from two bounded draws and jumps directly to 0x409251. The other route includes an initial random signed gain at 0x408E08 (arithmetic shift right by 4), then stores it at stack+18h before the broken-tackle loop. Some branches skip this initial calculation. Replace sar eax,4; mov [esp+18h],eax; nop with sar eax,4; inc eax; mov [esp+18h],eax at the exact eight-byte span, adding one yard to that native initial draw before field position, touchdowns, penalties, turnover and stat accounting. No post-hoc statistical inflation. Early stuffed runs and skipped-draw branches are unchanged. The one-yard increase is a first controlled response, not a guaranteed +1.0 league YPC.

Source/EfficiencyPatch.h and EfficiencyTrial.cpp define the candidate; both earlier pace and passing signatures must already be active. Build the same full profile with -SimPaceTrial -SimPassTrial -SimEfficiencyTrial. Result Gameplay/Build Output/SimEfficiencyTrial/MaddenMods.dll. Compare two 272-game replicas with the exact same seed, measuring attempts, sacks, YPC, touchdowns, scoring, rushing gain/TD distribution and pace. Test-only. Do not stage.


Sack/rush first trial and second candidate

Both 2026 replicas completed all 272 scheduled games; all 544 team-game rows per replica reconcile with player pass/sack and rush counts. Runtime logged all three trial modules Active.

Metric                   Pass A/B mean    Efficiency A    Efficiency B    NFL 2022-25
Sacks/dropbacks (%)      8.76             7.33            7.17            6.90
Rushing yards/attempt     3.80             3.912           3.909           4.363
Completion (%)           65.47            66.52           65.73           64.58
Interceptions/att (%)    2.33             2.31            2.40            2.25
Passing yards/attempt    7.099            7.150           7.039           7.05
Points/team/game         21.28            22.149          21.621          22.39
Plays/team/game          60.33            60.636          60.708          62.38
1000-yard rushers        -                17              12              15.25

Keep the +6 clean-pocket threshold. The narrow initial gain change moved league YPC only about 0.11; the branches bypassing it still use the earlier rating-driven gain at 0x408AE8 and 0x408C99. Increasing the small branch's bonus substantially would distort its relative gains.

The second candidate restores the original initial-gain branch and instead adjusts the normal native outcome at 0x409241. The early stuffed run still jumps to 0x409251 with its native negative/zero yardage, bypassing the candidate. All later tackle/gain calculations have already concluded; the common normal path stores initial plus additional yards in EDI and stack+18h. The exact 16-byte replacement preserves both input loads and uses LEA EDI,[EAX+ECX+1]; MOV [ESP+18h],EDI. EAX is overwritten by MOV EAX,ESI before the call at 0x40925B; the called routine establishes its own flags before any conditional branch. The game processes this gain through its usual outcome, field position, scoring and statistics paths. No change to broken-tackle odds, early stuffed-run probability or stored statistics independently of the play. The 69-byte signature includes preceding and following control flow, and the only internal branch into the block targets its beginning. Use the same build switch and two unchanged-season replicas. This candidate may increase ordinary-run YPC by close to a yard if the normal branch dominates; measure before choosing the final value.


Second rushing trial and fractional correction

The full-yard common-path change was active for both identical-seed seasons. All 272 game results and 544 team-game stat identities per replica verified.

Metric                   Rush A       Rush B       NFL 2022-25
Rushing yards/attempt    4.872        4.889        4.363
1000-yard rushers        27           25           15.25
Sacks/dropbacks (%)      7.00         7.14         6.90
Completion (%)           66.56        66.31        64.58
Interceptions/att (%)    2.21         2.39         2.25
Points/team/game         24.656       24.546       22.39
Plays/team/game          60.857       60.868       62.38

This overshot the rushing target; the desired mean lies between the two revisions. The new test adds one yard only when the terminal tackle draw is odd, averaging approximately half a yard on the normal outcome path. The native RNG at 0x408E1B draws 0..255 (push 0x100), stores EAX at [ESP+2Ch] while two arguments are on the stack, then restores ESP. The terminal gate at 0x408F4E compares [ESP+24h] with the rating-derived threshold and branches to 0x409241 when the draw is at least that threshold. For any contiguous accepted integer range, the even/odd counts differ by at most one. This reuses the existing outcome draw rather than perturbing the RNG stream with an added draw.

A relative JMP in the same 16-byte normal-outcome span now invokes a small x86 thunk inside the existing runtime. The thunk reproduces the original loads, addition and stores, with BT on the terminal draw and ADC EAX,0 before the stores; resumes at 0x409251. The stuffed branch bypasses it. Besides the original normal-path signature, the runtime pins both exact RNG-storage and terminal-gate instruction spans. Tests cover the relative JMP, all 256 possible draws, threshold parity and signed yard outcomes. The previously validated sack adjustment and passing settings remain intact. Test-only; not staged.


Validated fractional rushing and next special-teams candidate

The half-yard candidate logged Active and completed both 272-game replicas without an error; all 544 team-game stat identities per run reconcile with BOFF. Retain this rushing method and the pocket threshold.

Metric                     HalfRush A    HalfRush B    NFL 2022-25
Rushing yards/attempt      4.402         4.310         4.363
Sacks/dropbacks (%)        7.14          6.93          6.90
Completion (%)             66.66         65.85         64.58
Interceptions/att (%)      2.13          2.33          2.25
Passing yards/attempt      7.032         7.090         7.05
Points/team/game           23.574        23.134        22.39
Plays/team/game            60.634        60.733        62.38
FG accuracy (%)            77.97         79.27         85.15

Evaluate league totals first. Individual statistical leaders, usage distributions and position shares are deferred until injuries, coaching strategies and the individual rating calibration are controlled.

The base FG trial combined both replicas for distance-band totals; use native BKIC gkaa/gkac/gkad/gkae and matching gkma/gkmc/gkmd/gkme. NFL reference is pooled 2022-25 NFLverse regular-season player kick distance lists including blocked attempts (every one of 4,325 attempts is represented).

Distance  Sim made/attempted   Sim %   NFL made/attempted   NFL %
<30       488/551              88.57   914/935             97.75
30-39     551/622              88.59   1117/1195           93.47
40-49     414/569              72.76   961/1196            80.35
50+       169/321              52.65   690/999             69.07

Native FG routine 0x4072F0 computes distance from field position and posts attempts before its independent block check. For <40, the make threshold is KAC + 2*(40-distance) clamped to 6..225. This hard cap limits even the strongest kickers to <=87.89% on that gate. The observed band rates are subject to natural RNG variation. For >=40 the make threshold is KPR + KAC + 8*(10-distance), implicitly clipped by a 0..255 draw at 0x4074B8. Native working rating units are 0..255, not display OVR. Candidate short curve: replace short base 40->47 (+14 threshold ticks) and cap 225->251; preserve lower bound 6. Long curve: replace 80-8*distance with 10-6*distance, which gives +20 ticks at 45 yards and +40 at 55 yards. The 12-byte same-length instruction replacement preserves AL and its test flags, replaces only the distance component, and leaves kicker traits, block odds, distance bins and stat/scoring paths intact. The native extra-point routine is separate and unchanged.

Punt gross baseline (pooled) 43.31 vs NFL 47.29, net 33.35 vs 41.65 (signed 12-bit BKIC.gpny). Native punt routine 0x406D70 generates base distance from a random draw scaled by KPR, divided by 18 and adds 28 yards at 0x406F0D, then uses power/accuracy to add possible extra distance. Candidate increases only 28->32, leaving field truncation/touchbacks, punts blocked, returns and net-yard accounting native. Field position can attenuate the four-yard change. Compare gross, net, touchbacks, FG distance bins and points; don't change player ratings to force league totals.

Source/KickingPatch.h, Source/KickingTrial.cpp, Tests/KickingTests.cpp implement a guarded test only. Add -SimKickingTrial to the same full runtime profile with pace, pass and efficiency. Output Gameplay/Build Output/SimKickingTrial/MaddenMods.dll. Preserve the confirmed half-yard runtime as rollback. Stage nothing until validated.


Kicking validation and fourth-down decision test

Two identical-seed seasons completed; both quick-sim kicking modules logged Active. Pooled results:
Distance  Made/attempted  FG %     NFL %
<30       511/528         96.78    97.75
30-39     554/588         94.22    93.47
40-49     473/581         81.41    80.35
50+       201/312         64.42    69.07
All       1739/2009       86.56    85.14

NFL 50+ share is 999/4325 (23.10%); candidate 312/2009 (15.53%). Accuracy and decision to attempt must be tuned separately; the extended field-goal decision may increase average kick distance. Retain the current accuracy curve for the next test rather than pre-emptively boosting it.

Punt gross 189339/4043 = 46.83 yards; net 146579/4043 = 36.26 yards. Native team punt yards reconcile exactly with BKIC for both seasons. Both candidate seasons also reconcile gross minus return yards minus 20 per touchback to reported net. Pooled touchbacks 737/4043 = 18.23%, versus NFL 626/8403 = 7.45%; return attempts 2490/4043 = 61.59%, vs NFL 3626/8403 = 43.15%; yards per actual return 11.25 vs 9.61. NFL pooled punt gross 47.29, net 41.65. The kick distance itself is close; punt selection and return rates are the larger issues. Don't shorten every punt. Re-evaluate directional punting once the new choices reduce punts from opponent territory. BKIC.gpny is signed 12-bit. When decoded correctly, both pre-kicking replicas also reconcile exactly to gross yards minus return yards minus 20 per touchback.

Official NFL fourth down team totals, regular seasons:
Season  Team-games  Attempts  Converted
2022    542         736       373
2023    544         799       412
2024    544         766       435
2025    544         886       489
Total   2174        3187      1709

Source NFL.com team offense downs, all 32 clubs each season:
https://www.nfl.com/stats/team-stats/offense/downs/2022/reg/all
https://www.nfl.com/stats/team-stats/offense/downs/2023/reg/all
https://www.nfl.com/stats/team-stats/offense/downs/2024/reg/all
https://www.nfl.com/stats/team-stats/offense/downs/2025/reg/all
NFL 1.466 fourth attempts/team/game, 53.62% converted. Madden Kicking A/B 1101/1088 = 1.012 attempts/team/game, 780/1101 = 70.84% converted. Native stats BTES.ts4d and ts4c. Madden third-down conversion also high (7402/14567 = 50.81%, NFL 10976/27905 = 39.33%); evaluate separately with short-yardage, defensive strategy and down-distance distribution. Native decision tuning should change the underlying choices, not rewrite conversions.

Fourth-down decision routine (0x40793D) initializes play type; several distinct late/score-sensitive decisions precede and follow the ordinary fourth-down gate. At 0x4079C7 the ordinary gate applies only when field position x<5 (midfield=0; own territory positive) and yards-to-go <4. It uses a 0..99 draw compared with 125-35*yards, so 1/2/3 are 90/55/20%. Candidate x<10, admits 4 yards and changes the threshold to 105-20*yards (85/65/45/25%). Retain the native scoring/time/late-game decisions and subsequent pass/rush choice; changing fourth-down mix should not force artificial success rates.

At 0x407AE2 field-goal consideration requires x<-10 (opponent 40 vicinity), with automatic FG when x<-27. Otherwise the threshold is working kicker power - 34*x - 518 on a 0..255 draw. Candidate expands the eligible range to x<-5 (opponent 45 vicinity) and changes 518 to 408. This translates the discretionary threshold by 110 ticks; existing power differentiation, automatic short-distance gate and score-based overrides remain. Measure 50+ attempts and overall kick distribution before further adjustment.

Native punt return routine at 0x4066EC uses a 0..255 draw compared with 188 + floor(returner working trait/8). Candidate changes 188->122 while preserving the rating slope, native no-return branch, yardage formula and field position. Expected return share should fall toward NFL, with residual differences driven by new punt selection and touchbacks. Do not adjust return yards or directional punts until this controlled decision experiment is reviewed.

Source/DecisionPatch.h, DecisionTrial.cpp, Tests/DecisionTests.cpp. Pinned native spans 63/138/86 bytes and existing kicking candidate are prerequisites. Add -SimDecisionTrial to complete test-only runtime profile with pace, passing, efficiency and kicking. Output Gameplay/Build Output/SimDecisionTrial/MaddenMods.dll. Two same-seed regular-season replicas: assess fourth attempts/percentage, FG frequency/long-range share and success, punts, touchbacks/returns, gross and net, scores and pace. No player rating changes or staging.


Decision test A/B and second refinement

Both 272-game seasons completed; all five quick-sim trial modules logged Active. Pooled fourth attempts 1408/1088 team-games = 1.294; conversion 927/1408 = 65.84%. Third conversion 7348/14446 = 50.86%. FG totals 1718/2072 = 82.92%; 50+ 309/532 = 58.08%, 25.68% of all attempts. The long-range decision is now close to NFL volume but the longer mix exposes an accuracy deficit. Short FG 487/499 = 97.60%, 30-39 511/547 = 93.42%, 40-49 411/494 = 83.20%.

Punts 3604: gross 172053/3604 = 47.74, signed net 143656/3604 = 39.86, 506 touchbacks (14.04%), 1654 returned (45.89%), return yards 18277 (11.05 per return). Reconcile native gross minus 20 per touchback minus all return yards exactly in each season. NFL touchbacks 7.45%, return share 43.15%, net 41.65. The original decision candidate materially improved all three but still makes too many touchbacks. Both passing and rushing efficiency remain close to benchmark (YPA 7.02, YPC 4.34).

Retain FG discretionary range; refine long accuracy distance slope from 10-6*d to -80-4*d. At 45 yards the threshold is unchanged; at 55 it increases by 20 ticks and 60 by 30 ticks. The short curve is unchanged. The same 12-byte native instruction span implements this with signed immediate -80.

The ordinary fourth-down gate expands x<10 -> x<15 (own 35 vicinity), yards to go <=4 -> <=6, with probability 110-18*yards (92,74,56,38,20,2% for 1..6 yards). The replacement CALL at 0x4079D0 sets the compare flags using 6 yards and returns before the native JG; all registers and stack are preserved. This favors more moderate-risk attempts. Late and score-dependent branches stay native. Evaluate volume and conversion again; a precise conversion percentage is not a direct knob.

Directional punt candidate: the native terminal punt-extension draw (0..255 at 0x406F1E) is stored at [ESP+0Ch] after caller cleanup. Native 0x406FAA computes landing x=field position minus gross distance, checks for crossing the goal line (x<=-50), and posts field position before the touchback or inside-20 path. When a punt would be a touchback, an odd terminal draw instead aims at x=-46 or -44 (4 or 6 yards from goal), provided the original position is farther outfield. The candidate reduces actual distance to that landing spot; it does not separately rewrite gross/net figures. The existing inside-20 return/no-return branch decides what happens next. Even draws retain genuine touchbacks; all non-touchback punts are unchanged. Terminal draw is reused, no new RNG call. The native thunk restores original EAX/EDX/EDI outputs and comparison flags before branching at 0x406FBD. To offset additional returnable punts, return-decision base 122 -> 110. Evaluate touchback rate, actual return frequency and net. No change to ratings or individual usage.

Updated code remains under the same two existing build switches -SimKickingTrial -SimDecisionTrial. Preserve preceding runtime and all saves; test two new same-seed seasons.


Second decision candidate: validated baseline for coaching

Both same-seed 272-game regular seasons completed and logged Active for all five sim modules. All 544 team-game rows per replica reconcile to player pass/sack and rushing counts. Results:
Metric                    Decision 2 A/B pooled    NFL 2022-25
Offensive plays/game      60.89                   62.38
Pass share (%)            53.20                   56.73
Pass completion (%)       66.54                   64.58
Yards/pass attempt        7.07                    7.05
Interceptions (%)         2.38                    2.25
Sacks/dropback (%)        7.00                    6.90
Rushing yards/attempt     4.43                    4.36
Points/team/game          24.17                   22.39
FG success (%)            84.63                   85.15
50+ FG share (%)          24.73                   23.10
4th attempts/team/game    1.72                    1.47
4th conversion (%)        66.08                   53.62
Gross punt yards          47.06                   47.29
Net punt yards            40.76                   41.65
Punt touchbacks (%)       6.17                    7.45
Punt return rate (%)      45.17                   43.15

Directional punts and kicking averages are credible. Preserve this test runtime as the fixed baseline for the coaching phase. Fourth attempts/third conversions, scoring and pace need eventual joint review; do not chase residual league means while the coach strategy and pass/rush mix remain uncalibrated. Grouped player outcomes are deferred until roles and injury effects are controlled.

First coaching crossover

2_CoachA.fra and 2_CoachB.fra are copies of the unchanged 1_PaceBase.fra 2026 Week 1 save. Only the five head-coach strategy fields in COCH (COPS=0) change. Each season has all 32 combinations of five two-level factors, one per club. A deterministic randomized assignment balances opening team strength and original coach values; the second save complements every factor for every team. Both preserve the original schedule, coach identities/coordinators, PLAY, TEAM, MOPT, DCHT, progression, injury state and runtime. Native CSV round-trip and free-list guard verify all modifications, 150/144 cells changed, all other tables byte-identical. Factor values:
COTR: 40 / 65 (offensive pass percentage)
COTA: 35 / 85 (offensive aggression)
CDTR: 35 / 65 (defensive pass percentage)
CDTA: 35 / 85 (defensive aggression)
CRBT: 50 / 90 (RB1 percentage)
No formation changes until separately controlled; switching alignment can change personnel/depth chart composition.

Sim each through Wild Card as 2_CoachEndA/B. Use club and opponent treatment exposure against game-level and team-level outcomes; complementary assignment allows within-club main-effect comparison. Include passing and rushing share/efficiency, sacks, defensive turnovers, points, total plays, RB workload share and injury/availability sensitivity. The identical opening injury state is a control, not identical injuries during simulation. Assess injury and depth-chart changes explicitly; repeat only where necessary. Do not use individual season leaders as a target yet. The initial pair does not establish causal coefficients for played-game logic.


Coach crossover results and native data consumers

The second completed seed was saved as ProgCareer27.fra instead of 2_CoachEndB; verified all 32 head-coach settings exactly match 2_CoachB and not A. Both seasons completed 272/272 matched games; 544/544 team-game pass/rush totals reconciled with BOFF each. Paired same fixture/opponent differences, independent five-factor assignments for both clubs. Estimates below are high-minus-low from a game-level model with own and opposing five factors; approximate team-clustered SE in parentheses, not definitive causal estimates after sim progression and injuries.

Metric                      COTR 40->65       COTA 35->85       CRBT 50->90
Actual pass share (pp)      +23.06 (0.34)     +0.39 (0.35)      +0.27 (0.36)
Plays/team/game             -2.57 (0.46)      +0.45 (0.45)      -0.43 (0.46)
Pass attempts/game          +11.95 (0.30)     +0.36 (0.30)      -0.10 (0.31)
Rush attempts/game          -15.30 (0.35)     -0.05 (0.35)      -0.47 (0.36)
Sack rate (pp)              -2.92 (0.24)      -0.18 (0.23)      +0.40 (0.24)
4th attempts/game           -0.42 (0.06)      +0.04 (0.06)      -0.18 (0.06)
HB1 share of HB carries     -0.61 (5.10)      +0.31 (5.12)      +14.57 (5.11)

QB availability: 26/32 opening QBs played >=15 games in each arm (23 clubs in both). HB1 >=15 games in 22/32 A and 27/32 B (20 both). PSNG.SEYR=0 and sgYY=1..32 (club ordinal), use sgmp games played, not PPGA or sgYY==1 filter. Games with opening QB >=75% of pass attempts and >=8 team attempts in both arms: 334 matched fixtures; COTR pass-share +23.20 pp, sack-rate -2.63 pp. Games opening HB1 recorded carries and HB group had >=5 in each arm: 412 pairs; CRBT +17.72 pp actual HB1 share. These are participation proxies rather than injury-only exclusion, and can condition on outcome. No individual player quality decisions from this experiment.

Opposing COTR increases own plays/game (+4.09), pass attempts (+1.76) and rushing (+2.26) via game-level possession/score interactions; therefore pace is not strictly independent of both clubs' offensive strategy. Own COTR reduces 3rd-down conversion (-3.76 pp) and 4th conversion (-8.79 pp, low-attempt games included as zero in that simple game-level model; season rates are preferable for final conversion targets). Other strategy effects on team outcomes are weaker and often noisy. Do not infer from the regression alone that defensive values are incorrectly implemented. Native mapping takes precedence.

Native coach mechanics are now detailed in Database/Research/Coaches/Coach Aggression.md. COTA directly adjusts scoring-zone run propensity, conditional short-yardage go decisions, and the score-sensitive two-point attempt choice. CDTA and CDTR are loaded by the quick-sim team initializer; a direct gameplay consumer is still unverified. Played-game callbacks load the two head-coach aggression values in raw 0..100 units into a script decision record, while quick sim uses 0..255. The played-game offensive script selects situational go-for-it, fake-kick, conversion and pass/other play groups at strict aggression thresholds. The loaded defensive script has no CDTA operand. See the mechanic reference for exact thresholds, context, instruction addresses and focused trace points.

Next use real-world coaching/playcalling baselines to estimate pass/rush and RB1 values, then validate league pace and efficiency jointly. Avoid using team season aggregate run percentage alone to infer offensive/defensive aggression. Need native and/or controlled direct-event evidence before changing those.


Pass-mix refinement and updated pace experiment

The 3_PassMix same-seed fixture increased each opening head-coach COTR by four, mean 52.625 -> 56.625. Both 272-game seasons completed with all current modules active; 544/544 play count reconciliations per season. Mean pass share 56.88% vs NFL 2022-25 56.73%; pass plays 34.79 vs 35.39; rush attempts 26.37 vs 26.98; plays 61.16 vs 62.38. YPA 7.06 vs 7.05, YPC 4.39 vs 4.36. Points 24.01/game, remains higher than 22.39. This validates selecting real-world team-specific pass percentages directly rather than applying a blanket offset. The 32 head coaches use official 2026 team stats; all 96 coordinators and special teams coaches now have independent historical or realistic generated COTR settings; see Database/Research/Coaches/TECHNICAL.md for 32-team inputs and native table ownership. The actual weighted NFL 2026 season-to-date pass share is 56.44%. New fixture 3_Coach2026 preserves all other seed fields and replaces the blanket test.

Pace midpoint candidate: native 0x4045E4..0x404647 performs three independent draws originally 0..9 inclusive. Prior trial raised center 5 to 6, giving average duration perturbation +1.5 sec on ordinary draws. Keep center 6 but change each RNG bound from 10 to 11 (three immediate operands, now 0..10 inclusive). Mean jitter becomes +1.0 second, midpoint between stock +0.5 and prior +1.5; endpoints -4..+6 span stock lower and prior upper, retain native independent lower/upper checks, 900-second quarters and hurry-up logic. Pinned 100-byte signature; all six bytes validated, ordinary duration means enumerated across 1,331 triples per base. All other trial modules retained. Expect roughly 1-2 additional plays/game, but remeasure with the real team profiles. Test 3_Coach2026 twice through Wild Card. No release staging yet.

Real head-coach profiles and midpoint pace results
------------------------------------------------
3_Coach2026A/B both completed 272 regular-season fixtures (544 team-games per run); every player pass/sack and rush total matched BTES. All 128 coach COTR values were unchanged from the individual-profile seed. The midpoint clock and all other sim candidates, including new-coach creation, logged Active. The next-season coach insert remains to be validated from a rollover save.

Metric                         A         B        NFL 2022-25
Plays/team/game               62.267    62.686     62.38
Pass plays/team/game          35.075    35.607     35.39
Rush attempts/team/game       27.191    27.079     26.98
Pass share (%)                56.33     56.80      56.73
Completion (%)                66.67     66.60      64.58
INT/attempt (%)                2.32      2.20       2.25
Sacks/dropbacks (%)            7.06      7.27       6.90
Passing yards/attempt          7.150     7.047      7.05
Rushing yards/attempt          4.414     4.358      4.363
Points/team/game              25.301    24.252     22.394
Pass TD/attempt (%)            5.368     5.250      4.361
Rush TD/attempt (%)            3.820     3.530      3.372

Pooled results: third downs 7,359/14,571 = 50.50% vs NFL 39.33%; fourth downs 1,157/1,777 = 65.11% vs 53.62%; 1.63 fourth attempts/team-game vs 1.47. Pass TDs 1.742/team-game vs 1.437; rush TDs 0.997 vs 0.910; this accounts for most excess scoring. FG 84.10%, attempts 1.85/team-game, gross punt 47.05, net 40.55, touchbacks 6.92%, returns 46.20%. Native red-zone TDs 2,128/3,334 = 63.83%. Hold pace, general pass/rush mix and overall gain changes while isolating third-down bias.

Native shared gain context: VA 0x403AA0, called only by completed-pass gain at 0x405721 and rush at 0x4086D2. The helper derives a base from the supplied team/trait inputs, then adds six times a score difference plus 40 when down index=2 (third down), minus 256 if the native scoring-zone drive latch is set; it clamps to 0..255. The stock third-down term adds 240 to the unclamped result. This strongly favors larger third-down gains in both paths; it neither directly promises conversion nor guarantees a given yardage. The scoring-zone latch and other down logic are separate. Third-down attempts are recorded by 0x407921 on regular event selection; conversions are credited by 0x403BE5 on first downs or 0x40532B on TD outcomes. Neither counter is edited.

Isolated candidate: replace the low byte of MOV EDI,28h at VA 0x403AD2 with zero, pinning the exact 114-byte surrounding control-flow span. Leave the same red-zone deduction, score/trait inputs, RNG draws, pass completion and gain routines, actual play/stat accounting, and all other downs intact. Build the established full candidate plus -SimThirdDownTrial. Compare two 3_Coach2026 seed seasons with all previous settings retained, especially third/fourth conversion, offensive TDs and points, general YPA/YPC, play count and pass share. Only promote if overall realism improves.

Third-down candidate results
----------------------------
4_ThirdDownA/B complete, each 272 fixtures and 544 reconciled team-game rows. Runtime logged the one-byte third-down candidate Active. The same opening coach profiles and schedule were used. Compared with the midpoint reference pair:

Metric                         Before    Third A   Third B   NFL 2022-25
Plays/team/game                62.48     62.515    61.967    62.38
Pass share (%)                 56.57     56.93     56.39     56.73
Completion (%)                 66.64     65.60     66.78     64.58
INT/attempt (%)                 2.26      2.27      2.23      2.25
Sacks/dropbacks (%)             7.17      7.22      7.03      6.90
Passing yards/attempt           7.10      6.611     6.909     7.05
Rushing yards/attempt           4.39      4.317     4.290     4.363
Points/team/game               24.78     22.754    24.331    22.394
Third-down conversions (%)     50.50     46.10     47.24     39.33
Fourth-down conversions (%)    65.11     61.55     64.37     53.62

Pooled third-down conversion 6,814/14,602 = 46.67%; fourth 1,252/1,989 = 62.95%. Four-down attempts rose to 1.83/team-game. Pass TD rates 4.905/5.291 vs NFL 4.361; rush TD 3.052/3.422 vs NFL 3.372. This removed part of the excess third-down conversion and scoring without losing pace, pass mix or sack calibration, but passing yardage is now low. Keep the neutral third-down bonus; next isolate contextual third-down completion and completed-pass yardage instead of broadly nerfing offense. NFL comparison is pooled full 2022-25 regular seasons, normalized per team-game or attempt; 2026 season-to-date is used for head-coach philosophy only.

Down-specific passing refinement
--------------------------------
The third-down pair averaged 66.19% completions and about 10.21 yards/completion; NFL 2022-25 is 64.58% and about 10.92 yards/completion. Lowering all completion chances would worsen the yards/attempt gap, while globally increasing yardage would also encourage third-down conversions. Separate the two levers.

1. At VA 0x409B15 the existing pass completion gate compares a 0..99 draw in EAX with the final rating-derived threshold in EDI. For down index 2 or 3 only, subtract 10 from EDI before the exact signed comparison. Both original branch destinations immediately replace EDI; no persistent input is changed. Existing interception/deflection/incompletion handling is unchanged; no new RNG draw.
2. At VA 0x406150 in the completed-pass-only routine (sole caller 0x409B3C), ESI and EDI are summed into the actual play gain before native field movement and scoring at 0x4050B0. Add two yards only for positive gains on first/second down and at field coordinate >= -30 (opponent 20 or farther). Negative gains, late downs and inside-opponent-20 gains stay native. Native field limits, scoring, penalties and stat recording remain responsible for the final outcome. This is a controlled compensation trial, not a guarantee of an exact +2 box-score gain after normal enforcement.

Exact 25-byte and 35-byte signatures with two guarded JMP spans. Preserve the previous neutral third-down context, existing sack/rush, kickoff/punt/FG, coach and pace candidates. Build with -SimDownPassTrial after -SimThirdDownTrial. Tests enumerate down contexts, completion thresholds and signed gains/field positions; compare two new same-seed seasons through Wild Card as 5_DownPassA/B.

Down-specific pass results and field-position refinement
-------------------------------------------------------
5_DownPassA/B both complete, 272 games and 544 matched team-game rows per arm, runtime Active.

Metric                       A         B       NFL 2022-25
Plays/team-game             62.763    63.044    62.38
Pass share (%)              55.70     55.83     56.73
Completion (%)              63.94     63.30     64.58
INT/attempt (%)              2.35      2.52      2.25
Sacks/dropbacks (%)          6.83      7.04      6.90
Passing yards/attempt        7.165     7.100     7.05
Rushing yards/attempt        4.402     4.329     4.363
Points/team-game            24.438    24.781    22.394
Third conversions pooled    43.42               39.33
Fourth conversions pooled   61.81               53.62

The down-specific compensation restored passing YPA, reduced third-down conversions by 3.25 percentage points, but raised scoring. Pooled rush TDs 0.908/team-game vs NFL 0.910; pass TDs 1.714 vs NFL 1.437. Red-zone drive TD rate in Madden 60.97%, with 3.057 red-zone visits/team-game. FG attempts 2.053 vs 1.989; makes 1.731 vs 1.694. Excess scoring is principally passing TDs, not rush TDs or kicking.

Scoring summary BSCS.SSTY=0 pass TD, 1 rush TD; SSPY is scoring play yardage. Counts exactly reconcile to BOFF. Compare touchdown distances to public NFLverse play-by-play (https://github.com/nflverse/nflverse-data/releases/tag/pbp, 2022-25 REG, 2,174 team-games, TD type via pass_touchdown/rush_touchdown and distance via yardline_100). Counts match the source player season totals.

Passing TDs                   Before down-pass   Down-pass    NFL
1-20 yards/team-game          1.183              1.198        1.013
21+ yards/team-game           0.486              0.517        0.424
NFL counts 2,203 short, 921 long; rush 1,719 short, 259 long. NFL pass completion inside or on the 20: 5,398/9,903 = 54.51%; outside: 40,861/61,818 = 66.10% (PBP pass_attempt excluding sack and spike, regular-season count; not a franchise-specific direct observation). No raw PBP retained. Both pass TD ranges are inflated.

Next candidate reuses the exact validated hooks; red-zone (at opponent 20 or closer) completion threshold -8 on all downs, first/second down outside the 20 +4, existing third/fourth -10 retained. Early positive gains outside opponent 20 get +2 if <15 yards, +1 if 15-29, zero if >=30, rather than +2 for all positives. This aims to maintain overall passing efficiency while making red-zone passing harder and avoiding additional explosive gain inflation. Not a direct TD coefficient or a scoring record edit. Build full profile with -SimFieldPassTrial and compare 6_FieldPassA/B from 3_Coach2026. Fourth-down strategic tuning is separate.

Field-position passing results and long-gain refinement
-------------------------------------------------------
6_FieldPassA/B both completed all 272 fixtures, 544 team-games reconciled per save, with the field-position runtime Active.

Metric                        A         B        NFL 2022-25
Plays/team-game              62.642    62.836     62.38
Pass share (%)               55.96     55.80      56.73
Completion (%)               64.23     64.18      64.58
INT/attempt (%)               2.61      2.68       2.25
Sacks/dropbacks (%)           7.15      7.34       6.90
Pass yards/attempt            7.373     7.232      7.05
Rush yards/attempt            4.321     4.267      4.363
Points/team-game             23.868    22.926     22.394
Third conversion pooled      41.78                39.33
Fourth conversion pooled     60.29                53.62

Short passing TDs 1,070/1,088=0.983 per team-game (NFL 1.013); 21+ passing TDs 565/1,088=0.519 (NFL 0.424). Total pass TD 1.503 vs 1.437; rush TD 0.920 vs 0.910. Red-zone drive TD rate 1,841/3,339=55.14%. FGs 2.123 attempts and 1.816 makes vs NFL 1.989/1.694. The red-zone fix brought short TDs and completion into reasonable range, but long passing TDs and yards per attempt remain high. Keep field-position completion and early gain context.

Long-gain candidate: after the existing field-position early gain bonus, only outside the opponent 20 and for completed gains >15, subtract floor((gain - 15 + 2)/5): about 20% of yards above 15, rounded to nearest yard. Examples late-down native totals 15->15, 20->19, 30->27, 50->43. Short and red-zone gains unchanged; apply before native field movement, not a stat edit. The same existing gain JMP and exact signature are reused, with ECX/EDX preserved around integer division. Separately move the conditional interception additive 2->0 (stock 10); clipped rating-driven probability and original RNG remain. Build -SimLongPassTrial after -SimFieldPassTrial. Compare 7_LongPassA/B through Wild Card from the unchanged opening seed.

Long-pass calibration results and acceptance bands
-------------------------------------------------
7_LongPassA/B complete, 272 regular-season games and 544 matched team-game rows per arm; both long-pass and interception candidates Active.

Metric                         A         B       NFL 2022-25
Plays/team-game               63.270    63.051     62.38
Pass share (%)                55.80     55.92      56.73
Completion (%)                64.34     64.30      64.58
INT/attempt (%)                2.27      2.21       2.25
Sacks/dropbacks (%)            7.25      6.94       6.90
Passing yards/attempt          7.062     6.907      7.05
Rushing yards/attempt          4.205     4.306      4.363
Points/team-game              22.884    22.482     22.394

Pooled: third conversions 5,787/13,706=42.22%, fourth 1,215/2,005=60.60%, fourth attempts 1.843/game. Short/long pass TDs 1.009/0.347 per team-game vs NFL 1.013/0.424. Total passing TDs 1.357 vs 1.437 and rushing 0.899 vs 0.910. FG attempts 2.2895/game, makes 1.945, accuracy 84.95%; punts 3.198/team-game vs NFL 3.865, gross 47.16, net 40.70. NFL punt count 8,403 and FG attempts 4,325 in 2,174 team-games, from existing NFLverse regular-season player data. Current scoring and core efficiency are near target. Excess fourth attempts and FG attempts together explain most of the punt-volume gap. Long gain reduction was directionally correct but overshot the 21+ yard TD count; ease from 20 to 12.5 percent of gain above 15.

Acceptance bands for multi-season pooled league averages: +/-3% relative for play volume, pass/rush volume and YPA/YPC; +/-5% relative for scoring, passing/rushing TDs, sacks and punt gross/net efficiency; +/-2 percentage points for completion, pass share and third conversion; +/-3 points for fourth conversion, red-zone TD and FG accuracy; +/-10% relative for less frequent events including INT, fumbles, fourth attempts and long FG attempts. Avoid excessive tuning around sampling variation. Individual teams/seasons may differ.

Next drive-decision candidate: ordinary discretionary fourth-down run gate 110-18*Y -> 85-13*Y (1-6 yards: 72,59,46,33,20,7 percentage points); still eligible when native standing field/range conditions hold. This scales down short attempts more than long. Discretionary FG gate KPR-34*F-408 -> KPR-34*F-460, retaining eligibility from opponent 45 and native automatic nearer FG path. When this discretionary FG chance misses, the separate native pass fallback at 0x407B7C changes its 0..99 comparison from <50 to <25, allowing more punts instead of an automatic pass. Existing score/clock, fourth-down late desperation, kick-accuracy, punt direction and field position remain native. Long completed gains above 15 outside opponent 20 use rounded one-eighth excess reduction, leaving prior field/third-down completion and interception settings unchanged. Test -SimDriveDecisionTrial and 8_DriveDecisionA/B from 3_Coach2026. This is not a hard-coded possession quota; review actual distribution and conversion.

Coach aggression integration
----------------------------
Sol's independent native research (Database/Research/Coaches/Coach Aggression.md) confirmed COTA consumers in played and simulated football. The original quick-sim COTA-dependent fourth-down branch is conditional (latched scoring zone, trailing by >3, Q<4, <5 to go), consistent with the prior crossover's weak overall effect. The ordinary discretionary gate at 0x4079C7 had no coach dependency. The new trial carries the head coach's existing scaled aggression from game context team index*0x251C+0x54 into the ordinary 85-13*Y threshold: add floor((A(COTA)-166)/4), with A=ceil(255*COTA/100). At COTA65 the additional term is zero; COTA49 gives -10, COTA87 gives +14. Same RNG draw, original distance/field and clock controls; original score-sensitive COTA branch and played-game code remain intact. Exact five-byte JMP at 0x4079F3 emulates the displaced subtraction and stack cleanup, preserving EAX draw and ECX; return at native comparison. No direct conversion bonus from aggression.

Opening staff COTA: 32 real 2026 head-coach profiles (49..87, mean64.94), 19 assistants with actual last NFL head-coach stint, and 77 stable generated profiles. See Database/Research/Coaches/TECHNICAL.md for exact evidence and formula. New fictional and retired-player insert hooks also set COTA 45..90 using separate deterministic triangular draws keyed to ID and available name, in addition to COTR. Native COTA insert arguments +0x98/+0x50, respectively, and existing rows unaffected. CDTA now uses neutral 50 in every current and unassigned source coach row, and the native two new-coach creation routines already use 50. No other coaching field changed. The source and three installed archive copies are synchronized, and the new 8_CoachAgg2026 fixture preserves all previous seed fields except 124 changed COTA cells. Build -SimCoachAggressionTrial after -SimDriveDecisionTrial. Test 8_DriveDecisionA/B from 8_CoachAgg2026, not the old seed. Native generated coach insertion still requires a saved offseason rollover.

Coach aggression / decision results
----------------------------------
User saved this pair as 9_DriveDecisionA/B, both verified against 8_CoachAgg2026 (all 128 coach name, COTR, COTA, CDTA tuples identical; CDTA 50). Each completed 272 regular-season games and all 544 team-game rows reconciled. Native coach-aware discretionary choice, new-coach profiles and one-eighth compression all logged Active.

Metric                       A          B       NFL 2022-25
Plays/team-game              62.864     62.809    62.38
Passing share (%)            55.86      55.69     56.73
Completion (%)               64.83      64.70     64.58
INT/attempt (%)               2.06       2.17      2.25
Sacks/dropbacks (%)           7.05       7.19      6.90
Passing yards/attempt         7.169      7.116     7.05
Rushing yards/attempt         4.384      4.317     4.363
Points/team-game             22.963     22.706    22.394

Pooled third conversions 5818/13681 = 42.53%; fourth 1026/1696 =60.50%; fourth attempts 1.559 per team-game (within relative 10%); red-zone TDs 1818/3367 =54.00%. Short/long pass TDs 0.973/0.385 per team-game vs NFL 1.013/0.424, within +/-10% by distance. Pass TD 1.358 vs1.437 (marginally below +/-5%), rush TD 0.935 vs0.910. FG attempts 2.218 versus1.989 (11.5% above); punts 3.459 versus3.865 (10.5% below). Gross/net punt 46.65/40.44, FG 87.07%; acceptable. FG distance breakdown (team-game; native categories <30/30-39/40-49/50+): 0.599/0.667/0.532/0.419. NFL from player-season FG made+missed excluding blocked: 0.428/0.540/0.538/0.444. Long FG absolute rate is acceptable; lower share reflects too many short FGs. Do not simply lower long-kick range again.

Final focused late-down candidate retains all established coach, field, red-zone and long gain settings. Third-down completion threshold -13 (was -10), fourth -22 (was -10), preserving early and red-zone modifiers. Existing rush half-yard parity hook omits its extra yard on third/fourth only: native context pointer at [ESP+3Ch] is loaded into scratch EDI before the existing flag branch, with EDI overwritten by the original gain at return. No change to filled/stuffed run paths, normal-down yardage, rating inputs, RNG or actual conversion accounting. Aim to bring 42.53 and 60.50 conversions toward 39.33 and 53.62 without disturbing core averages. Build -SimLateDownTrial and test 10_LateDownA/B from 8_CoachAgg2026 (neutral CDTA).

Late-down calibration result (candidate frozen for career validation)
--------------------------------------------------------------------
10_LateDownA/B each completed all 272 regular-season fixtures with 544 reconciled team-game records and all 128 coach identities and philosophy settings unchanged from 8_CoachAgg2026 (CDTA=50). Runtime logs confirmed the final late-down, coach personality and other sim patches active.

Metric                     A/B pooled    NFL 2022-25
Plays/team-game                 63.11       62.38
Pass plays/team-game            35.24       35.39
Rush attempts/team-game         27.87       26.98
Pass share (%)                  55.84       56.73
Completion (%)                  63.52       64.58
INT/attempt (%)                  2.22        2.25
Sacks/dropbacks (%)              7.19        6.90
Passing yards/attempt            7.03        7.05
Rushing yards/attempt            4.26        4.36
Points/team-game                21.60       22.39
Third conversion (%)            39.83       39.33
Fourth conversion (%)           55.66       53.62
Fourth attempts/team-game        1.607       1.466
Red-zone TD (%)                 52.48       ~57
Pass TD/team-game                1.284       1.437
Rush TD/team-game                0.842       0.910
FG attempts/team-game            2.244       1.989
FG accuracy (%)                 85.54       85.15
50+ yard FG attempts/team-game   0.450       0.444
Punts/team-game                  3.650       3.865
Gross/net punt yards          46.86/40.59   47.29/41.65

Exact pooled third and fourth counts 5426/13623 and 973/1748; 1695 red-zone TDs/3230 trips. 1397 pass TDs and 916 rush TDs; short/long passing TD split 983/414 (0.903/0.381 per team-game). Field-goal makes 2089/2442 attempts. Core efficiency, pass share and late-down rates now in the chosen bands. Rush attempt volume is marginally above the +/-3% band, passing/rushing TDs remain below target, red-zone TD rate low, FG attempts high, and punts a little low. Freeze the existing test candidate rather than chase single-season noise. Next validate generated coaches in a saved rollover, then long-run stats against aging/rookie/progression distributions; no installer promotion implied.

Coach rollover verification
---------------------------
10_Coach2027 is season 1 Training Camp (SEWT=200), advanced from 10_LateDownB. All 128 existing coach IDs, names, COTR, COTA, CDTR and CDTA retained their values. Four new retired-player coach rows were created in-game:

Coach             COTR    COTA    CDTA
M.Stafford          62      85      50
G.Van Roten         57      74      50
T.Williams          58      66      50
T.Kelce             55      54      50

All 132 coaches had CDTA=50. Retired-player creation is confirmed; the separate fictional replacement insertion still requires long-career observation.

Individual production validation (1_PlayerStat / 1_PlayerEndA/B)
----------------------------------------------------------------
Both arms completed 272 matching fixtures and 544 team-game rows. All 128 opening coach COTR/COTA/CDTA/CRBT values persisted. Aggregate native per-game BOFF/BDEF/BOLN/BKIC/BKPR records with SEYR=0, SEWT=25, signed-decode yards at native bit width; include players added by CPU midseason. NFL raw reference: NFLverse stats_player_reg_2022..2025.csv cached under Rosters/Working Data/CareerStats with source receipt; 2025 kickoff separate due to rule change. This is player distribution, not a claim that NFL and Madden every stat have identical definitions. Real NFL 2022 is one cancelled game short. Below counts are A/B then per-season NFL mean, with thresholds in player units; sums and maxima are likewise A/B and NFL mean.

gaat attempts sum [17458, 17650] 17870.8 max [566, 591] 652.2 counts [(200, [33, 33], 35.75), (400, [29, 25], 19.75), (500, [14, 13], 11.75), (550, [4, 8], 7.75), (600, [0, 0], 2.5)]
gacm completions sum [11269, 11289] 11544.2 max [393, 416] 441.0 counts [(200, [32, 30], 27.25), (300, [26, 18], 16.75), (350, [7, 9], 9), (400, [0, 1], 3)]
gaya passing_yards sum [124164, 124025] 125967.2 max [4403, 4698] 4874.8 counts [(2000, [32, 30], 29.25), (3000, [27, 24], 19), (3500, [17, 15], 15), (4000, [3, 6], 7.75), (4500, [0, 1], 3.25), (5000, [0, 0], 0.25)]
gatd passing_tds sum [714, 712] 775.2 max [32, 31] 41.5 counts [(15, [25, 22], 24), (20, [16, 16], 17.5), (25, [8, 7], 11), (30, [2, 3], 4.25), (35, [0, 0], 2.5), (40, [0, 0], 1.25)]
gain passing_interceptions sum [435, 393] 401.5 max [18, 18] 17.2 counts [(10, [23, 17], 15.25), (15, [9, 6], 2.5), (20, [0, 0], 0.25)]
guat carries sum [907, 875] 2290.5 max [74, 85] 146.0 counts [(50, [5, 5], 15.25), (100, [0, 0], 4), (150, [0, 0], 1)]
guya rushing_yards sum [5326, 5383] 10093.2 max [809, 1019] 864.5 counts [(200, [8, 6], 16.5), (400, [3, 4], 6.75), (600, [1, 1], 2.75), (800, [1, 1], 1)]
guat carries sum [12822, 12632] 11796.5 max [377, 379] 324.2 counts [(100, [53, 55], 46.5), (150, [42, 41], 33), (200, [28, 27], 22.25), (250, [20, 13], 9.25), (300, [7, 7], 3.25)]
guya rushing_yards sum [55955, 55025] 50949.5 max [2009, 1941] 1684.5 counts [(500, [50, 49], 40.25), (750, [33, 30], 28.5), (1000, [21, 20], 15), (1250, [11, 10], 4.75), (1500, [5, 7], 2), (1750, [3, 1], 0.5)]
gutd rushing_tds sum [413, 402] 360.0 max [17, 17] 17.2 counts [(5, [40, 36], 30.5), (8, [22, 21], 14.5), (10, [10, 9], 9), (15, [3, 3], 2)]
gcca receptions sum [1570, 1594] 2392.5 max [79, 72] 90.8 counts [(20, [33, 32], 46), (40, [15, 16], 16.5), (60, [3, 3], 4.75)]
gcya receiving_yards sum [13674, 13558] 17592.8 max [673, 669] 712.0 counts [(250, [22, 26], 24.5), (500, [6, 3], 3.25), (750, [0, 0], 0.5)]
gcca receptions sum [6757, 6730] 6387.0 max [106, 109] 129.8 counts [(40, [74, 71], 62.25), (60, [48, 38], 37.5), (80, [16, 13], 16), (100, [1, 2], 7.75), (120, [0, 0], 1.25)]
gcya receiving_yards sum [86278, 85676] 80398.0 max [1730, 1579] 1777.2 counts [(500, [75, 73], 64.75), (750, [50, 41], 36.75), (1000, [19, 18], 22), (1250, [5, 5], 6.75), (1500, [1, 1], 2.5)]
gctd receiving_tds sum [534, 511] 486.0 max [16, 15] 14.5 counts [(5, [45, 47], 39.25), (8, [14, 17], 13.5), (10, [9, 6], 5.25), (15, [2, 1], 0.25)]
gcca receptions sum [2725, 2729] 2700.8 max [106, 90] 115.5 counts [(30, [39, 38], 35.25), (50, [26, 28], 18.5), (70, [11, 12], 6.75), (90, [1, 1], 2)]
gcya receiving_yards sum [23020, 23321] 27605.2 max [912, 878] 1197.8 counts [(300, [32, 33], 35.75), (500, [22, 23], 18.25), (750, [5, 3], 6.25), (1000, [0, 0], 1.5)]
gctd receiving_tds sum [116, 128] 194.8 max [8, 8] 11.0 counts [(4, [10, 15], 19), (6, [3, 6], 8), (8, [1, 1], 2.5), (10, [0, 0], 1.5)]
gdta tackles sum [25893, 25683] 33575.8 max [164, 197] 167.5 counts [(60, [150, 148], 162.25), (80, [80, 79], 86.25), (100, [45, 42], 42), (120, [16, 13], 19.75), (150, [2, 3], 4)]
glsk def_sacks sum [1368, 1262] 1318.0 max [18, 16] 19.5 counts [(5, [127, 109], 89.5), (8, [41, 38], 36.5), (10, [16, 9], 19.25), (15, [2, 1], 3.5), (20, [0, 0], 0.25)]
gsin def_interceptions sum [435, 396] 403.8 max [7, 7] 7.8 counts [(3, [61, 46], 43.5), (5, [12, 8], 8), (7, [1, 2], 1.25), (10, [0, 0], 0)]
gdpd def_pass_defended sum [2449, 2533] 2335.5 max [20, 17] 20.2 counts [(5, [230, 235], 197), (10, [58, 65], 49.75), (15, [5, 4], 9.75), (20, [1, 0], 0.5)]
glff def_fumbles_forced sum [349, 328] 414.2 max [5, 6] 5.5 counts [(2, [84, 71], 80), (4, [7, 4], 7.5), (6, [0, 1], 0.75)]
gdtl def_tackles_for_loss sum [1504, 1432] 2386.0 max [20, 20] 24.0 counts [(5, [140, 127], 190.25), (10, [23, 25], 45.25), (15, [3, 2], 11), (20, [1, 1], 1.75)]
gkfa fg_att sum [1198, 1193] 1080.5 max [51, 54] 45.0 counts [(20, [32, 32], 31), (30, [29, 30], 20.5), (40, [10, 12], 3.25)]
gkfm fg_made sum [1054, 1045] 919.8 max [47, 49] 39.5 counts [(20, [32, 31], 27.75), (30, [21, 23], 10.5), (35, [11, 11], 3.5), (40, [4, 3], 1)]
gpat pt_att sum [2001, 1980] 2098.5 max [80, 84] 93.8 counts [(40, [32, 32], 30.5), (60, [19, 20], 19), (80, [1, 2], 3.5), (100, [0, 0], 0)]
gpya pt_yards sum [92791, 92621] 99256.2 max [3706, 4076] 4540.5 counts [(2000, [32, 32], 29.75), (3000, [13, 11], 16), (4000, [0, 1], 2.25)]
grka kickoff_returns sum [2388, 2367] 1148.2 max [81, 71] 41.2 counts [(10, [62, 67], 44.5), (20, [45, 46], 13.75), (30, [32, 31], 5), (40, [29, 27], 1.25)]
grky kickoff_return_yards sum [57245, 56030] 28972.2 max [1950, 1675] 1127.2 counts [(250, [63, 67], 41.5), (500, [40, 42], 15.75), (1000, [28, 23], 1.5)]
grpa punt_returns sum [886, 835] 906.5 max [39, 39] 35.5 counts [(10, [36, 37], 36.75), (20, [21, 17], 21), (30, [4, 3], 4.25), (40, [0, 0], 0.25)]
grpy punt_return_yards sum [9666, 8986] 8715.0 max [472, 444] 411.0 counts [(200, [21, 17], 17.5), (300, [9, 8], 7.5), (500, [0, 0], 0)]
grkt special_teams_tds sum [22, 15] 18.5 max [2, 2] 1.8 counts [(1, [19, 14], 16.5), (2, [3, 1], 2)]
QB A starter 32 {'gaat': 14158, 'gatd': 597, 'gaya': 101942, 'gacm': 9213} backup {'gaat': 3300, 'gatd': 117, 'gaya': 22222, 'gacm': 2056} starter 16+/17 games 28 27 TD rate 0.04216697273626219 0.035454545454545454
QB B starter 32 {'gaat': 13284, 'gatd': 568, 'gaya': 95200, 'gacm': 8648} backup {'gaat': 4366, 'gatd': 144, 'gaya': 28825, 'gacm': 2641} starter 16+/17 games 20 18 TD rate 0.042758205359831374 0.03298213467704993
Madden pos share gcca {'FB': 0.0198, 'HB': 0.1401, 'LT': 0.0008, 'RT': 0.0003, 'TE': 0.2416, 'WR': 0.5974}
NFL pos share receptions {'CB': 0.0008, 'DB': 0.0, 'DE': 0.0, 'DT': 0.0, 'FB': 0.0054, 'G': 0.0001, 'LB': 0.0001, 'OLB': 0.0, 'OT': 0.0002, 'QB': 0.0006, 'RB': 0.2069, 'SAF': 0.0, 'TE': 0.2335, 'WR': 0.5523}
Madden pos share guat {'FB': 0.0429, 'HB': 0.8375, 'P': 0.0001, 'QB': 0.0586, 'TE': 0.0476, 'WR': 0.0133}
NFL pos share carries {'CB': 0.0, 'DB': 0.0001, 'FB': 0.0022, 'K': 0.0, 'LB': 0.0001, 'P': 0.0003, 'QB': 0.1562, 'RB': 0.8043, 'SAF': 0.0002, 'TE': 0.0069, 'WR': 0.0295}
OL A pancake/sacks 7153 1367 leader 72 QB season leaders TD [(32, 'Kirk Cousins', 498), (31, 'Brock Purdy', 439), (28, 'Josh Allen', 463), (27, 'Joe Burrow', 551), (27, 'Bo Nix', 543), (26, 'Jared Goff', 496)]
OL B pancake/sacks 7195 1242 leader 74 QB season leaders TD [(31, 'Lamar Jackson', 473), (30, 'Joe Burrow', 579), (30, 'Geno Smith', 493), (29, 'Matthew Stafford', 520), (26, 'Trevor Lawrence', 497), (26, 'C.J. Stroud', 577)]
NFL 2025 kickoff stats [('kickoff_returns', 2076.0), ('kickoff_return_yards', 53869.0), ('punt_returns', 827.0), ('punt_return_yards', 8453.0)]
PRIMARY A [(15698, 643, 0.041), (1760, 71, 0.0403)] backup attempt share 0.10081338068507274
PRIMARY B [(14977, 609, 0.0407), (2673, 103, 0.0385)] backup attempt share 0.15144475920679887

The core distribution finding is top-end compression: excessive midrange passing/receiving and sacks, too few elite high-volume seasons. QB season-leading passers vs others show only a modest TD-rate gap; opening QB1 vs backups have a larger gap but depth changes are not all injury-driven. QB rushing remains low even after allowing for kneels (2026 NFL 209-game PBP reference had 0.794 kneels and 1.797 recorded scrambling rushes per team-game). HB rushing is overallocated, TE and FB carries greatly overrepresented, and HB receiving underallocated. WR/TE receiving volume needs allocation and yardage/TD efficiency review, not a league-level blanket increase. OL blocking stats are game-internal and do not have a like-for-like standardized public NFL career ledger. Before changing passing/defensive engine coefficients, separate stat opportunity distribution, actual QB play, assigned depth, ratings and injuries. For coach carry split evidence see Database/Research/Coaches/TECHNICAL.md. No runtime or release edits made for this pass.


Generated coach carry split extension (test only)
--------------------------------------------------
Retired-player native INSERT includes CRBT at SQL-entry stack +a8 (saved-stack +cc); write the independently hashed 55..100 RB1 preference, preserving all native non-philosophy inputs. Fictional replacement INSERT at 721542 omits CRBT entirely: exact stock encoded query at 864b08 has 22 fields; guard full query plus caller ADD ESP,60h. The wrapper forwards all original 22 values through the existing native cdecl SQL function with one additional TBRC byte argument, preserving original stack cleanup and EAX result; no extra installed file or altered carry selection logic. Full offline regression and 511-ID personality distributions passed; actual fictional and retired insert readback must be tested at rollover. Test-only runtime A2CA32DFBC106C0DCB12103EBF1260260E87C026723DD8BC5EB9D478EF62D886; previously approved stage remains unchanged. The new matched 2_PlayerRB seed isolates coach CRBT from other stat changes; compare two Wild Card outcomes before promoting.


Native individual opportunity allocation (read-only discovery)
-------------------------------------------------------------
The individual audit points to opportunity distribution separately from outcome generation. Verified decoded Patch 6 image: 0x4081DD (passing) and 0x4081F7 (rushing) call common builder 0x407EE0. It reads six-byte slot rows (formation index, position, depth, base weight, signed override), resolves the player in 0x403DD0, and builds three cumulative probability vectors (0x407FAC..0x408040). Selection helper 0x404000 draws 0..255 against the normalized cumulative weights, then resolves selected position/depth. Skill vector 0x89AAA0 loads the 22 original player fields; 0x403E40 maps 0..99 to 0..255. 0x403F20 applies position-dependent trait adjustments/clips. In the builder, candidate weight is max(0, base + trunc((adjusted trait - context anchor)*candidateCount/20)), unless a nonnegative slot override is present. The native cumulative normalization preserves the selection budget, not guaranteed downstream statistical totals.

Passing rows at VA 0x894524:
Option   Formation   Position   Depth   Base
WR1      0           3          0       29
WR2      0           3          1       27
TE1      0           4          0        8
HB1      0           1          0        8
WR3      1           3          2       15
FB1      0           2          0        7
WR4      1           3          3        5
WR5      1           3          4        3

Context trait/anchor triples at 0x89450C: PCTH/192, PCTH/226, PSPD/198 (native 0..255 units). 0x404F30 chooses among context distributions using down and required distance, before 0x4094DD returns selected target into the passing outcome routine. Increase the relative influence of receiver ratings and redistribute base weights rather than changing roster ratings or fabricating receptions. Passing probability, actual gain and touchdown posting still consume the selected receiver, so team-level benchmarks must be checked again.

Rushing rows at 0x89456C: HB1 base21, HB2 base13, FB1 base8, QB1 base5. Trait anchors at 0x894554: PBTK/212, PACC/210, PSPD/211. CRBT overrides the eligible HB1/HB2 aggregate in 0x408060..0x4081CB; no direct TE row in this four-row table, so observed TE carries may arise from personnel/positional substitution or another path. Trace QB pressure/scramble path separately before modifying the weight. Defensive builders 0x408225/0x40823F/0x408259/0x40828E/0x4082A8/0x4082C1/0x4082DF use separate front/context rows and trait anchors; exact attribution to tackles/sacks/interceptions still needs call-path verification. Avoid global changes to the common builder without filtering the intended table. No files altered in the live game by this inspection.

First combined individual allocation trial
------------------------------------------
Build the complete simulation profile with Gameplay/Build-Test.ps1 -Release -SimPlayerAllocationTrial. The optional trial flag is NOT included in the approved release pin. Test from 2_PlayerRB with the already patched coach split; compare two Wild Card saves to 1_PlayerEndA/B. No opening player ratings, depth assignments, pace, completion gates, rush gain, kicking range or other team-level rules have been changed.

Receiver base weights in native row order:
WR1 29->36; WR2 27 unchanged; TE1 8 unchanged; HB1 8->18;
WR3 15->10; FB1 7->1; WR4 5->3; WR5 3->1.
Rushing HB1 21 and HB2 13 unchanged (CRBT preserves the split);
FB1 8->2; QB1 5->12. The native skill anchors and eligibility remain.

At 0x407F75 guard the original 43-byte builder span and replace only the original 11-byte trait-deviation multiplication. The scoped trampoline scales signed deviations by 3/2 for WR catching contexts (context indices 0/1 only) and native pass-rush/front selection rows at 0x89459C..0x89462D; other defensive selection rows at 0x894648..0x894743 by 5/4. All other callers, contexts, base weights and normalization remain stock. Skill-based selection may change which player produces an outcome, including indirect completion, sack and touchdown rate changes. Defense selectors 0x404BC0 and 0x404A70 have exact position/depth pools; sack posting at 0x40A4DC uses the 0x404BC0 pass defender. No rewrite to the actual event scoring.

Kickoff return concentration: NFL 2025 leading returner accounted for 47.5% of each team's kick returns on average; many Madden teams produced a single 40+ returner. 2026 NFL kickoff returns 4.141 and 106.311 return yards per team-game (209 complete games); Madden 4.37 and 104.1, so do not change total return volume. Native kickoff selector at 0x4062FB calls 0x403DD0 with formation 4, position 21, depth 0. Formation 4 has a distinct KR2 slot at 0x89445A. Hook this exact call to draw 0..99 from native game RNG: 30% select depth 1, fallback to primary if null/sentinel; original touchback/return/yardage scoring retained. Extra RNG draw affects event sequence but not the intended return probability. Punt-return distribution is already reasonable; leave alone.

All changes target real opportunity allocation. Elite QB passing attempts are chiefly team play mix and availability, so QB depth and injury frequency are not manipulated here. Passing TD count, red-zone conversion, FG volume and tackle counting need review after the combined first-pass result, not post-hoc stat inflation. 2026 NFL FG attempts 2.11 and punts 3.742 per team-game, making the current overall kicking volume closer to the latest season than the four-year pooled reference. Compare player milestone counts and league metrics for all positions; not a claim that each remaining discrepancy is already fixed.

Combined player allocation result (2_PlayerRB / 2_PlayerEndA/B)
---------------------------------------------------------------
Both normal 272-game regular seasons completed; each had 544 reconciled BTES/BOFF rows; allocation and coach personality modules were Active. Runtime SHA256 8F61C52A25FA67A1E92B6F2B89C6819D7897D52DDF70CDF5F897EBFF7B17F8F5. All 128 coach profiles persisted in A; B changed only CCID24 J.Minter CRBT92->90. Do not silently assume 100 is supported by the user-facing slider; inspect why the native write clamped this one coach. Other values retained. Opening roster and schedule matched. Team/game A/B averages: plays 62.346/62.711; pass share 55.55/55.52%; completion 64.70/64.69%; INT 2.47/2.07%; sacks 7.27/7.03%; YPA 7.114/7.017; YPC 4.432/4.393; PPG 22.415/22.022; FG 84.53/85.74%. Pooled third 5363/13174=40.71%; fourth 901/1624=55.48%. Red zone 1802/3360=53.63%. All principal team metrics remain close; red-zone scoring still modestly low. Raw individual results (A/B counts followed by NFL 2022-25 mean, except kickoff compare latest rules):
gaat attempts sum [17414, 17542] 17870.8 max [575, 594] 652.2 counts [(200, [36, 35], 35.75), (400, [24, 27], 19.75), (500, [11, 11], 11.75), (550, [3, 3], 7.75), (600, [0, 0], 2.5)]
gacm completions sum [11276, 11372] 11544.2 max [416, 404] 441.0 counts [(200, [27, 31], 27.25), (300, [20, 19], 16.75), (350, [5, 7], 9), (400, [1, 1], 3)]
gaya passing_yards sum [124003, 123389] 125967.2 max [5029, 4469] 4874.8 counts [(2000, [31, 30], 29.25), (3000, [23, 23], 19), (3500, [13, 14], 15), (4000, [5, 4], 7.75), (4500, [1, 0], 3.25), (5000, [1, 0], 0.25)]
gatd passing_tds sum [727, 739] 775.2 max [31, 32] 41.5 counts [(15, [25, 25], 24), (20, [16, 22], 17.5), (25, [8, 11], 11), (30, [1, 2], 4.25), (35, [0, 0], 2.5), (40, [0, 0], 1.25)]
gain passing_interceptions sum [427, 364] 401.5 max [18, 17] 17.2 counts [(10, [22, 12], 15.25), (15, [4, 3], 2.5), (20, [0, 0], 0.25)]
guat carries sum [2592, 2672] 2290.5 max [130, 154] 146.0 counts [(50, [22, 25], 15.25), (100, [5, 7], 4), (150, [0, 1], 1)]
guya rushing_yards sum [13678, 14425] 10093.2 max [1450, 1644] 864.5 counts [(200, [23, 26], 16.5), (400, [13, 13], 6.75), (600, [5, 7], 2.75), (800, [3, 3], 1)]
guat carries sum [11994, 12001] 11796.5 max [392, 324] 324.2 counts [(100, [49, 49], 46.5), (150, [35, 38], 33), (200, [28, 27], 22.25), (250, [16, 16], 9.25), (300, [5, 7], 3.25)]
guya rushing_yards sum [51426, 50513] 50949.5 max [2156, 1473] 1684.5 counts [(500, [41, 42], 40.25), (750, [32, 31], 28.5), (1000, [21, 20], 15), (1250, [8, 7], 4.75), (1500, [1, 0], 2), (1750, [1, 0], 0.5)]
gutd rushing_tds sum [387, 375] 360.0 max [17, 17] 17.2 counts [(5, [36, 35], 30.5), (8, [23, 17], 14.5), (10, [12, 11], 9), (15, [2, 1], 2)]
gcca receptions sum [2392, 2264] 2392.5 max [107, 91] 90.8 counts [(20, [32, 37], 46), (40, [27, 26], 16.5), (60, [22, 17], 4.75)]
gcya receiving_yards sum [20626, 19169] 17592.8 max [922, 894] 712.0 counts [(250, [31, 29], 24.5), (500, [20, 15], 3.25), (750, [4, 4], 0.5)]
gcca receptions sum [6514, 6690] 6387.0 max [146, 120] 129.8 counts [(40, [64, 64], 62.25), (60, [46, 47], 37.5), (80, [24, 23], 16), (100, [6, 7], 7.75), (120, [2, 1], 1.25)]
gcya receiving_yards sum [83053, 83576] 80398.0 max [1944, 1703] 1777.2 counts [(500, [64, 64], 64.75), (750, [44, 47], 36.75), (1000, [25, 25], 22), (1250, [11, 12], 6.75), (1500, [3, 3], 2.5)]
gctd receiving_tds sum [512, 510] 486.0 max [13, 17] 14.5 counts [(5, [47, 43], 39.25), (8, [21, 20], 13.5), (10, [12, 13], 5.25), (15, [0, 2], 0.25)]
gcca receptions sum [2283, 2315] 2700.8 max [101, 93] 115.5 counts [(30, [31, 33], 35.25), (50, [26, 24], 18.5), (70, [10, 7], 6.75), (90, [1, 1], 2)]
gcya receiving_yards sum [19996, 20086] 27605.2 max [981, 975] 1197.8 counts [(300, [30, 31], 35.75), (500, [21, 20], 18.25), (750, [3, 2], 6.25), (1000, [0, 0], 1.5)]
gctd receiving_tds sum [106, 117] 194.8 max [7, 11] 11.0 counts [(4, [10, 11], 19), (6, [4, 5], 8), (8, [0, 3], 2.5), (10, [0, 2], 1.5)]
gdta tackles sum [25805, 25782] 33575.8 max [175, 163] 167.5 counts [(60, [143, 142], 162.25), (80, [69, 81], 86.25), (100, [43, 41], 42), (120, [16, 16], 19.75), (150, [3, 1], 4)]
glsk def_sacks sum [1370, 1331] 1318.0 max [16, 15] 19.5 counts [(5, [131, 119], 89.5), (8, [54, 45], 36.5), (10, [24, 23], 19.25), (15, [3, 1], 3.5), (20, [0, 0], 0.25)]
gsin def_interceptions sum [431, 364] 403.8 max [6, 6] 7.8 counts [(3, [58, 40], 43.5), (5, [7, 7], 8), (7, [0, 0], 1.25), (10, [0, 0], 0)]
gdpd def_pass_defended sum [2411, 2470] 2335.5 max [18, 16] 20.2 counts [(5, [226, 235], 197), (10, [53, 64], 49.75), (15, [5, 6], 9.75), (20, [0, 0], 0.5)]
glff def_fumbles_forced sum [370, 415] 414.2 max [4, 5] 5.5 counts [(2, [81, 101], 80), (4, [6, 9], 7.5), (6, [0, 0], 0.75)]
gdtl def_tackles_for_loss sum [1589, 1410] 2386.0 max [17, 17] 24.0 counts [(5, [147, 132], 190.25), (10, [45, 28], 45.25), (15, [5, 3], 11), (20, [0, 0], 1.75)]
gkfa fg_att sum [1209, 1169] 1080.5 max [50, 50] 45.0 counts [(20, [32, 32], 31), (30, [30, 28], 20.5), (40, [10, 7], 3.25)]
gkfm fg_made sum [1022, 1002] 919.8 max [45, 44] 39.5 counts [(20, [32, 30], 27.75), (30, [19, 22], 10.5), (35, [9, 7], 3.5), (40, [4, 2], 1)]
gpat pt_att sum [1875, 1916] 2098.5 max [82, 78] 93.8 counts [(40, [32, 32], 30.5), (60, [13, 17], 19), (80, [1, 0], 3.5), (100, [0, 0], 0)]
gpya pt_yards sum [87629, 90161] 99256.2 max [3778, 3658] 4540.5 counts [(2000, [31, 31], 29.75), (3000, [10, 12], 16), (4000, [0, 0], 2.25)]
grka kickoff_returns sum [2393, 2331] 1148.2 max [53, 51] 41.2 counts [(10, [72, 76], 44.5), (20, [63, 61], 13.75), (30, [41, 39], 5), (40, [17, 12], 1.25)]
grky kickoff_return_yards sum [57830, 55862] 28972.2 max [1450, 1204] 1127.2 counts [(250, [71, 75], 41.5), (500, [61, 56], 15.75), (1000, [8, 7], 1.5)]
grpa punt_returns sum [861, 816] 906.5 max [33, 38] 35.5 counts [(10, [35, 34], 36.75), (20, [21, 18], 21), (30, [5, 4], 4.25), (40, [0, 0], 0.25)]
grpy punt_return_yards sum [9362, 9200] 8715.0 max [471, 529] 411.0 counts [(200, [22, 23], 17.5), (300, [8, 6], 7.5), (500, [0, 1], 0)]
grkt special_teams_tds sum [24, 19] 18.5 max [2, 2] 1.8 counts [(1, [22, 17], 16.5), (2, [2, 2], 2)]
QB A starter 32 {'gaat': 12455, 'gatd': 549, 'gaya': 91362, 'gacm': 8232} backup {'gaat': 4959, 'gatd': 178, 'gaya': 32641, 'gacm': 3044} starter 16+/17 games 23 23 TD rate 0.044078683259735046 0.035894333534986896
QB B starter 32 {'gaat': 12706, 'gatd': 568, 'gaya': 90916, 'gacm': 8383} backup {'gaat': 4836, 'gatd': 171, 'gaya': 32473, 'gacm': 2989} starter 16+/17 games 22 21 TD rate 0.044703289784353846 0.03535980148883375
Madden pos share gcca {'FB': 0.0097, 'HB': 0.2052, 'LT': 0.0005, 'RT': 0.0001, 'TE': 0.2026, 'WR': 0.5818}
NFL pos share receptions {'CB': 0.0008, 'DB': 0.0, 'DE': 0.0, 'DT': 0.0, 'FB': 0.0054, 'G': 0.0001, 'LB': 0.0001, 'OLB': 0.0, 'OT': 0.0002, 'QB': 0.0006, 'RB': 0.2069, 'SAF': 0.0, 'TE': 0.2335, 'WR': 0.5523}
Madden pos share guat {'FB': 0.011, 'HB': 0.7932, 'P': 0.0003, 'QB': 0.174, 'TE': 0.007, 'WR': 0.0145}
NFL pos share carries {'CB': 0.0, 'DB': 0.0001, 'FB': 0.0022, 'K': 0.0, 'LB': 0.0001, 'P': 0.0003, 'QB': 0.1562, 'RB': 0.8043, 'SAF': 0.0002, 'TE': 0.0069, 'WR': 0.0295}
OL A pancake/sacks 7023 1346 leader 83 QB season leaders TD [(31, 'Matthew Stafford', 546), (28, 'C.J. Stroud', 541), (27, 'Joe Burrow', 562), (27, 'Jared Goff', 476), (27, 'Jalen Hurts', 572), (26, 'Trevor Lawrence', 530)]
OL B pancake/sacks 6978 1326 leader 77 QB season leaders TD [(32, 'Lamar Jackson', 509), (32, 'Joe Burrow', 554), (29, 'Trevor Lawrence', 483), (28, 'Jordan Love', 547), (28, 'Jaxson Dart', 541), (27, 'Josh Allen', 451)]
NFL 2025 kickoff stats [('kickoff_returns', 2076.0), ('kickoff_return_yards', 53869.0), ('punt_returns', 827.0), ('punt_return_yards', 8453.0)]
PRIMARY A [(14302, 625, 0.0437), (3112, 102, 0.0328)] backup attempt share 0.17870678764212702
PRIMARY B [(14862, 652, 0.0439), (2680, 87, 0.0325)] backup attempt share 0.1527761942765933

Compared with first pass, WR100+ catches improved 1.5->6.5 (NFL7.75); WR1500+ yards 1->3 (NFL2.5); 10+ sacks 12.5->23.5 (NFL19.25); 1000+ kickoff return yards 25.5->7.5 (NFL2025=5). HB receptions now 20.5% of completions vs NFL20.7%, but disproportionate primary-back work (60+ catches 19.5 vs NFL4.75). TE receiving share 20.3% vs NFL23.35%, WR share58.2 vs55.23. QB rushing share17.4% vs15.62%, with excessive QB rushing yard totals; FB/TE rushing now 1.1/0.7% vs NFL0.22/0.69. HB rushing yards totals align almost exactly, but 1000+ counts remain high and top-tail RBs vary. Keep kickoff rotation and general WR concentration; next trial reduce QB rushing weight, recover TE receiving share and distribute existing HB receiving targets among available backs. Investigate sack top tail separately and preserve team-level calibration. No release promotion yet.


Second individual-allocation candidate
--------------------------------------
Matched starting save: 2_PlayerRB.fra (same as preceding A/B); do not change opening ratings, injuries, schedules, coach settings, or team-efficiency patches. Build-Test.ps1 -Release -SimPlayerAllocationTrial built the complete runtime with all offline tests passing; test DLL SHA256 5B4726E67C182968CFAF92FF7ED72C129C2696D830D31F135670BD51476D3CC0. The prior runtime and receipt are retained in the test output BeforeAllocation2 for rollback. This is not a release-stage pin.

Receiver slot weights WR1, WR2, TE1, HB1, WR3, FB1, WR4, WR5: 34,26,13,18,10,1,3,1 (previous 36,27,8,18,10,1,3,1). Skill deviation factor 1.5 applies to WR and TE in catch contexts; no changes to completed pass count or the global yards curve. A guarded native call redirect at VA 0x404050 targets only the receiver table's initial HB1 slot and tries the native formation-2 HB2 (35% native RNG draw). Fallback to unmodified primary lookup if not available. Preserves the receiver pool, WR5 slot, native stack contract and all other selector calls; requires exact receiver slot, native call bytes and observed formation sequence. In-game activation and outcome remain to be verified. Rushing slot weight HB1/HB2/FB/QB: 21/13/1/10, previously 21/13/2/12. No change to coach CRBT or native rushed play count. Pressure skill deviations 1.75 (was 1.5), other defensive selector skill deviations 1.5 (was 1.25). Keep KR2 rotation 30%.

Track team outcome tolerances as before; compare WR/TE/HB receiving shares and top-end milestones, QB rushing totals, sacks, pass defenses, interceptions, and kickoff distribution. Injury/availability is separately monitored with Database/Research/Rosters/Durability/starter_games_comparison.py --opening ... --end ... (read-only; see Starter Availability.md). Healthy opening starters averaged 15.96/15.97 games in first allocation trial; comparable NFL snap leaders 14.66. End-of-season INJY prevalence alone does not estimate incident injuries, so identify any future injury-frequency/severity change using dedicated weekly snapshots rather than blanket rating reductions. Do not change INJ/STA/TGH or injury engine in the current test.


Second allocation candidate results (3_PlayerEndA/B)
-----------------------------------------------------
Both 272-game seasons reconciled; native allocation module Active, both coach snapshots unchanged. Team A/B plays 62.483/62.669, pass share 55.53/55.93%, completion 64.85/64.85%, INT 2.45/2.16%, sacks 7.24/6.91%, YPA 6.952/6.909, YPC 4.517/4.405, points 22.432/22.579. Pooled third down 5325/13226=40.26%, fourth 888/1639=54.18%; FG 86.07/88.62%. Team-level measures remain close to NFL modern reference.

Metric                         Previous    Second     NFL 2022-25
QB 4000+ yds                  4.5         4          7.75
QB 30+ TD                     1.5         1.5        4.25
QB rush attempts              2632        2151.5     2290.5
QB rush yards                 14051.5     12134.5    10093.2
HB 1000+ rush yds             20.5        25         15
HB 60+ catches                 19.5        1          4.75
WR 100+ catches                6.5         4          7.75
WR 1000+ yds                   25          21         22
TE 70+ catches                 8.5         22.5       6.75
TE 1000+ yds                   0           2.5        1.5
100+ tackles                    42          44         42
10+ sacks                       23.5        24.5       19.25
15+ passes defended             5.5         8          9.75
1000+ kickoff return yds        7.5         13.5       5 (NFL 2025)

Receiving share HB/WR/TE 19.36/54.09/25.58% vs 20.69/55.23/23.35% NFL. Team-position seasonal leading receiver shares (Madden 64 team-seasons, NFL 128 team-seasons grouped by most recent team; trades can cause slight discrepancies):
Position  First     Second    Third     Fourth
HB game   58.38%    36.89%    4.49%     0.24%
RB NFL    57.92%    26.91%    10.46%    3.36%
WR game   41.62%    27.71%    14.54%    9.12%
WR NFL    40.74%    25.52%    16.25%    9.07%
TE game   83.59%    13.45%    2.87%     0.09%
TE NFL    64.31%    23.56%    9.25%     2.56%

These shares explain why simply moving all RB2 targets back to RB1 would be wrong: positional primary is already close; redistribute part of secondary to third runner. TE receiving volume and concentration both high; modestly reduce TE base and spread workload. QB carries now slightly below NFL, rushing gain per carry remains too high; investigate targeted QB gain reduction, not another broad rush volume cut. Receiving yards per reception across A/B: HB 8.16 vs NFL 7.36, TE 8.60 vs 10.22, WR 12.66 vs 12.59. Primary-season leading passer TD rate 4.39/4.35% vs backups 3.41/3.43%; primary rate near NFL overall baseline; increasing all touchdown probabilities not justified. No release promotion yet.


Third allocation candidate
--------------------------
Same 2_PlayerRB comparison seed; completed test build SHA256 5735C7909D6BA8F447390E76907AC41F91AF6170EE44674D33905334AE886E75. Offline regression tests passed, test install and paired receipt verified. Previous candidate rollback: Gameplay/Build Output/SimPlayerAllocationTrial/BeforeAllocation3. No release promotion.

WR1/WR2/TE1/HB1/WR3/FB1/WR4/WR5 row weights 36,26,11,19,10,1,3,1 (previous 34,26,13,18,10,1,3,1). Restore native TE skill weighting; retain WR skill deviation 1.5x. HB receiving original lookup 65%, HB2 23%, HB3 12% via native package 2 at 0x89442C; TE receives native TE2 package 3 at 0x894442 24% of original TE1 selection. If alternate missing/sentinel use original. Verify all six native passing selector returns 0x404FB1, 0x404FF3, 0x40500B, 0x40503F, 0x40507B, 0x40509C before enabling. Shared selector also serves uncommon rushing route (0x40A639), intentionally excluded. No new permanent files or RNG changes for other callers.

Cached package position is DWORD at player+4: native 0x403D1C writes PGID, 0x403D1F zeroes trait hydration byte at +8, 0x403D22/28 copies formation position byte into +4. Runner pointer EBP loaded at 0x4086AA and passed to native outcome at 0x409257; receiver pointer EBX used in 0x406016 position-specific trait calculation and passed at 0x406152. Guard these exact signatures in the existing Efficiency and Passing modules (allocation profile only). At final positive non-stuffed rush gain, QB slot (0) rounds gain*7/8 to nearest yard. For completed passes outside opponent 20 after existing gain compression, positive TE slot (4) adds one yard, two if gain >=10; HB slot (1) subtracts one yard if gain >=3. Other positions, nonpositive gains, red-zone passing, and native stuffed run route unchanged. Native scoring, field movement and statistics receive the same adjusted yards. Test team yards/points, player positional efficiency, receiver concentration, QB rushing, and injury availability against prior A/B.


Third allocation results (4_PlayerEndA/B)
------------------------------------------
Both 272-game seasons completed; position-specific efficiency and allocation modules Active and both coach snapshots unchanged. Team A/B plays 62.779/62.754, pass share 55.36/55.94%, completion 64.89/64.53%, INT 2.04/2.09%, sacks 6.99/7.16%, YPA 7.075/7.024, YPC 4.395/4.362, points 22.132/21.895. Pooled third down 5417/13365=40.53%, fourth 899/1691=53.16%, FG conversion 87.25/87.26%. Core league outcomes remain near targets. QB normal-positive gain scaling reduces pooled QB rushing yards from 12134.5 to 10767.5 (NFL 10093.2), attempts 2172 vs 2290.5. RB receiving YPR from 8.16 to 7.25 (NFL 7.35); TE from 8.60 to 9.48 (NFL 10.22); WR 12.88 vs NFL 12.59. Receiving shares HB/WR/TE 20.76/56.28/21.94% vs NFL 20.69/55.23/23.35%.

Receiving concentration now much closer: season-leading HB/RB 56.09% vs NFL 57.92%, second 29.04 vs 26.91, third 13.50 vs 10.46; TE leader 65.27 vs 64.31, second 26.14 vs 23.56, third 8.22 vs 9.25. WR leader now 43.22 vs 40.74, second 27.18 vs 25.52, third 13.70 vs 16.25. NFL grouping by recent team has trade-related noise. Role concentration no longer needs large correction.

Metric               Prior   Latest   NFL 2022-25
QB 4000+ yds         4       4.5      7.75
QB 30+ TD            1.5     4        4.25
QB 35+ TD            0       0.5      2.5
HB 1000+ rush yds    25      21       15
HB 60+ catches       1       1        4.75
WR 100+ catches      4       4.5      7.75
WR 1000+ yds         21      28.5     22
TE 70+ catches       22.5    2        6.75
TE 1000+ yds         2.5     0        1.5
10+ sacks            24.5    24       19.25
100+ tackles         44      36.5     42
1000+ KR yards       13.5    13       5 (NFL 2025)

Madden team-season pass attempts (QB only) min/median/max 494/548/624 and 483/559/598, SD 33.7/29.3. 600+ pass attempt teams 4/0, quarterback 600+ seasons 0; quarterback who leads team gets 85.4% of attempts. NFL season-player recent_team grouping has transfer misassignment and is unsuitable for exact team totals; use actual team-season stats for any playcalling variance calibration. Do not blindly increase passing yards: the league's 7.05 YPA is already on target. Next optional research: variation of team play mix, elite receiver/QB TD tails, and weekly injury mechanics. No further broad player allocation tuning recommended until injury/usage distribution understood. This is a validated test baseline, awaiting approval to stage.


Approved release-stage verification
-----------------------------------
Approved on December 20. Exact in-game tested runtime 5735C7909D6BA8F447390E76907AC41F91AF6170EE44674D33905334AE886E75 promoted to Database/Build Data/ReleaseRuntime/MaddenMods.dll, with paired FinanceRelease.json pin and protected finance digest unchanged. Normal Gameplay/Build-Test.ps1 -Release includes the same complete profile; staging guard now explicitly requires the allocation, QB-gain and new coach RB-share modules. Canonical stage changed precisely 462 CRBT cells across 34 COCH CSVs and no other cells; live desktop DB_TEAMS and DB_TEMPLATES match staged archive hashes. StreamedData.db intentionally differs from live test because experimental draft/progression data remains excluded. Plan-only validation passed Full, VanillaPortable, CoreOnly and Custom franchise-2026 with payload checksums and no installed destination changes. Numbered installer not rebuilt.

Keep the accepted profile as baseline for longer careers. Generated coach RB share has passed synthetic 511-ID and native query guard tests, but its new insertion behavior still needs a real rollover check (prior pass/aggression insertion validated). Injury mechanics, ratings and progression are separate; no new positional injury gate. Six-season position-specific availability observations are documented in Database/Research/Rosters/Durability/Starter Availability.md.


Fullback-free Quick Sim trial
-----------------------------
The native rushing pool and receiving pool each have one legacy FB
assignment. Rare rushes can also use the receiving pool. The optional
FullbackSimTrial build keeps the same play selection and weights,
reroutes only those assignments, and uses the regular game lookup
to resolve a real player from the same team. Carries prefer RB2,
then RB3, then RB1. Targets start with an equal draw between RB2
and TE2 and fall back to the other group, starters or RB3 if needed.
The same selected player supplies attributes and receives any stats.
Attempts are not added or removed; yards and scoring can change
naturally because a different player runs or catches the ball.

Use the Fullback UI test build plus -FullbackSimTrial. It does not
change played games, the initial roster, draft generation, or saves.
Before promoting, run a matched fresh-franchise Quick Sim: verify both
legacy event paths appeared in MaddenMods.log, reconcile team and
player carries/catches, and compare league pace and efficiency.

Position balance test (2026-12-22)
----------------------------------

Optional flag -SimPositionBalanceTrial (not part of default Release). On top of the verified current full runtime, TE1 receiving base 11 to 15, WR1 36 to 34, WR2 26 to 24, and TE long positive gain outside opponent 20 +2 to +3. Native receiver selection, backup rotation and score accounting retained. Pressure/DL table bases at 0x89459C (6), 0x8945C0 (7), 0x894604 (4), 0x89461C (3) change DT -8, LE/RE +1, LOLB/ROLB +8; other rows and existing 1.75x skill deviation intact. The 266-byte combined data region is byte-pinned and transactionally rolled back with existing allocation hooks. Tests confirm only the expected 18 defensive base bytes change; no pressure probability or sack total is prescribed. The current control profile still builds without the new flag. See Franchise Experiment History for exact statistical references, candidate/installed pins, and required live controls. Candidate is test-only; no stage or release promotion.

Position balance test 3 supersedes the initial test profile above: DT -8, DE +4, all LB bases stock (14 changed pressure bytes). The optional build also guards native passing receiver draw VA 0x40401A, hydration VA 0x403E40, package lookup VA 0x403DD0 and raw 22-column trait map VA 0x89AAA0. CTH/AWR/SPD 60/30/10 determines relative TE1 opportunity, with positive reward limited by absolute receiving quality above 78 and a 60-92/256 draw ceiling. WR1/WR2 split the transfer; other receiver slots, native draw and all play accounting remain unchanged. See AllocationPatch.h AdaptiveShift, AdaptiveTECap and RemapReceivingDraw for editable values and AllocationTests.cpp for invariants. Live validation pending; no default Release or stage promotion.

Position balance test 4 retains test3 adaptive receiving and pressure table weights. AllocationPatch.h SafetyPressureRole redirects 6% of selected DT pressure opportunities to FS and 6% to SS, using one native RNG draw and the actual available native safety pointer. The exact stock pressure call/return VA 0x409423/0x409428 is guarded; this is not a postprocessed sack stat or a coverage selector change. EfficiencyPatch.h PocketTrial is 225 under the optional test flag (default 223); raise the clean pocket gate by two counts out of 256, without specifying resulting sack percentage. Full runtime tests and installed pins documented in Franchise Experiment History.

Position balance test 5 uses both WR1/2 receiving quality (70/30 stronger/weaker), a mid-quality piecewise tiered opportunity curve and tandem cap. See AllocationPatch.h QualityCurve, AdaptiveShift and AdaptiveTECap. Temporary Source/InjuryTrace.inl read-only diagnostic is included only for optional test build: exact guarded native event and severity sites, existing MaddenMods.log, no RNG or injury mechanics changes. Remove diagnostics before promotion. Exact tuning candidate and installed hashes are in Franchise Experiment History.

Test6: intermediate TE positive/slot caps, preserve the two-WR tandem rule. Temporary InjuryTrace.inl now also implements calibrated quick-sim severity selection: native short class 1/2 draw rank may promote to class3 at underexposed position-specific rates, scaled by hydrated INJ, preserving facility and constrained mode. Promoted candidates surviving to weekly codes24-103 map to24-63; existing class3 and severe/terminal codes unchanged. Exact rates, curve and audit prediction in Franchise Experiment History. Trace diagnostics must be separated from final release implementation before promotion.

Mature-season calibration after SIM-023 (test-only)
-------------------------------------------------

Targeted passing, turnover and ordinary fourth-down candidates use the
existing -SimPositionBalanceTrial flag, preserve legacy profiles
without that flag, and retain Test6 receiving/sack/pace allocation.
PassingPatch.h InterceptionMature 2 (was long-pass 0); DeflectionMature
96 (was 100); MatureRedZonePenalty 5 (was 8). Native loaded .text
0x409F33 adds the deflection constant to the INT threshold; the separate
0..255 draw at 0x409F29 credits gdpd only below this threshold (0x409F88/
0x409F9B); the other path goes to the independent receiver drop gate
0x40A028. The guarded byte is DeflectionGateRva+0x18. Completion, INT
and deflection bytes are read back and installed/rolled back together
within the existing executable page. Red-zone completion gains three
points, all other down/field and yardage rules unchanged. The two
existing RNG gates and all event/stat accounting remain native.

Fixed archived BOFF/BDEF 15-season arithmetic (15% red-zone pass
opportunity assumption, independent conditional draw approximation):
+2 INT and -4 deflection with +3 red-zone completion predicts INT
2.47/2.42/2.23/2.07% for Y1/Y2-5/Y6-10/Y11-15 (audit2.03-2.48),
late CMP64.29% vs63.85%, late PD2470 vs2570; binomial thinning of each
recorded defender count estimates 15+ PD late11.64 vs14 (goal7.31-12.19).
Opening 15+ PD may fall from 5 to 4.3; Y2-5 estimate6.2 vs8. Larger
deflection cuts would worsen the opening tail; do not cut further to
match an aggregate quota. These are sensitivity estimates, not game
outcomes. +2 is the only integer in the direct screen that recovers
late INT without exceeding Y1 tolerance at the central exposure. Higher
pass TD efficiency, not higher league volume, is the next live target.

DecisionPatch.h MatureDriveGoIntercept 81 instead of85, slope13 and
coach aggression threshold adjustment unchanged. One-to-six yards
probabilities before aggression72/59/46/33/20/7 become68/55/42/29/16/3.
This affects only the existing ordinary discretionary branch:
late-game/time/score desperation and fourth-down conversion outcomes,
FG and punt settings untouched. Verify field/distance distribution and
attempt frequency; no precise rate estimate without decision trace.

AllocationPatch.h QB base11 vs10; HB1/2 and legacy FB row unchanged,
no QB gain scaling or ordinary rush gain change. Fixed Reg depth
snapshots applied exact signed native context formula
max(0,base+trunc((raw-anchor)*4/20)) from 0x407F75..0x407F9D for the
four-player rush pool (BTK/ACC/SPD anchor212/210/211), equal context
weight approximation and fixed teammate totals. Anchored projected QB
carry share opening14.04->15.81% (NFL15.62%), late8.33->9.82%;
RB1000 late20.2->18.8 vs goal11.25-18.75. A two-tick increase predicts
opening17.49% and was not selected. Adding +.10 YPC even with the
one-tick transfer would worsen RB1000 to20.0, so do not modify the
existing native run-gain operands before another workload/starter
check. Actual event/rotation context and native feedback not modeled.

Injury companion candidate uses existing per-position short-class
promotion/INJ factor: TE/LE/RE/DT base +15 points, OT/LB/CB/S +5; QB/HB/
WR/OG/C unchanged. For targeted promoted TE/DL/DB raw codes64..103,
add one week to the previous 24..63 duration remap; the uniform raw
range produces 25/50/25 percent at one/two/three weeks. Native severe/
terminal unchanged. Isolated x86 arithmetic tests passed; fixed
optimistic 25-trial screen late15.694 GP/61.762% all17 to15.526/56.534%,
still outside target. Test-only diagnostics remain; no stage promotion.
See Database/Research/Rosters/Durability/Starter Availability.md.

Regression: isolated x86 PassingTests and DecisionTests both legacy
and mature profiles, exact byte, gate and all context tests. The
combined current build still requires a fresh 15-year run. In particular
record first-year and late INT/PD/drop/TD output, QB and RB carry tails,
fourth-down opportunities and injury-specific availability. No hard
quota or year-dependent special handling.

