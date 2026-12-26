Simulator technical guide
=========================

Tools/full_simulator.py uses reference-anchored regions, text/OCR checks and known phases. Screens are never inferred from a hover color alone. A checkpoint verifies the exact prefilled save slot and overwrite confirmation, closes File Management, and copies the completed save atomically to the run output. It will not move on to another overwrite until the previous copy verifies. Each run pins references, game build, starting identity and verified action state; resume uses the existing state, not the newest user save. New run.json files also capture the installed MaddenMods runtime and config hashes plus the Git commit and changed-file list. On resume, new runs also check the saved runtime pins. Old journals keep their original pin policy. Git status is context, not proof of what shipped or a backup of edits. See Franchise/Franchise Experiment History.md for before/after comparisons. Option 4 uses --detail lean, persisted in run.json. It follows the ordinary non-detailed offseason route and saves only Camp, Reg and Post; the existing all/selected/off policies are unchanged. Option 5 uses --detail reg-post --seasons 15 --stop-before-final-offseason. It takes the same non-detailed offseason route but only saves Reg and Post. The initial manual Camp save is still required for detection. It archives the final Post checkpoint, marks the run complete and sends no final offseason input. Resume preserves the original run policy and season limit.

The PowerShell OCR worker sends BOM-free UTF-8 JSON lines. Python decodes UTF-8 explicitly so accented letters or symbols cannot kill the listener under an ASCII or legacy Windows console setting. A broken OCR output stream surfaces its error immediately instead of reporting a 12-second timeout.

The driver reuses a just-verified screen only within the same live transition, for at most half a second. It still captures a fresh frame, checks focus and the button target, and journals each click. Seasonal warning screens, staffing, the Owner hub and the Pro Bowl footer keep their full settling checks. Resume never inherits the shortcut. Each overwrite still checks the exact file and prompt. The OCR worker caches only nonempty reads of identical crops; changed pixels always get a new read. Game wait limits and input delays are unchanged.

During preseason and regular-season transitions, a centered roster shortage warning must show the roster breakdown instruction and both User Sign and CPU Sign. The simulator verifies the same warning before choosing CPU Sign, records it to avoid repeating the click in the same week, then waits for the original transition. Hub matching retains the Play Week header and season/week checks and can read the Simulate caption when its fill is highlighted. Does not alter checkpoint or save validation.

New run journals pin game.parent/FranchiseSim (F:/Madden 05/FranchiseSim for the supported install) as the archive root, separate from run-control files. Older manifests without a root may resume from an unambiguous legacy game Saves/FranchiseSim folder or a manually moved external folder. Summary lookup supports both locations. Do not move or overwrite a run during an active simulation.

Run Data/CampToCamp01 and Run Data/DetailedOffseason are required screen metadata/fixtures. Their pixels and names contribute to the verified reference hash. Do not edit or delete them just to clean up. Run Data/Runs contains existing journals; the latest screenshot is Last Pause.png. Each new pause records its evidence filename, hash, exact failed check and recent filename OCR. The newest eight pause images are retained; older pause records may no longer have an image. Performance.json records captures, OCR, verification, and blocking archive time for the latest simulator session. These timings overlap and are not additive. Old one-off route experiments are not the supported work path. This preserves the filename scheme and existing external franchise checkpoint folders.

From the repo root:
    python -B -m unittest discover -s "Franchise/Simulator/Tests"
    python -B "Franchise/Simulator/Tools/audit_offseason.py" --strict "first.fra" "second.fra"

The second command checks native free slots and draft/roster/payroll consistency without advancing Madden. Replace filenames with existing disposable saves. Tools/simulator.py validates archived opening checkpoints and retains the older manual-watch helper; Tools/finance_checkpoints.py supplies phase labels and manual save/report parsing still used by the driver. Tools/annual_finance.py joins saved checkpoints by season, not file count. Camp helpers provide the verified recognition primitives rather than a second normal launcher. Do not confuse manual archiving with simulating seasons.

Full career runtime depends on real windows and game state. Offline tests are not proof of all focus, prompt and season branches. The two completed historical audit runs are summarized in Franchise/Budgets/Research/30-Year Audit.

