# Progression inspection tools

## Current Trial71 offline forecast

forecast.py is the maintained entrypoint for a Trial71 league forecast. It
defaults to QB room workload draws with no career workload persistence.
Use --profile complete to run the explicit Complete comparator with the
same class, market, progression and workload draws. The exact Trial71
bridge, install receipt and donor corpus are checked before simulation.
The command reports 15- and 30-year results from each 30-year path. It
does not launch Madden, edit a save, or update the training cache.

From Madden Mods in PowerShell:

    python -B "Franchise/Player Progression/Tools/forecast.py" --paths 12 --output "Franchise/Player Progression/Build Output/Trial71Forecast.json"
    python -B "Franchise/Player Progression/Tools/forecast.py" --profile complete --paths 12 --output "Franchise/Player Progression/Build Output/Trial71Complete.json"

Use a new output path. The default seed reproduces the confirmation bank
when used with the same path IDs. Use --seed for a different scenario
bank and --start-path to select the first path ID. The JSON identifies
the workload mode, paired seed streams and input hashes. The corpus
uses the existing 12-archive fit and the Trial55 and SIM-035 FA768 shape
donors from Build Output/Whole Model Comparison/Fresh Confirmation.
Earlier candidate and holdout commands retain their recorded modes and
training inputs.

check_calendar.py reads the native calendar and optional ordered franchise checkpoints. It prints only to the terminal; it does not open the game, repair files, or create exports.

From the repository root in PowerShell:

    python -B './Franchise/Player Progression/Tools/check_calendar.py' --templates '../MaddenNext27/data0/DB_TEMPLATES.dat'
    python -B './Franchise/Player Progression/Tools/check_calendar.py' '../FranchiseSim/Run-20261218-104021-9377/Pre2026.fra' '../FranchiseSim/Run-20261218-104021-9377/Reg2026.fra'

Add further checkpoint paths in order. It uses the shared CRC-checked Madden DB reader. Only the current season schedule is inspected for each save. Reported team IDs are native TGID; 0-31 are league clubs. OPLP=1 enables progression. PPRD/PRAR describe the loaded period and award eligibility, not a promise a rating changed. PROR is a before-image, not an event log. Future bracket placeholders and identical PROR rewrites limit what can be proven without in-game tracing.

calibrate_candidate.py is a maintained candidate-builder utility. It transforms only the stock StreamedData.db SPAD, PLLO and PWRA fields listed in the script; it validates the stock hash, field scopes, unchanged tables and row structure. It uses Python 3 and the repository's Database table codec. From Madden Mods:

    python -B "Franchise/Player Progression/Tools/calibrate_candidate.py" "Database/Build Data/Seed/data0/StreamedData.db"

The command previews without writing. For a disposable candidate file, provide --output followed by a new .db path under F:/Madden 05. The tool refuses to overwrite an existing path. Do not use the output as installer source until the full-career test passes. The editable candidate shift/threshold arrays and exact source hash are inside the utility; see Franchise/Player Progression/Native Research/README.md for the calibration evidence. The native calendar is separately owned by Database/TEMPLATES.SCWE.csv and is not changed by this tool.

calibrate_modern.py builds the second test candidate (modern QB/OL thresholds and DB loss size) with Python 3. Run from Madden Mods against the hash-pinned BeforeModernProgressionTrial.db described in Franchise/Player Progression/Native Research/README.md. With no --output it only reports differences; a new .db under Franchise/Player Progression/Native Research/Evidence Data can be written explicitly. It never installs or stages the result.

Historical native test-only progression comparison
----------------------------------------

calibrate_modern.py --olb-loss changes only PWRA's OLB loss tackle award
from -2 to -1 in all six rating tiers. LOLB and ROLB share that group.
--olb-cb-trial also adds one catching and one tackle point to the top two
positive CB awards at 76-89 OVR; award eligibility does not change.

Supply the pinned pre-test StreamedData.db (SHA-256 begins 9ee733a0) as
source. For either arm, preview without --output, or specify a new .db
inside Franchise/Player Progression/Native Research/Evidence Data. This utility does not
install, stage, or touch saves. Compare one unchanged pre-award checkpoint
under each arm; review PRG-01 through PRG-03 and RAT-02/03/08 in a long run.
Keep the opening roster, draft pool, Quick Sim and contract settings fixed
between live arms. See the progression research for offline evidence.


OL routine award trial
----------------------

Use calibrate_modern.py --ol-routine-gate with the pinned
Franchise/Player Progression/Native Research/Evidence Data/OlbCbProgressionTrial.db.
This changes only the low positive OL threshold in the 82-89 OVR band
for every career stage. Tackle thresholds move 11/12/16 to 19/20/25; guard and center thresholds use the same rule against their own baselines.
The medium and top thresholds, award sizes, draft, aging and other
positions stay unchanged. Preview normally; --output writes a new
evidence DB, not the installed game or installer.

Fixed positive cutoff trial
---------------------------

Use calibrate_modern.py --fixed-cutoff-trial with the pinned
Franchise/Player Progression/Native Research/Evidence Data/OlRoutineGateTrial.db.
It changes only positive PLLO cutoffs and selected positive PWRA payouts.
Preview without --output, or write FixedCutoffProgressionTrial.db in the
same evidence folder. See Franchise/Franchise Experiment History.md,
SIM-015, for the comparison and rollback input.

OL routine award size trial
---------------------------

From Madden Mods, preview the six-cell OL awareness-only comparison:

    python -B "Franchise/Player Progression/Tools/calibrate_modern.py" "Franchise/Player Progression/Native Research/Evidence Data/OlRoutineGateTrial.db" --ol-award-trial

Add --output and a new .db under Franchise/Player Progression/Native Research/Evidence Data
only when a test copy is needed. PWRA/PGAW at 82-89 OVR goes from +3 to +1
for low and middle tackle, guard and center awards. The top award, cutoff
table and other ratings do not change. The parent file is also the rollback.
See Franchise/Franchise Experiment History.md for the live checkpoint plan.

Replacement progression shared model (maintained)
-------------------------------------------------
From Madden Mods, run:
  & ".\Franchise\Player Progression\Tools\Build-OfflineModel.ps1"
This builds a research-only 64-bit DLL and x86/x64 parity tests in the
feature's ignored Build Output/ReplacementProgressionTrial folder. It does
not install anything. Requires Visual Studio C++ build tools and Python
64-bit with existing research dependencies.

For current Trial53 feedback modeling and live parity, use the commands in Replacement Engine/Technical Reference.md. The following older comparative experiment reproduces historical research only.

From Franchise/Player Progression/Replacement Engine:
  python -B refine_final.py --cases runtimeControl runtimeAge runtimeSkills runtimeRole --seeds 503 504 --arms train sim018

runtimeControl retains the pre-NFL physical aging curve. runtimeAge applies the positional onset curve with the prior skill allocation; runtimeSkills adds expanded positional skills and was an earlier installed test candidate. runtimeRole
is an offline-only experimental participation arm; runtimeQuiet disables
performance feedback in the role arm. Both use the same compiled progression,
conditioning, aging, taper and random draws as the game. Donor opportunity
and residual scores, draft supply, depth ranking and retention remain
estimated, not a native 30-year game simulation. The original named Python
cases are historical comparators; do not confuse them with the shared model.
