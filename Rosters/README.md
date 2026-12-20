# Rosters

The default roster supplies player traits, bios, positions, clubs, contracts,
depth assignments, and historical statistics when a new franchise is created.
These edits do not rewrite any existing franchise save.

## What can I change?

Start here for hand edits to the current roster. Use Rosters/RERATE.md instead
for a full conversion from a new Madden roster upload. Paths below are relative
to the Madden Mods repository.

- Player ratings and identity: Database/TEMPLATES.PLAY.csv is the league copy;
  team and free-agent copies in Database/TEAMS.*.PLAY.csv must match. Use
  Database/_TableIndex.md to find the right table mirror, using the PGID and
  exact player identity rather than row number or name alone.
- Native attributes such as PAWR, PSPD, PTHA, PINJ, PSTA and PTGH are 0-99.
  A CSV edit does not automatically update stored POVR, native importance,
  tendency, the depth chart or a cached team Overall.
- Read Rosters/RERATE.md for derived values and safety checks. The cap, contract
  negotiation rules and career-history source files are separate systems.

## Worked example

Suppose a QB in the opening roster has PAWR 70 and should have 72. Verify his
PGID, PAWR and native position in TEMPLATES.PLAY.csv and the team's PLAY mirror.
Edit PAWR in the paired copies and recalculate his stored POVR with the exact
native position estimator documented in
Database/Research/Rosters/Overall Formula.md. Recalculate club PIMP and native
PTEN as described in Rosters/RERATE.md. Do not edit PGID, depth assignment,
salary or unrelated fields. Review the CSV diff, close the test game and use
Database/_Test Import.cmd for the authorized test import. Check the updated
attribute in a fresh franchise. To undo, restore those reviewed CSV rows and
their derived values, then repeat the test import. Existing saves do not change.
This example is hypothetical; no opening player is edited by this guide.

## What is here?

- RERATE.md: supported conversion steps, exact commands and review gates.
- Technical Guide.md: current tools/build consumers, working inputs and outputs,
  and why older compatibility paths remain.
- Career Stats Sources.md: source IDs and public statistical data used for
  career histories and awards; read this before refreshing the season cache.
- Python modules beside this guide: native readback and roster development
  components. Some are kept only to reproduce prior research and are not inputs
  to the installer. See the Technical Guide for the distinction.
- Ignored working data: original RL5 and stock captures, NFL source/cache
  inputs, current scratch receipts and authorized candidate outputs. These are
  not installed files. Never publish copyrighted originals or large exports.

No independent roster DLL is required. The installer uses the staged Database
archives, not the scratch copy under Rosters. Database/README.md is authoritative
for import, stage, and rollback safeguards.