TV Contract recognition
-----------------------
The team watermark behind the television icon changes with the selected
club. The TV Contract popup is now recognized using white glyphs in its
title, television icon and fixed "A LOCAL TV CONTRACT WORTH" line, plus
the separately checked Continue label. This recognizes the Ravens,
Bengals and Steelers captures while rejecting other archived forms.
The existing reference images, run pin, focus checks and action journal
are unchanged. An already-running Python process needs a normal pause
exit and Resume This Run.cmd to load the updated recognizer.


Remote startup and display adaptation
-----------------------------------
On explicit launch/resume, locate the unique visible, enabled native
D3D owner for the pinned mainapp.exe path. Use SetForegroundWindow;
if Windows denies it, make one bounded attempt with the foreground
thread temporarily attached, then detach. A minimized matching owner
can be restored. No synthetic keypress, desktop unlock or cursor
movement is used. Do not focus a second Madden instance or resume a
different HWND/PID. Once running, keep the prior focus-loss policy:
never steal focus, and pause without input if the game disappears
or its viewport changes unexpectedly. Explicit resume accepts a
changed rectangle for the same native HWND/PID and captures a fresh
frame; action journals, save hashes, game pins, OCR and screen checks
remain intact.

The existing native presentation host scales input X/Y independently.
At launch/resume its borderless popup is fitted to the actual Windows
monitor rectangle if stale. Framed windows are not resized. Capture
the live client and normalize to 2048x1152; verified native host
sizes at least 800x576 and aspect ratios 1.25-2.4 may proceed to the
existing screen anchors and OCR. Ordinary non-host windows retain the old
16:9/minimum restriction, except the explicitly configured Mode 2 fixed display window. Unknown, clipped or black screens still
cannot authorize input. Every click uses the current client rectangle
and the native hit test; a change between recognition and press blocks
input. The simulator does not change the display mode, game config, save format or checkpoint policy
is changed. The --focus-check option demonstrates acquisition and
capture without opening menus or touching saves.

Live check 2026-12-23: with the monitor reported off, acquired the
game from a separate foreground test window, captured 2560x1440,
1280x720, 1280x800 and 1024x768, and verified center hit-testing at
each temporary size. Restored the host to its detected 2560x1440
monitor bounds; --focus-check succeeded. A later game-only capture shows black owner plus desktop wallpaper with
the monitor off despite successful native Present logs. Focus/geometry
were verified, but meaningful rendered game capture and unattended
remote franchise operation remain unproven. Existing anchors reject
this state; do not advance.

Monitor-off follow-up (2026-12-23): the game configuration was changed
from desktop-sized Mode 3 to fixed windowed Mode 2 (1280x720 configured;
800x600 actual native client). No Windows display setting was changed.
The previous MaddenDisplay.ini was backed up in the Trial50 Before folder.
Restart the game after restoring that file to return to desktop mode.

The low-resolution route recognizes real, undimmed titles and button
captions in addition to bounded image anchors. It is enabled only for
the fixed-windowed 800x600 native client; the legacy desktop checks
are retained. A disposable franchise verified Training Camp, file
management, Save/overwrite, preseason, and the regular-season checkpoint
plus its progression companion, continued through Wild Card, Super Bowl,
and Pro Bowl, and archived the final postseason checkpoint and companion. The
actual capture replay tests include mutual screen rejection. Existing
TestSim was not overwritten. Full offseason/long-run remote operation
has not yet been established by this test.
Trial50 monitor-off full run (2026-12-23): 15 seasons, 30 verified Reg/Post
checkpoints plus 30 progression companions. Recovered startup gray File
hover, native default filename OCR 01/OI/OL, first Owner's Box welcome,
Owner's Box footer, preseason Schedule Select, and coach retirement
notices. The native suffix aliases are never accepted if more than one
actual save matches. The coach notice fallback is restricted to an
informational single OK, exact departure wording, dimmed Owner's Box,
and the coach record header; real staffing decisions remain guarded.
No manual roster cuts or game/mod changes were made. Final ten seasons
completed without a pause. Run Data contains the actual pause captures
and journal; 30 archive hashes matched at completion. The existing
normal desktop references remain unchanged.

Watchdog: Tools/watchdog.ps1 -Run <exact Run-* folder name> reads only the
run journal, game/driver process identities and completed Reg/Post pairs
with matching progression companions. It returns JSON status, season,
cursor, last pause and journal age; running, complete, not-started,
game-exited, driver-exited-or-paused, or stale (>480s). Run it periodically
from a monitor, not from Madden. No extra game file or resident service.
For this run live oversight recovered pauses; a 30-minute scheduled
backup checked progress successfully and was stopped on completion.
Paired short-live experiments (research, audit v2.8.3)
----------------------------------------------------

