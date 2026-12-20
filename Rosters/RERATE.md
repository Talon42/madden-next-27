# Rerate a new Madden roster

Use this procedure for a new original Madden roster upload. The result is a
reviewable opening-roster candidate, not a live roster or an installer stage.
Do not use a previous converted/polished roster as input. Do not install or
stage unless separately authorized. Draft classes, progression, salary curves,
and in-franchise free-agent signings are outside this workflow.

## 1. Extract the raw upload and select the whole opening league

Paths and commands are relative to Madden Mods. Use Python 3.14 with NumPy and
pandas from Database/Research/Rosters/Calibration/requirements.txt. A prepared
checkout may already have the pinned packages under
Database/Research/Rosters/Distribution/Research Environment/lib. A fresh checkout also needs
the ignored source files listed in Rosters/Technical Guide.md; the frozen
stock/calibration references and NFL caches are required, not optional.

Use a new work folder under the existing ignored roster area (replace
ROSTER-Official with the actual original filename):

    python -B Rosters/intake27.py --upload "Rosters/Working Data/Uploads/ROSTER-Official" --out "Rosters/Working Data/Rerate-New"

The parser validates the original Madden 27 RL5 archive, records its SHA-256
and produces eligible_PLAY.csv, DCHT.csv and intake_receipt.json. Parser support
for another Madden year requires an independently verified schema; do not just
rename a file. Only the full league (32 clubs and the intended FA pool) gives
meaningful room-level calibration. Review the pool and final native positions
before fitting. An intake with 3,107 eligible rows is not a selected final
Madden 05 opening roster. Save the reviewed input as opening_PLAY.csv in the
same work folder. Keep original traits and source IDs. Use opening_TGID for
the reviewed final FA/club affiliation; keep source TGID for provenance.

## 2. Generate and review the rating candidate

Example for a 2026 opening roster:

    python -B "Database/Research/Rosters/Calibration/Refined/converter.py" "Rosters/Working Data/Rerate-New/opening_PLAY.csv" "Rosters/Working Data/Rerate-New/candidate.csv" --opening-year 2026

The converter reads the sibling DCHT.csv (override with --depth-chart), vetted
NFL profiles and weekly injury evidence, and the stock references. It
translates original traits, calibrates speed/agility/acceleration by native
position, then fits bounded football skills and estimates stored native POVR.
It does not force an elite quota or change the game's Overall formula. Injury
history calibrates PINJ only; supported history is weighted by exposure, and
an unverified link gets the source prior. Leave STA/TGH unchanged.
--no-injury-history is for a research control, not a normal rerate.

Run the separate opening-only FA analysis on the same reviewed raw input if
you have appropriate period evidence. Do not pass candidate.csv to it:

    python -B "Database/Research/Rosters/Calibration/Refined/InitialFA/initial.py" "Rosters/Working Data/Rerate-New/opening_PLAY.csv" "Rosters/Working Data/Rerate-New/free_agents.csv" --schema RL5

Supply aligned gap, usage, performance and documented_drop columns as
applicable. Missing evidence gives no speculative deduction. Use initial_
traits and initial_POVR for the intended FA rows; retain converted_PINJ from the
main candidate. Join by verified source identity and reject duplicate or
unmatched IDs. This is an opening roster conversion policy, not runtime aging.

Inspect every position's distribution, reserve and FA tail, athletic outliers,
and injury match/fallback rates. Repeat deterministically before review. Keep
observational stats separate from the question of what native Madden traits do.
The 2026 PFF polish and individual roster/contract corrections were one-off
choices and are not steps in this converter.

## 3. Derive the final fields and verify a separately approved promotion

Use the normal Database workflow to integrate approved final traits in both PLAY
mirrors. Confirm PGID and POID with the name, position and expected affiliation.
Leave contracts, roster assignments, career history and unrelated fields alone
unless the request explicitly includes them. Preview native PIMP and PTEN after
final attributes, POVR, positions, experience and affiliation are known:

    python -B Rosters/reset_importance.py
    python -B Rosters/reset_tendencies.py

Use --apply only after the canonical edit was authorized and both previews have
the expected scope. PIMP preserves verified legacy FA values. For an optional
native PIMP preview in the earlier converter append the reviewed TargetTGID
(1-32 or 1009). An unsigned veteran needs verified ExistingPIMP; use
GeneratedRookie=1 only for an explicitly identified generated unsigned rookie.
Do not use guessed veteran values. After the derived passes, verify mirrored
records and allowed-field differences before the authorized test import. Use a
closed test build and a new franchise; a prior save is not a valid readback.
Database/README.md explains the test import and staging commands.

Research and model limits: Database/Research/Rosters/Research Notes.md,
Overall Formula.md and Injury Calibration.md in that same folder.
