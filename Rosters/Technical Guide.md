# Roster Technical Guide

Paths are relative to Madden Mods. Use Python 3.14 and -B to avoid bytecode
output. Reference fit dependencies are pinned in
Database/Research/Rosters/Calibration/requirements.txt (NumPy and pandas).

## Maintained tools and build components

- RERATE.md is the single new-upload procedure. intake27.py verifies and
  extracts RL5. Calibration/Refined/converter.py makes a rating candidate;
  motion.py, policy.py and the frozen distribution references are required
  inputs, not alternate editors. Refined/InitialFA/initial.py is the separate
  evidence-driven opening FA pass.
- current_roster.py captures or verifies read-only archives and can prepare an
  offline paired rating candidate with receipt, POVR/PIMP and depth checks.
  It is not the installer stage. A stale reference produces a refusal.
      python -B Rosters/current_roster.py check "F:/Madden 05/MaddenNext27"
- reset_importance.py and reset_tendencies.py are the maintained derived-field
  writers. Both default to preview. importance.py, tendency.py and
  tendency_calibration.py contain their rules. derived.py supplies the legacy
  position formula and ratings.py translates modern trait codes.
- db_reader.py and build_roster.py provide shared archive parsing, safe rebuild,
  member comparison and readback for current_roster.py, Database, career tools
  and installer staging. These modules do not create a standalone roster.
- injury_calibration.py and injury_upload_context.py implement the evidence
  calculation and reusable matching. apply_injury_ratings.py is the
  SHA-pinned verifier/writer for an authorized PINJ-only migration, not a
  routine rerate step. See Database/Research/Rosters/Injury Calibration.md.
- career_stats_sources.py, career_stats_pbp.py and career_pro_bowl_sources.py
  prepare historical sources. career_stats.py and career_history.py make
  guarded candidates. publish_career_stats.py and publish_career_history.py
  are structural publication commands for the seed archives, not standard
  roster editors. Career Stats Sources.md documents coverage and acquisition.
- test_ratings.py, test_distribution.py and test_match_overall.py run offline;
  from the Rosters directory:
      python -B -m unittest test_ratings test_distribution test_match_overall

Test import, installer staging and rollback belong to Database/README.md.
The live-test roster is not a source or backup for the released installer.

## Source and working data

- Rosters/Research Inputs/Stock DB_TEMPLATES.dat is a licensed original pinned
  PC archive for Calibration/athletic_capture.py. It is ignored in Git and
  never shipped. Verify its SHA-256 in Calibration/hashes.json.
- Rosters/Working Data/M27 and Rosters/Working Data/Stock hold the original pinned RL5 export
  and reusable stock snapshots. Do not overwrite them with new uploads.
- Rosters/Working Data/CareerStats is the shared NFL data cache: original annual
  statistics/snap counts, GSIS/PFR player directory, identity crosswalk and
  working candidates. Used by ratings, injury and optional history/awards
  tools; never prune raw inputs solely based on date.
- Database/Research/Rosters/Calibration/inputs and Calibration/Refined/
  players.csv are frozen model/replay inputs and the verified source-ID map.
  Keep FA400/supplement.csv and the old RosterBalance supplement, which
  Calibration/capture.py reads. Release payloads are not needed for that join.
- Database/Research/Rosters/Durability/Research Data contains public injury/weekly
  roster snapshots and panel evidence for the availability and INJ studies.
  Their snap data is shared from the CareerStats cache.
- Rosters/Working Data/Current is a receipt-checked reference capture only.
  Existing legacy paths remain where shared tools and pinned studies depend on
  them. Use new, named per-task work folders for scratch candidates and
  remove obsolete generated binaries when their receipts/evidence are kept.

## Historical tools

- extract.py, audit.py, stats.txt, viewer.html, test.cjs: stock schema and
  browser atlas. Commands and inputs: Database/Research/Rosters/Conversion
  Evidence.md.
- capacity.py, bio.py and appearance.py reconstruct the original selection,
  metadata and equipment assessments from retained Stock/M27 inputs. They have
  no live or stage writes. Their commands and caveats are in Conversion
  Evidence.md and Appearance.md.
- distribution.py, match_overall.py and curve.html: historical comparison
  algorithms with tested pinned inputs. The refined study consumes the
  distribution benchmark, and offline unit tests check matching mechanics.
  Do not use these earlier results as inputs to the supported converter.
- Retired alternate writers: standalone 2026 population/FA/cap/specialist and
  college/payroll/salary/team-rating builders with obsolete input pins. Their
  verified outcomes remain in the topic research and retained audit receipts.
- Study-specific scripts and small evidence are documented from
  Database/Research/Rosters/Research Notes.md by topic. They do not run at
  game startup or during packaging.

## Recreate optional research dependencies

The local MaddenAmp clone and generated Python caches are not release inputs.
Recreate the exact schema-audit reference only when needed:

  git clone https://github.com/keylimesoda/MaddenAmp "Rosters/Working Data/amp"
  git -C "Rosters/Working Data/amp" checkout f10982720d17b934ec8cd7d3a4dee5e01f6f1acb

For the optional salary research script, recreate the local DuckDB wheel from
the pinned public version (2.0.1, Windows x64 cp312-abi3):
https://pypi.org/project/duckdb/2.0.1/
Use the project-local temporary directory and disable the user pip cache:

  $env:TEMP = "F:\Madden 05\Madden Mods\Rosters\Working Data\SalaryResearch\Temp"
  $env:TMP = $env:TEMP
  New-Item -ItemType Directory -Force -Path $env:TEMP
  py -3 -m pip install --no-cache-dir --target "Rosters/Working Data/SalaryResearch" "duckdb==2.0.1"

The contracts dataset and its pinned source receipt are separate from the
recreatable package files. Keep exact raw roster and historical research
inputs where a later source refresh might return different data.

## Regenerate the 60-season trait player rows

The generated TraitOutcomeStudy/player_seasons.csv (33751108 bytes) was removed
after all 120 exact source Reg/Post save hashes and manifest order verified.
The retained checkpoints.csv SHA-256 is 15fce2de5c7b8ae6a493b73c673e6b308305308edd56a4f0613349b208b9f0f0.
The removed player_seasons.csv SHA-256 was a2cb7529de73f886e92f934eb02f13afbac12980f891a0220cc63cb7370b67a7.
Association and checkpoint evidence remain.

With pandas and NumPy available, from Madden Mods run:

  py -B "Database/Research/Rosters/analyze_career_traits.py" --checkpoint-manifest "Rosters/Working Data/TraitOutcomeStudy/checkpoints.csv" --verify-checkpoints
  py -B "Database/Research/Rosters/analyze_career_traits.py" --checkpoint-manifest "Rosters/Working Data/TraitOutcomeStudy/checkpoints.csv" --write --replace-generated

The manifest restricts the analysis to the same ordered original 60 seasons
even when additional career runs are present. The full numerical analysis
was not rerun as part of the storage cleanup.

Retired FA400 and pre-college/payroll snapshot duplicates were removed only
when an exact byte-identical retained counterpart existed. See Working Data/
Exact Duplicate Cleanup.json for original path, retained path and SHA-256.
The retained files can be copied back if a historical tool needs its old
path; no current release or roster source was changed.
