# Continuous Franchise Simulator

Research-only tool, separate from Gameplay.dll and the installer. It has no installer manifest or payload. The checkpoint tool does not patch the game, send inputs or change saves. An optional, separately built observer records native actions in a test session. Madden still simulates the games.

## Use the checkpoint tool

Requires Windows, Python 3.10+ and this repository. Start with a disposable 2026 franchise saved at **Preseason Week 1**, before any games. Keep the same test build and run slot throughout. The first save is archive 1; 29 rollovers produce archives through 2055.

From this folder in PowerShell:

    python -B simulator.py validate "F:\Madden 05\MaddenNext27\Saves\Saved\YourSeed.fra" --year 0
    python -B simulator.py start --game "F:\Madden 05\MaddenNext27" --seed "F:\Madden 05\MaddenNext27\Saves\Saved\YourSeed.fra" --run "F:\Madden 05\Madden Mods\Franchise\Simulator\Local\MaddenRuns\Run01" --slot SimRun01
    python -B simulator.py watch "F:\Madden 05\Madden Mods\Franchise\Simulator\Local\MaddenRuns\Run01"

After the first rollover, stop at the untouched 2027 Preseason Week 1 screen. Use **Save As** to create the reserved name (SimRun01 in the example). Wait for the archive confirmation before advancing. In each following preseason opening, overwrite only that same Madden slot. Don't reuse it for another franchise or save over it midway through a season. The tool does not scan unrelated saves. Use capture instead of watch for a single checkpoint; verify checks journal order and archive hashes. Stop watching with Ctrl+C; resume by running watch with the same path. If the tool stops, read the error before making a new save; never skip an annual checkpoint.

Each .fra archive has a JSON receipt with its hash, raw year, cap, team cap room, and any difference between the team payroll field and the player/penalty sum. A successful archive proves format and hash checks, not in-game reloadability. Use a copy for a reload test. A clean 30th-season finish is a separate run milestone, not part of the 30 opening snapshots.

## Research and validation