Start with A/A (same runtime and same archived Camp state). Use six
independent franchise states as the initial paired budget; two branches
from one state are one pair, not two independent runs. If native RNG
paths diverge, use the starting save as a matched experimental block,
measure the A/A noise floor and keep divergent results. The manifest
records randomized arm execution order. Use --detail lean for the stable
core Reg/Post/Camp-only route (predeclare this for both arms); use --detail
all only if detailed native FA checkpoint timing has been validated.
Predeclare the primary rating flow measure, direction, meaningful effect size and guardrails before
testing a challenger. An exploratory result improving >=9/12 offline
paths without guardrail regression is useful screening evidence, not a
new audit requirement. Do not treat a two-season experiment as a
15/30-year audit or as proof of identical native random streams.

From the Simulator directory:

  python -B Tools/paired_experiment.py prepare --name ExampleAA --detail lean --source-run RUN --seed CAMP.fra --ledger CAMP.fra.progression --parent-install Installation.json --parent-bridge OfflineModel.dll --aa
  # Add --write only to publish a new disposable pair under Build Output/Paired Experiments.
  python -B Tools/paired_experiment.py verify "Build Output/Paired Experiments/ExampleAA/plan.json"

Use absolute paths for archived input artifacts. The source journal must
be complete and pin the exact seed/checkpoint. The ledger checksum,
native save hash, installed build pins and installation/offline bridge
record must agree. A challenger uses --challenger-runtime, --challenger-
receipt, --challenger-install and --challenger-bridge instead of --aa;
it may change only the runtime and build receipt, not the database.
A/B additionally requires --parent-runtime and --parent-receipt, exact
archived rollback bytes matching the source journal. The candidate
receipt must be semantically identical except for the two existing DLL
hash pins (installed file and corresponding asset).
Provide --primary-outcome, --meaningful-effect (absolute in declared
units), --guardrails and optionally --directional-paths (0-12) and
--design-seed. Randomize order independently across distinct states.

Live execution is deliberately separate. On authorization, copy each
disposable arm's Saved and Progression files to the matching game
folders using new filenames only, never overwriting existing slots.
Select that exact saved franchise at Training Camp without changing the
save. Manually ensure its pinned runtime and receipt are installed. Run
check-live PLAN --arm parent (or challenger); it verifies exact installed
files, slot and ledger and prints the guarded driver command. Use that
command explicitly. The driver checks the saved opening state again
before advancing. It records plan identity and refuses resume under a
different plan, arm, runtime, database or save state. Resume This Run.cmd
preserves the explicit plan arguments. Do not manually advance beyond a
checkpoint or repair a journal to make results look comparable. Keep
intervention/pause evidence.

For a mature Reg/Post checkpoint, the native driver cannot start from
that phase; prepare is diagnostic only. First advance ONE disposable
copy to a common, verified Camp through a supported native route,
capture its save and ledger with a genuine source-run pin and then
clone that Camp. Never separately advance both arms to Camp before
the paired experiment. Do not fabricate an archived checkpoint journal.

After both two-season branches complete:

  python -B Tools/paired_experiment.py compare PLAN
  # Add --write to publish Comparison.json without replacing an existing report.
  # Use --partial --write to preserve common and unmatched audited checkpoints
  # when either arm stops; no failure is silently excluded.

Reports include per-checkpoint parent/challenger/delta, native save,
ledger and score equality, normalized position-player OVR bands and
position elite populations/ages separately from specialists, cap and FA
counts, and annual matched club-to-club rating flows. Cross-check the
progression seed, exact contract/attribute hashes and
matched-player field differences. FA/club moves and missing identities
are separately measured; missing does not prove retirement.
Use the recorded denominators when computing rates. Full progression
parity, roster/cap/intervention checks and audit verdicts remain separate.
No live-state changes are made by preparation, verification or comparison.

