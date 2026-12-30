Continuous Franchise Simulator
==============================

Standalone Windows tool. It is not part of the installer. Requires Python (the launchers use C:/Python314/python.exe), Pillow, Windows OCR and an unlocked interactive Windows desktop. At launch or explicit resume the simulator brings the verified Madden window forward and adapts to its current client size. Native borderless mode fits the current monitor; framed mode retains its window dimensions. Keep the game foreground when the script sends input.

1. Turn on the desired CPU coach assistance. Manually save the franchise at Training Camp and leave that same save open. Make a manual backup if you want the untouched starting state.
2. Run Franchise Sim.cmd: 1 for one season (all detailed offseason checks), 2 for the remaining career (Week 1 and Post only, up to 30 seasons), 3 to resume, 4 for a lean career (Camp, Reg and Post), or 5 for a 15-season run (Week 1 and Post only). The driver automatically focuses the already-open game and verifies Current File and the exact opening state before input. If Windows refuses focus, switch to Madden manually.
3. After a pause press 1 to resume or 2 to stop; use Resume Franchise Sim.cmd after closing the console. The exact run also has Resume This Run.cmd. An explicit resume refocuses the same game process/window and revalidates a changed resolution and screen. Focus loss during a run still waits up to 30 seconds with no input; it does not steal focus from another app. It verifies state and exact slot before retrying, never blindly repeats a possibly delivered advance.
4. The selected in-game slot is overwritten at checkpoints. Verified copies go to F:/Madden 05/FranchiseSim/<run-name>, separate from run-control files. A new run does not back up the manually saved start. Each new journal pins the external archive root. Older journals can resume from their single existing archive location; duplicate archive locations are rejected rather than silently chosen.

Replacement progression: the active save is in Saves/Saved
and its state companion in Saves/Progression. The driver requires a
matching version/hash/checksum and archives each companion under the run
folder's Progression subfolder. The merged NPRT003 format uses <slot>.progression
(not <slot>.fra.progression) and stores the separate season-opening display
tape after the unchanged mechanical state. The new tape has its own save/seed
binding and checksum; malformed, conflicting or truncated companions stop the
driver. Legacy NPRT001/002 archives keep their original long filenames and
remain readable. Keep the native .fra and companion together when restoring
or transferring a checkpoint. The exact compatible runtime is pinned in
Tools/Runtime Ledger Pins.json; an explicit --progression-ledger-version
NPRT003 is available for verified testing. Do not rename or migrate historical
companions manually. Native full save/load lifecycle validation is still pending.

Pre, Reg and Post are the regular yearly checkpoints; Post is after Pro Bowl, before Owner Mode. Detailed seasons also capture RFA, ReSign, BeforeFA and AfterFA. The next training camp is Camp followed by the next year. Year 30 ends at Post. Lean mode skips Pre and all detailed offseason checkpoints, including flagged years. The normal in-game simulation and safe resume logic are unchanged. Option 2 uses the same Reg/Post-only checkpoint cadence as option 5, but runs the remaining career up to Post of year 30 (60 archives from 2026, through Post2055). Option 4 skips the already-saved opening Camp. Option 5 starts from that same manual Camp save but skips all Camp checkpoints and archives 30 saves (two per season), stopping at the final Post checkpoint without entering Owner Mode (Post2040 if started in 2026). It requires at least 15 seasons remaining. At the actual final year 30 only, the career adapter recognizes the exact native Congratulations and Save Current Franchise dialogs and saves the already verified active slot before returning to the main menu. It never clicks End Franchise or advances to year 31. An uncertain input pauses instead of retrying; Resume uses the persisted terminal receipt. Interrupted runs retain their original limits when resumed; a run that reached its limit is complete. If reopening produces an unfamiliar coach popup or screen, identify it before advancing manually; do not force an unverified resume.

Read-only remote display check: run Run Franchise Sim.cmd --focus-check. It activates and captures Madden, without any game clicks or saves. The monitor may be off, but Windows must remain logged in/unlocked and the game must render. A black or unsupported screen cannot advance.

