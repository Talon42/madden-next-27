# Player Progression - Technical Guide

For the active replacement test engine, see Replacement Tuning Guide.md for the compact settings and Replacement Engine/Technical Reference.md for the detailed mathematics, source locations and recovery workflow.
This technical guide otherwise documents the historical original native system. It is not the tuning procedure for Trial55.

Paths below are relative to Madden Mods. The canonical native research is Franchise/Player Progression/Native Research/Native.md; the guide below explains the controls and how to verify them without duplicating its code-site inventory.

## Native development

The performance pass uses position groups, current stored OVR, career phase and game statistics. It converts statistics to signed points with position-specific PT tables. It accumulates points over a schedule period, then selects an award using PLLO. PWRA supplies a signed integer delta for each affected trait. The game clamps ratings to 0-99 and recalculates overall and tendency. No independent hidden potential or random award draw is used in the recovered arithmetic.

Annual physical decline is independent and uses PYRA percentages. Effective age is max(years pro, age - 24), using values after the annual increment, capped at 17. The game truncates fractional results; for example, a 94 rating multiplied by 98% becomes 92. A 99% factor removes one point from every positive rating below 100, whereas a 101% factor does not increase any 0-99 rating. Do not interpret these factors as probabilities or assume fractional carry.

Native tier bands: under 60, 60-69, 70-75, 76-81, 82-89 and 90+. Career phase and current overall affect subsequent awards. Participation and team/opponent context affect the opportunity to earn points.

## Calendar verification

SCWE defines when the original game commits awards, separately from its 18-week NEXT schedule. Verify the actual schedule rows and observe a progression commit before editing calendar or progression values. A final preseason or regular-season save alone shows the combined effect; it cannot establish every intermediate award.

The first controlled test should use a disposable, previously saved franchise. Compare the actual checkpoint changes against the stock formula, with automated coaching enabled and no manual training or player edits. Collect the raw pre/post data at the relevant boundaries; avoid mistaking a cached OVR refresh, injury modifier or annual decline for a performance award.

## Calendar finding: expanded 18-week schedule

Readback of the installed SCWE and recorded schedules confirms a mismatch in the regular-season boundary. The original regular-season award flag remains at native index 16 (Week 17). NEXT has a full Week 18 at index 17, but SCWE classifies it as postseason period 4. There is no regular-season award flag at index 17.

Stage                    NEXT index     Stock SCWE period / flag
Preseason last game      2              0 / next flag 3 (early rule)
Regular Week 5           4              1 / award
Regular Week 11          10             2 / award
Regular Week 17          16             3 / award
Regular Week 18          17             4 / no regular award
Wild Card                18             4 / conditional early award
Divisional               19             4 / award
Conference               20             5 / award
Super Bowl               21             no period row
Pro Bowl                 22             no period row

The preseason early rule is consistent with past Pre-to-Reg saves: all 32 clubs recorded before-image coverage and some players gained native PWRA traits. The regular Week 18 mismatch is a table-level finding, not proof of how often every live player was awarded. Postseason placeholder team assignments can affect the native early-award condition; inspect live checkpoint saves or trace the commit before asserting exact playoff frequency.

The live 2026 control confirmed the mismatch: 457 players across all 32 clubs changed PWRA skills in Week 17, and zero changed in Week 18. PPGA reset to zero after Week 17 and became one for every club player after Week 18, carrying regular-season performance into the postseason period. Wild Card changed 137 players across seven clubs. See Franchise/Player Progression/Native Research/Native.md for the full control table.

A 26-row expanded save failed to load. The successful test preserves the 25-row table: all 60 preseason schedules across the two careers have three games, so index 3 is unnecessary and the preseason flag moves to index 2. Index 17 is the last regular flag, index 20 the postseason flag, and index 21 the Super Bowl flag. Pro Bowl remains excluded. The corrected save produced 434 player skill changes at Week 18, zero at Week 17, 189 at Divisional, 88 at Conference and 34 at Super Bowl. This is a native table edit, not a DLL. Database/TEMPLATES.SCWE.csv contains the validated calendar. A fresh franchise is required for the default template to take effect. Fresh-franchise validation confirmed zero changes before preseason Week 3 and 184 players changing after Week 3, all 32 clubs covered, with both counters reset before the regular season.

To customize: Database/TEMPLATES.SCWE.csv contains SEST, SEWN, PPRD and PRAR; preserve the exact 25 rows, row IDs and unique phase/week pairs. PRAR=1 commits an award for eligible participants, and PPRD chooses the scoring period. Example: moving the last regular award back to Week 17 would require changing PRAR from 0 to 1 at index 16 and from 1 to 0 at index 17. This would intentionally reintroduce an early checkpoint and is not recommended. Keep award windows aligned with schedule indices and verify on disposable saves using the checker. Apply via Database/_Test Import.cmd with Madden closed; do not change table capacity. Restore the original values to undo any selected change.

## Inspect the current calendar

Run this read-only command from Madden Mods:

    python -B "./Franchise/Player Progression/Tools/check_calendar.py" --templates "../MaddenNext27/data0/DB_TEMPLATES.dat"

It prints the actual template phase and award flag alongside the opening schedule. Supply consecutive saved franchise files instead to compare permanent skill changes and PROR before-images by team. The tool never edits the game or saves. See Tools/README.md for the save comparison command.

For the Week 18 calendar check, use one fresh test franchise with progression enabled and automatic coaching. Save at the start of Week 17, Week 18, Wild Card and Divisional, advancing exactly one week between checkpoints. Compare the four saves in order. A flag is only eligibility, not proof of a gain; PROR also can be rewritten with identical values.

## Historical native tuning procedure (not the active replacement)

Do not edit the archived progression table exports in research. Before selecting tuning values, add or verify the real native tables in the Database workflow, including signed value packing and independent readback. Only after the live calendar and baseline are understood should the corresponding native table rows change. Preserve the existing OVR calculation, award writer and other unrelated fields.

Worked tuning concept (not applied): increasing the highest early-career 70-75 QB PLLO threshold from 10 to 12 would change the frequency of the top PWRA award, not the package size. With a score of 10, the existing middle package would apply instead. Do not implement this example as a recommendation; it only demonstrates the independent controls.

## Validation

Use new roster/draft cohorts and record each position's award frequency, size of gains/losses, age and rating distribution. Measure the score distribution from our actual sim, not NFL raw statistics. Aim for the approved position and league-wide rating distribution over time, preserving performance differences, rookie development, regression and retirement as separate effects.

Franchise/Player Progression/Native Research/replay.py reconstructs the existing calculations. Franchise/Player Progression/Native Research/verify_native.py checks them against the captured executable instructions with synthetic cases. The offline validation is not a substitute for live checkpoint verification.
