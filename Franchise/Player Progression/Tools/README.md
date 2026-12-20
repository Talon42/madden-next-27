# Progression inspection tools

check_calendar.py reads the native calendar and optional ordered franchise checkpoints. It prints only to the terminal; it does not open the game, repair files, or create exports.

From the repository root in PowerShell:

    python -B './Franchise/Player Progression/Tools/check_calendar.py' --templates '../MaddenNext27/data0/DB_TEMPLATES.dat'
    python -B './Franchise/Player Progression/Tools/check_calendar.py' '../FranchiseSim/Run-20261218-104021-9377/Pre2026.fra' '../FranchiseSim/Run-20261218-104021-9377/Reg2026.fra'

Add further checkpoint paths in order. It uses the shared CRC-checked Madden DB reader. Only the current season schedule is inspected for each save. Reported team IDs are native TGID; 0-31 are league clubs. OPLP=1 enables progression. PPRD/PRAR describe the loaded period and award eligibility, not a promise a rating changed. PROR is a before-image, not an event log. Future bracket placeholders and identical PROR rewrites limit what can be proven without in-game tracing.

calibrate_candidate.py is a maintained candidate-builder utility. It transforms only the stock StreamedData.db SPAD, PLLO and PWRA fields listed in the script; it validates the stock hash, field scopes, unchanged tables and row structure. It uses Python 3 and the repository's Database table codec. From Madden Mods:

    python -B "Franchise/Player Progression/Tools/calibrate_candidate.py" "Database/Build Data/Seed/data0/StreamedData.db"

The command previews without writing. For a disposable candidate file, provide --output followed by a new .db path under F:/Madden 05. The tool refuses to overwrite an existing path. Do not use the output as installer source until the full-career test passes. The editable candidate shift/threshold arrays and exact source hash are inside the utility; see Database/Research/Progression/README.md for the calibration evidence. The native calendar is separately owned by Database/TEMPLATES.SCWE.csv and is not changed by this tool.