Native borderless menus use the same normalized coordinates but can render a different glyph raster at different resolutions (including 2560×1440 with Sofia Sans). The simulator retains pinned pixel references and also recognizes reviewed native-host screens through exact OCR in fixed control bounds, invariant graphic/structural anchors, and the existing phase and slot checks. Optional detailed offseason schedule screens must retain the exact native completion-mark pattern; modal choices require the exact question and controls. Unrecognized screens pause without sending a new input. The Current File value is read from alternative crops confined to the same row; ambiguous matches, different save names, or unknown dialogs are still rejected. No fuzzy filename matching or general pixel-tolerance increase is used.


Worked check: save a fresh franchise at Training Camp, choose 1, and verify the three major checkpoints plus selected offseason saves, then check the loaded game after the final checkpoint. To undo overwrite behavior, reload your manually made backup; deleting a checkpoint copy will not restore the live slot.

Summarize Finance.cmd runs only on demand and writes one Finance.csv beside the saved checkpoints. Pass --run "F:/Madden 05/FranchiseSim/<run-name>" for a specific run. Pending or unavailable finance values are blank, not zero.

Tools/ holds the Python driver, OCR scripts and maintained readers. Run Data/ is ignored and contains verified screen references and existing resume states. Tests/ verifies recognition, safe transitions and saves offline. Source/NativeTrace.cpp is an optional passive developer observer, not required to simulate. See Technical Guide.md for exact reader commands and limitations.

Paired experiments (developer research): Tools/paired_experiment.py
prepares two disposable copies of an archived Training Camp save and its
progression companion; it never launches or installs the game. Use
--aa --detail lean first to measure normal run-to-run differences, then compare a
documented parent/challenger from the same verified state. Reg/Post can
be examined but are not supported startup screens. See Technical Guide
for exact preparation, guarded launch and comparison commands.

## Archive and recover completed simulator runs

Completed historical runs can be kept losslessly as one ZIP per run under
F:\Madden 05\FranchiseSim\Archives. Each archive includes all save files,
progression sidecars, any other run files and relative directories, plus
an internal SHA-256/size/timestamp manifest. ZIP CRC and exact original
SHA-256 are verified before deletion. The simulator controller lock is held
during archiving; unfinished journals and the latest timestamped completed
run remain raw. Earlier complete 30-year historical runs are a separately
reconciled legacy set.

From Madden Mods, list and verify retained runs:

  py -B "Franchise/Simulator/Tools/archive_runs.py" list
  py -B "Franchise/Simulator/Tools/archive_runs.py" verify "Run-20261217-223302-30707"

For research requiring native .fra paths, restore a selected run on demand:

  py -B "Franchise/Simulator/Tools/archive_runs.py" restore "Run-20261217-223302-30707"

This restores the exact original run directory and all member bytes, refuses
to overwrite an existing directory, and leaves the ZIP in place. Existing raw
file research scripts do not transparently read ZIP archives. Restore the
specific needed run before running them. Do not infer the latest analysis
from a folder sort when archived runs and unfinished paired runs coexist;
select the intended run explicitly. No full-career auto-restore is performed.

To archive safely after a new completed run has been checked, use:

  py -B "Franchise/Simulator/Tools/archive_runs.py" archive --name "<completed run>" --remove-raw

Preview/list does not write saves. The first pilot was independently checked
and restored in isolation before any raw duplicate was removed. Retain the
archive and its internal manifest as the canonical historical source.

If Madden is opened during a batch, the tool pauses and preserves any raw
run whose removal was not completed. After Madden closes, continue the same
eligible set (existing ZIPs are reverified rather than overwritten):

  py -B "Franchise/Simulator/Tools/archive_runs.py" archive --all-complete --include-legacy --remove-raw

The latest complete timestamped raw run and ambiguous unfinished runs are
excluded automatically. The original path for an archived Run-X is
F:\Madden 05\FranchiseSim\Run-X; its compressed counterpart is
F:\Madden 05\FranchiseSim\Archives\Run-X.zip.

## Current development candidate boundary

The canonical parser and pins support NPRT001-003. NPRT004-010 development tests require the exact candidate-local strict parser, paired runtime, receipt and runner. The current development source-only overlay is not a standalone runnable simulator; local game files, compiled bridge and native archives are intentionally not in Git. Do not replace an old release registry with a development registry.