See [the technical research](https://chatgpt.com/space/page_58c16c28b8b08191a621c940db20b0f6). The offline validator checks SEAI, MOIN, MOPT, SCHD, TEAM, PLAY and SLRI in the .fra file; all DB table CRCs are verified. Required opening state includes 48 unplayed preseason games and all 32 teams exactly once per week. Known finance table layouts and test-build file hashes are pinned. No EA files are included. The reader comes from Rosters/db_reader.py in this project.

The next live milestone is an observation-only trace of native Save As, overwrite, season, playoffs, and the offseason. Confirm the owning thread, stable menu callback, exact arguments, modal handling, and schedule completion event. Do not call static addresses from the research or add a second hook to the schedule patch. replay_gate.py rehearses single outstanding actions and the stopping rule with synthetic frames; it is not connected to a live dispatcher. Unknown or stalled screens must not be driven by blind input. First prove one hands-off rollover and both reloads, then three years with recovery cases, before a 30-year benchmark.

The tests run with synthetic data by default. To also test real saves, supply an opening and a regular-season save:

    python -B test_simulator.py --opening "path\ControlFAY2.fra" --regular "path\FinanceSmoke.fra"

The 30-checkpoint test mutates year fields on disposable test copies solely to verify the archiver. It does not simulate 30 seasons.


## Compare offseason checkpoints

    python -B audit_offseason.py --strict "path\FinanceOS2.fra" "path\FinanceScout2.fra"

The checker reads only the saves named on the command line. It rejects invalid free-slot links and excludes deleted rows. It reports physical, deleted, and active player counts, each team's stored payroll versus the sum of player charges and current penalties, prospect counts by position, scouting links, and player ID changes between saves. An empty draft pool is allowed at offseason entry. At the tested RFA, re-signing and scouting stages it flags incomplete prospect coverage or fewer prospects than picks. With --strict, exit code 1 means it found a problem; 2 means the input could not be audited. This is an offline check, not a connection to the running game.

## Finance study checkpoints

For an Owner Mode finance audit, keep cap, penalties and CPU roster assistance on. Use a disposable franchise, not a career you intend to play. Initialize with the command above. Then run the combined watcher instead of simulator.py watch:

    python -B finance_checkpoints.py watch "F:\Madden 05\Madden Mods\Franchise\Simulator\Local\MaddenRuns\Run01"

It reads just the reserved slot. The first change to that slot can be **Regular Season Week 1**; the original preseason seed is already archived. Use Save As once, then overwrite only that reserved slot. Wait for each archive confirmation before advancing. The watcher stops on an unrecognized state or a different save at a checkpoint already captured. It never advances Madden. It keeps the study outside the install and does not change the installer.

| Save point | What it measures |
|---|---|
| Preseason Week 1, every year | Opening cap, roster payroll, carries and posted prior-year Owner Mode history |
| Regular Season Week 1, every year | Cap room, roster compliance evidence and the effect of preseason transactions |
| After Pro Bowl, before starting the offseason, every year | Outgoing year totals, weekly revenue and expenses, playoff/end-of-season balances before they reset |
| Owner upgrades, then start of offseason schedule | Separates owner posting from offseason roster processing; especially useful at Years 1–3 and at anomalies |
| Before veteran free agency, after veteran free agency, after rookie signing | Separates rollover, veteran contracts and the rookie class; collect for the first rollover and late boundary years (suggest Years 20, 24, 26–30), and whenever a flag appears |
| End of Year 30, before career rollover | Measures the last completed season. Thirty opening saves alone only prove 29 rollovers. |

The exact observed raw phase codes are in finance_checkpoints.py. If the screen differs from a labeled fixture, do not guess: save to a different disposable slot and inspect the state first. The year-end tag uses the confirmed late-season phase; make the save after the Pro Bowl, not while it is unplayed. On a Week 18 stop, use the native advance prompt rather than assuming the regular season finished.

    python -B finance_checkpoints.py report "F:\Madden 05\Madden Mods\Franchise\Simulator\Local\MaddenRuns\Run01" > "F:\Madden 05\Madden Mods\Franchise\Simulator\Local\MaddenRuns\Run01\Finance.csv"

The CSV tracks all 32 teams, shared revenue and posted income/expenses. JSON retains player-level salary and bonus schedules, stored bonuses, field widths, and review flags. A payroll residual can come from a native cache update and is not by itself proof of wrap. Compare outliers to the preceding phase, the actual offer and the subsequent save or on-screen ledger. A clean run from the release install tests that build only, not any unshipped widened finance patches.

### Passive native trace (test build only)

    .\Gameplay\Build-Test.ps1 -FranchiseCandidate -DepthChartRelease -SkipStartupVideos -FranchiseHistory -FranchiseSimTrace

Run from the repo root. This builds Franchise/Simulator/Local/Trace/Gameplay.dll with the existing release gameplay features plus observation hooks. It does not install or stage any files, and the normal build does not contain the hooks. For a controlled session, back up the exact existing Gameplay.dll before substituting the trace build while Madden is closed, and restore it after the test. Gameplay.log will show whether the native signatures matched and a bounded action/save trace. The observer forwards the original calls unchanged; it cannot replay, approve a prompt or bypass a menu. Record each displayed screen alongside the timestamps to label the first native rollover before enabling a dispatcher.

### First live rollover, Dec 17, 2026

The fresh test install with the opt-in observer completed one **manual** rollover from 2026 Training Camp through 2027 Preseason Week 1. Both opening saves passed independent file/hash, schedule and free-slot checks. The observer saw the native preseason/season and playoff commands and successful saves. Owner-stage and bulk offseason advances occurred between recorded saves, not through one of the logged simulation commands; don't replay an assumed command for either. Training camp is its own state (SEST=10, SEWT=200, SEWN=0, MCSA=5) in both seasons, before the valid preseason opening (9, 0, 0, 7). MPSA differs by entry path and isn't a camp discriminator. A live controller must handle the explicit Skip Training Camp step and confirm the next state before saving.

The Year 2 cap was $325,295,968, first visible at Year 1 Owner Upgrades. Year 2 Training Camp still stored $301.20M shared revenue; after skipping camp it stored $325.25M (6,505 units at $50,000), matching the normal truncation from the new cap. Treat the camp-stage discrepancy as timing, not wrap. Year 2 preseason retained all 32 prior-year owner history rows and had zero review flags. The separate post-Pro Bowl, pre-Owner save was skipped for this trial; don't substitute Owner Upgrades for it in cap comparisons. The local trace and Finance.csv cover six archived phase/season combinations, 32 teams each. Neither archive validation nor this manual run establishes autonomous rollover, repeated in-game reloads or 30-year financial safety.

### Follow-up menu replay

The separate Owner Upgrades replay used a seed with all six user-club CPU coach controls enabled. Offseason entry, Year 2 Training Camp, and Year 2 Preseason Week 1 were saved and verified again. Same shared-revenue timing and zero opening audit flags. The three successful save return events bound the trace intervals on one game thread. Archived in a separate run because the recorder changed, not spliced into the first run.

Observed candidate routes (US Patch 6 memory image, not an automation allowlist):

- The offseason screen uses selector low word 8. Its action 0x80000003 invoked a stage-dependent handler three times. Action 0x80000005 went through the offseason completion/setup handler before the camp screen appeared. In the disassembly these branches call RVAs 0x2398F0 and 0x2396A0 respectively. Do not substitute one call for the full offseason.
- The camp exit sequence included selector low word 0x13 action 0x80000005, then selector low word 2 initialized and executed action 0x80000005 (calls RVA 0x275790) before the preseason hub appeared. This is observed ordering, not proof that the latter command alone recreates the button flow.
- The generic menu router is RVA 0x273340; retain verified menu context, an active object, the native thread, recipient and an explicit run start. Never reuse the observed selector high word or transmit raw pointers from a previous session. The offline gate now distinguishes next-year camp from a save-ready opening; it emits a skip only for an explicitly verified route and requires the actual ready preseason checkpoint before saving. No live dispatch has been enabled.

### Opt-in one-click camp probe

camp_probe.py is a standalone Windows test (Python and Pillow, no DLL or installer changes). It checks the pinned game build and disposable CampProbe save before arming. In the foreground Madden client only, three stable samples must match the supplied Training Camp title, drill icons, and Skip Training Camp button. The images read while checking the button are not stored. The user must explicitly start the test with CampProbe loaded; the overlay cannot distinguish two structurally identical camp screens by save name. A mismatch, unexpected prompt or timeout is not retried automatically. No global pointer movement, hotkeys, second clicks, autosave, or season simulation. On success the user saves the result separately as CampProbePre; verify mode checks the original input remains unchanged, the year/settings, payroll, contracts, and 48 unplayed preseason games. A live post is not a verified stage change until the new save passes those checks.

The first one-click test reached the game's **Advance to the preseason?** dialog. This verifies the Skip click, not a completed camp exit. The operator clicks Yes and makes the result save for this test. Automated confirmation needs its own verified reference for the question text and Yes button; never infer it from a generic Warning header or a delay. Launch Madden and the probe normally. The launcher can ask Windows for administrator approval for temporary registry setup, but mainapp.exe and the probe both run without administrator rights.

After Yes, the 2027 Ravens test opens **Preseason Schedule Select**, not the schedule hub. Its stock text says Choose 4 more opponents; do not change the opponent selections for this audit. **Play Week** at the bottom right is the next candidate action on this screen only. Do not run the same action on the franchise hub or label this screen a save-ready checkpoint. Confirm that the eventual output is Preseason Week 1 with all 48 preseason games unplayed before accepting the route.

The observed route is **Skip Training Camp → Advance to the preseason? / Yes → Preseason Schedule Select / Play Week → optional TV Contract / Continue → Preseason Week 1**. The TV Contract notice announces an already-awarded deal. Match the title, TV icon, and Continue button; its club, value, and term vary. Never dismiss a different popup just because it has a Continue button. The operator saved CampProbePre after this route. Offline verification passed: same franchise year and options; contracts, payroll and penalties unchanged; 48 unplayed preseason games; zero finance review flags. Only Skip was delivered automatically in this run.

camp_route.py is the next test-only driver, not wired into the annual runner. It requires a fresh local run directory with probe.json, route.json, and five reviewed, hash-pinned 2048x1152 full-client frames (camp, preseason-confirm, schedule-select, tv-contract, preseason-ready). The final frame has no action. Each clickable screen has three checked anchors including the button. Validate the frames with --check-refs before any live attempt. Cropped screenshots establish the screen order but are not full-frame references. The one-shot route stops on an unexpected screen, focus change, ambiguity or timeout, and never writes a game save.

The first full live route posted all four clicks (including TV Continue) to the same non-elevated game process. The manually saved CampAutoPre validated as same-year Preseason Week 1 with all 48 games unplayed, unchanged contracts/payroll/penalties across 32 teams, and no finance flags. The live driver did not record route-ready.json: final hub recognition is still unverified and must be fixed before automated save/checkpointing.

The next route sims only the preseason: **Preseason Week 1 hub / Simulate → Simulate menu / Simulate Preseason → Simulate Entire Preseason? / Yes → Advance to Regular Season? / Yes → Regular Season Week 1 hub**. Never choose Simulate Game, Simulate Week, or Player Progression. The three modal reference frames are preserved locally in PreseasonRoute01; any intermediate unexpected popup stops the route. Validate the result save independently for a completed preseason, no played regular games, and same franchise year. Preseason CPU roster changes are expected, unlike the training-camp exit.

The preseason-only live test automatically performed the four approved clicks and positively logged regular-ready. CampAutoReg verified the same year and options, all 272 regular-season games unplayed, and no finance review flags. Madden rebuilds SCHD at entry to the regular season, so that output no longer contains the 48 preseason rows; do not infer completed individual preseason scores from it. Save was manual. Next route starts at regular Week 1 and must stop at the first observed Week 18 or playoff boundary.

The regular-season-only live run reached Wild Card, and CampAutoWC verified 272 completed regular-season games and four unplayed Wild Card games. The next experiment uses the same save to group the playoff sim, Super Bowl sim, and Pro Bowl sim. Its final verified screen is the Advance to Owner Mode Off-Season prompt (no click); take the year-end finance save before accepting it. If the engine returns to a scored Pro Bowl page instead, stop there rather than advancing.

FullSeasonRoute01 combines the verified routes from CampProbe through the post-Pro Bowl owner-entry prompt, without entering the offseason or writing a save. Twenty reference screens passed distinctness checks; offline route rehearsal covered both optional notices independently. The segmented postseason trial stopped after recognizing the Super Bowl hub and recording an armed click, without a posted receipt. The combined run now records the precise pre-press failure and can reconsider after three fresh screen matches, but never repeats an attempted button press. Week 18 and an unrecognized playoff branch remain safe stops.

Verified the CampProbe season through the pre-owner checkpoint across the initial attempt and same-process resume. The test posted 19 clicks without doubling any press, completed all 284 stored regular-season, playoff, Super Bowl and Pro Bowl games, and CampAutoEnd retained outgoing weekly finance data for all 32 teams with zero finance review flags. The resume was needed for the color-changing schedule-select background; it now recognizes stable lettering. Old hubs during simulation and the bottom-left EA Music notice are not actionable. This was not an uninterrupted run from a cold start, did not auto-save, did not enter the real offseason, and is not a 30-year audit.

OffseasonRoute01 successfully ran the eight observed actions from the post-Pro Bowl Owner entry prompt through next-year Training Camp. The matching manual CampAutoNext save confirms the rollover and has owner history for all 32 league slots. CPU relocation preserves the club slot and franchise/owner IDs; it changes TEAM.TTYP from 0 to 5, which both checkpoint readers must include. The outgoing shared-revenue value at camp is expected to update after exiting camp; confirm at the next preseason save. Stacked one-button Owner notices can be recognized by the dimmed Owner Box and lone OK control even when the text varies; this broader mode passed offline checks only. The live test used the exact relocation notice. A full uninterrupted looping run and automated saving are still pending.

New checkpoint runs archive their .fra files under <game>/Saves/FranchiseSim/<run-name>, separate from the game-listed Saves/Saved directory. Phase filenames use the real season label (Pre2026, Reg2026, Post2026, and optional Camp2026, Owner2026, RFA2026, Scout2026, BeforeFA2026, AfterFA2026, Rookies2026). Finance receipts are in the run's Finance subfolder and Pre is stored only once. New runs keep preseason opening, regular opening and post-Pro Bowl every year. The watcher retains additional phases in Years 1–3, 20, 24 and 26–30 and keeps subsequent observed phases in anomalous years; explicitly captured phases can always be retained. Take those extra saves in a separate staged offseason audit. The quick Start New Season shortcut used in the long-run smoke test only exposes its entry and exit. Native Save As and overwrite are observed, but writing directly to an arbitrary output path is not yet verified. For now, the tested archive pipeline reads a reserved Madden save slot and writes to FranchiseSim after checking phase and hash. This change does not add automatic in-game saving.

Detailed contract route: the supplied 11 frames are staged locally under DetailedOffseason/Original. On the schedule choose Restricted Free Agents, Re-Sign Players, or Free Agent Signing in order and accept only the warning that names that selected stage. On the player hubs, ignore player/team/offer rows and use the fixed bottom-left Off-Season Schedule control. BeforeFA is the screen with 30 days remaining; returning to the schedule does not close the market. The supplied UFA route then selects Start New Season; it does not expose an AfterFA checkpoint. A true AfterFA save needs a separate advance to the end of free agency without entering the new season. Pair the screen references with verified .fra phase fields before adding a save trigger.

### Full simulator (standalone, not part of the installer)

1. Start or load your franchise in Madden's supported 16:9 layout. Enable the CPU coach settings for unattended simming, then save at Training Camp before skipping it. Leave the same franchise open at camp.
2. Double-click **Run Franchise Sim.cmd**. Choose 1 for the one-season test or 2 for the rest of the career. Switch back to Madden when prompted. The script reads **Current File** and verifies the matching Training Camp save on disk. There is no save-name prompt. Unsaved, unreadable, ambiguous, or wrong-phase files stop the run before advancing.
3. After a pause, press 1 to resume or 2 to exit. If the console closed, use **Resume Franchise Sim.cmd** for the newest unfinished run or **Resume This Run.cmd** in the exact run's log folder. The driver will not resume after a different game window/process, an altered game build, or an edited set of screen references. It waits 30 seconds when Madden loses focus, sends no input while unfocused, and saves the last game-only frame if it stops, replacing Last Pause.png rather than retaining one image per pause. It never repeats an armed simulation or Save click without proof that the prior action was not sent.
4. The simulator overwrites the **same save you opened at Training Camp**. It verifies the prefilled filename, clicks Save, verifies the Overwrite prompt names that exact file, then clicks Yes. Once Madden returns to File Management, the simulator clicks Done and validates and copies the new save in the background. The named checkpoint goes into **MaddenNext27/Saves/FranchiseSim/<run-name>**. It will not overwrite the in-game slot again or finish the run until the previous copy is verified. It never types a temporary name or deletes the original slot in this mode. There is no backup or checkpoint of the manually saved starting state; make your own copy before running if you want it.

Each year records Pre, Reg and Post. Training Camp is copied only after rollover, starting with the next year's Camp checkpoint. Post is after the Pro Bowl, before entering Owner Mode. At the end of Year 30, the simulator stops at Post rather than trying to begin Year 31. Detailed years add RFA, ReSign, BeforeFA (30 days remaining), and AfterFA. To reach AfterFA without rollover, take Reorder Depth Charts / Accept, use the bottom-left Off-Season Schedule button, and verify the Free Agent Signing checkmark. Do not change a depth chart. Save AfterFA before Start New Season. Camp after rollover has the next year's label. The archive stores these as Pre2026.fra, Reg2026.fra, Post2026.fra, RFA2026.fra, ReSign2026.fra, BeforeFA2026.fra, AfterFA2026.fra, Camp2027.fra, and so on.

On a fresh franchise, Madden can go straight to Preseason Week 1 after training camp. The driver accepts that screen, or the verified Schedule Select / TV notice path when Madden shows those first.

The launcher uses Python and Pillow plus built-in Windows OCR for the File menu and exact save name; it needs no new installed game files or third-party application. The reference screenshots and run logs are local project evidence. If Madden shows an unknown confirmation, File menu variant, or Week 18 layout, the script pauses instead of guessing. Offline tests and existing manual saves verify the checkpoint reader and screen separation. The overwrite-and-copy sequence and continuous full career still need a one-season run on the test install before the 30-year result can be relied on.


### Annual finance summary

Simulation runs save checkpoints only. The separate **Summarize Finance.cmd** reads those saves when you ask it to and creates one **Finance.csv** beside the checkpoint files, with one row per season: cap and growth, lowest observed cap room, teams over cap, peak player charges and bonus, next-year penalties, owner income and expenses where finalized, and finance flags. If the incoming year's Training Camp is where Madden recorded the finalized owner history, those totals are shown on the outgoing year's row. A pending or unavailable item is blank, not zero.

To generate or refresh the summary for a completed or partial run without touching Madden, double-click **Summarize Finance.cmd**. It uses the newest run with saved checkpoints. Or pass `--run "F:\Madden 05\MaddenNext27\Saves\FranchiseSim\<run-name>"` to choose an earlier run. Raw checkpoint saves are retained for deeper audits. New runs do not write a full finance JSON for every save.