Validated opening-state pilot (Trial65CoreAA, audit 2.8.3): identical
original Camp, companion, runtime and database seeds produced divergent
native player outcomes, contracts and game scores; both progression
ledger RNG seeds matched. Both annual rollover checks passed 45,239
attribute values with zero discrepancies. One arm hit the native 2027
Week 2 cap warning and was not rescued; the other reached Post2027.
This is one experimental block, not a replicate sample or a balanced
franchise verdict. Use independent blocks and preserve failed arms.
The earlier Trial65OpeningAA detailed route was interrupted because
CPU FA days advanced before the 30-day checkpoint could be captured;
do not relabel a later FA day as the opening checkpoint. The core
checkpoint route avoids that timing hazard. See the paired experiment
reports in Build Output/Paired Experiments for full evidence.

Validated two-season prospective mechanism probe (Trial70vs65Camp27):
both Trial65 and Trial70 used the same verified mature Camp2027, with
53 fixed young OVR60-64 club players (six QB, 47 non-QB). All five
Reg/Post/Camp checkpoints per arm passed exact progression parity.
For Trial70 the paired driver waits for the copied archive and parity
check before the next input; a failed receipt stops the run rather than
being overwritten or silently bypassed. The parent and challenger both
completed without roster rescue, then the original Trial65 DLL/receipt
were restored byte-for-byte with all remaining pins unchanged.

At Camp2028 fixed-cohort club65+ and exact65-69 each increased by one
player (+1.89 percentage points); Reg2028 likewise. Post2028 improved
three players but elite stock and QB90+ increased. This is a single
mechanism probe, not a passed 15/30-year screen or release approval.
The original offline rejection remains. The complete comparison,
parity receipts, and restoration evidence are retained under the
paired experiment directory.

Opt-in pre-market evidence for paired lean runs:
Use --before-market when both arms need the exact native opening
Off-Season Schedule (SEST=0, SEWT=175, SEWN=22, MCSA=14).
The existing verified File route saves before the Start New Season
action; the copy must be verified before advancing. No FA day clicks
or AfterMarket captures are added. Comparison separately reports
Post-to-BeforeMarket and BeforeMarket-to-Camp transitions, signable
TGID1009, inactive TGID1014, TGID1015-to-FA, position/OVR stock and
missing native identities. Player identity is matched by unique
PGID/POID/name plus plausible age and experience changes because native
aging occurs before the calendar-year index rolls. A missing identity
is not proof of retirement or a specific cleanup code path.

Trial71vs65Camp27: both reversible two-season arms completed and
archived six exact checkpoints (including the opening market boundary).
All ten strict seasonal/annual parity checks passed. T65 was restored
byte-for-byte with all runtime/database pins unchanged. Trial71 live
fixed non-QB cohort improved +9/47 at Camp2028 and +8/47 at Reg2028;
the 6 QB comparison was unchanged at those endpoints. Pre-market
signable FA to inactive counts were 111 vs 110. No cuts, no permanent
installation changes. This is a diagnostic block, not a long-run
promotion decision; prior offline screen failure is preserved.


Native year-30 terminal (Reg/Post-only remaining career)
-------------------------------------------------------
The maintained Tools/career_simulator.py adapter is called by the normal
Run Franchise Sim.cmd and Resume Franchise Sim.cmd entry points. It delegates
normal screens and saves unchanged to Tools/full_simulator.py. Only a
Reg/Post-only run with year index 29, a verified Reg checkpoint, and an
exact native 30-year Congratulations notice is eligible. The actual
terminal button is Continue; the next screen must be the exact native
Save Current Franchise dialog, while Pro Bowl and End Franchise remain
visible. It proves the same game window/process, pinned last saved slot,
and matching prior save/ledger before either press. End Franchise is
never pressed.

The adapter persists each armed action BEFORE the press. A Resume after
Continue will only accept the observed exact save dialog; it will not
repeat Continue. A Resume after Save is armed will only wait for a
verified new Post save and matching companion, then archive the final
pair without further UI actions. A changed/current unverified slot, an
unexpected prompt, an unchanged potentially dispatched action or game
process loss must pause rather than guess. Do not reload/restart a game
mid-terminal transaction; a same-process Resume is required. A new
eligible run's generated Resume This Run.cmd is atomically routed to
this adapter. Older noneligible runs keep their original route.

Verified against the recorded native 2055 terminal screens from the
completed Trial71 30-year run, plus offline state-machine and resume
tests. The already completed archive/receipt was not rewritten, and the
native 30-year run was not rerun merely to exercise terminal automation.
The legacy full_simulator.py and simulator.py files remain byte-identical
to the frozen model evidence. Runtime/installer/game files are unchanged.
