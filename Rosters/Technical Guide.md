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
