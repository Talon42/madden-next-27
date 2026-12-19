# 2026 Player Salary Implementation Plan

> Historical plan for importing opening roster contracts, not the ongoing veteran demand experiment. Edit current default roster data through the [Database workflow](../../README.md). For generated contracts, see [Negotiations](Negotiations.md).

[Project page](https://chatgpt.com/space/page_9eb830996bc08191849604f407fb1dc1) · [Global finance plan](Technical%20Implementation%20Plan.md) · [Roster research](../Rosters/SalaryResearch.md) · [Proposed contracts](../../../Rosters/Local/SalaryResearch/combined_contracts.csv)

Apply the proposed contracts to new MaddenNext27 franchises after the global finance changes pass their own tests. Keep the existing bonus amounts, including estimates. Change a bonus only for a documented invalid contract, storage limit or reproducible gameplay failure. This plan covers staging and verification. No salary build has passed in-game testing yet.

## Inputs and scope

Use the December 15 installer roster with 1,759 assigned players across 32 clubs. Preserve the 622 free agents, player ratings, equipment, depth charts, staff and existing franchise saves. The shipped 2005 roster is a comparison fixture only.

Use `Rosters/Local/SalaryResearch/combined_contracts.csv` as the proposed input. Join it to `Rosters/Local/Current/MaddenNext27.ros` by PGID and check team and name. Reject duplicates, missing assignments, extra rows and stale hashes. Record the source and review flags per player. Reconcile any later installer build against both archive hashes before reusing the mapping.

The [nflverse contracts dataset](https://github.com/nflverse/nflverse-data/releases/tag/contracts) supplies Over The Cap records. Use Madden 27 for identity checks only. Keep reported signing bonuses, estimates, assumed zeros and the conversion proxy distinguishable. For the 52 unmatched players, retain one year at the [2026 minimum](https://operations.nfl.com/calendar-events/nfl-free-agency/types-of-free-agents/) using roster experience as a credited-season estimate and zero bonus.

## Convert the contract

Count the opening season as a remaining year. Check paid seasons, options and trades against the contract history. Exclude void years with no playing obligation. Flag uncertain expiration dates for review.

Combine a pending extension with the current deal. Keep the current annual rate, using the prior deal average where that is the available estimate. Add the extension years once to both total and remaining years. Trim elapsed years first to fit seven slots.

**Acceptance case.** A five-year deal with two seasons left at $50M per year plus three more at $55M becomes seven total, five remaining, $350M inclusive of bonus and $250M in remaining flat charges. The current slot is 2. The extension rate does not enter the calculation.

The proposal combines 103 extensions. Patrick Mahomes has eight projected paid seasons. The provisional seven-year entry ends in 2032 and omits 2033. Record that exception explicitly and decide how to handle the eighth season before release. The trial has no automatic renewal.

## Encode and stage

Use $10,000 per unit. Round dollar amounts once to the nearest unit, with half units rounded up. Keep the original dollars and rounding differences in the audit. For flattened extensions multiply the rounded annual rate by the encoded term. For ordinary deals preserve the rounded inclusive total. Allocate any installment remainder deterministically and reconcile every unit.

| Field | Required behavior |
|---|---|
| PCON and PCYL | Store total and remaining years. Require 1 ≤ PCYL ≤ PCON ≤ 7. |
| PTSA | Inclusive contract total, up to 65,535 units. |
| PSBO | Total bonus, at most PTSA and 8,191 units. |
| PVCO, PVTS and PVSB | Test against the primary fields before enabling writes. The source has 49 PTSA and PVTS differences. |
| PSA0–6 and PSB0–6 | Franchise base and bonus installments. All bonus slots sum to PSBO. All base slots plus PSBO sum to PTSA. |
| PCSA | Current charge equals base plus bonus at slot PCON minus PCYL. PCSA and each annual base must fit 16,383 units. |

Add a separate salary staging command alongside `current_roster.py`. Preserve the ratings-only guard. Write only approved contract fields to a fresh local candidate. Rebuild `DB_TEMPLATES.dat` member 5 and the corresponding `DB_TEAMS.dat` club members 0–31 from one mapping. Preserve free-agent member 228. Recalculate checksums and read both archives back. Compare every player and every unaffected field and member against the input.

The roster stores totals. A new franchise generates the annual installments. Measure that schedule before deciding whether a separate initialization step is necessary. If it differs from the desired flat extension charges, isolate the difference on a disposable save and test a correction there. Never assume the roster alone forces equal yearly charges.

## Validate the franchise

1. **Preflight.** Verify roster and source hashes, all 1,759 joins, seven-slot bounds, nonnegative bases and bonus limits. Review near-total bonuses against generated base salaries and the game's actual minimum rules. Keep high percentages unchanged unless a specific check fails. Log failures by player and field without silently clamping values.
2. **Opening season.** Install to a disposable destination. Start a new franchise with penalties enabled and the [$301.2M cap](https://www.nfl.com/news/nfl-announces-2026-salary-cap-set-at-301-2-million-per-team). Verify SCAD and the approved 8% SCIP and SLIP settings. Do not apply annual growth to signed installments. Match franchise players by team, name and corroborating attributes because PGIDs can change.
3. **Reconciliation.** Compare all generated contract fields with the staged values and Team Salaries. Sum PCSA by club and reconcile current penalties separately. Record cap room, expirations, minimum offers and any teams unable to transact. Recompute all 32 payrolls from the combined proposal and the generated save. The earlier payroll.csv predates combined extensions. Allow small overages for review without padding or scaling player pay to hit the cap.
4. **Transactions.** Compare a no-transaction control with a cut and a trade on separate copies. Use a four-year deal with $12M bonus, one completed year and equal bonus installments. Track the $9M unamortized amount through TCP0, TCP1, displayed penalties and cap room before and after each move, reload and rollover. Repeat with zero bonus and a large bonus. Verify timing and avoid charging the current installment twice.
5. **Rollover.** Check a rookie, final-year veteran, minimum deal, combined extension and high-bonus contract. Continuing deals lose one remaining year and advance one slot. Confirm expiring deals leave the schedule, new offers are viable and CPU clubs can sign and release players. Save, reload and repeat through the seven-year boundary. Include the finance plan's long-term overflow tests.

## Delivery and rollback

Keep a receipt with source and output hashes, build version, field differences, per-player exceptions, team reconciliations and test saves identified by hash. The stock comparison confirmed the four main contract fields for 1,616 matched players and the charge arithmetic for 1,754 save records. These checks establish the field mapping. Modern salary generation, release penalties and rollover still require runtime verification.

Compose both archives with the existing roster and finance builds before packaging. Use one declared writer per archive, pin input and output hashes, reject conflicting edits and run installer profile and negative tests. Verify a fresh install, game startup and a playable franchise. Roll back by discarding the candidate and rebuilding from the last verified installer. Preserve original media, working installations and user saves.

## Reproduce the research baseline

From `Madden Mods/Rosters`, follow [SalaryResearch.md](../Rosters/SalaryResearch.md) for the pinned dataset and DuckDB. Save any manual decisions outside the generated CSVs. Running the [archived extension test](../Rosters/extension_test.py) regenerates the earlier research tables and the combined proposal. Compare the results with these December 15 SHA-256 values before staging. A difference requires a new comparison and receipt.

| Input | SHA-256 |
|---|---|
| Local/Current/MaddenNext27.ros | `fbc79c2c3cb1fe58dc0d6122a90227cca75e3836d504e8cc0a15c48243a58a39` |
| Local/Current/DB_TEMPLATES.dat | `145d7f082bc0ec137e83c34c16460e2554334a47dd2e8b652ca97236212be00d` |
| Local/Current/DB_TEAMS.dat | `defce04dacb24e93b4d091215b42a2c4f671ac0f7a75e445ff9b95236528e4f3` |
| Local/SalaryResearch/combined_contracts.csv | `fabf14aaeb5dd29c5519fa35b82471b08cbd4437dc707fd9a1e4510a562abb8b` |

## First 2026 salary candidate

From the Rosters folder, run python -B stage_salaries.py --out Local/SalaryCandidate-2026
against the pinned baseline. Use a new SalaryCandidate-* output directory for
each experiment. The source, approved contract fields, and checksums are
verified. Both archives and the matching editable MaddenNext27.ros are in
Local/SalaryCandidate-2026, with a receipt, player audit and club projection.

All 1,759 assigned players were updated across 32 clubs, with the 622 free
agents and all non-contract bits unchanged. Only PCON, PCYL, PTSA and PSBO
were written. Unverified PV* fields remain unchanged in the main candidate;
a separate explicit --mirror-trial option is available for controlled A/B
testing, not release. No PCSA, installment curves, finance rules, existing
saves, main install files or installer inputs were changed.

14 clubs exceed $301.2M in the flat-pay proxy; the highest is San Francisco
at $364.15M. These are not Madden-generated cap charges. No pay was scaled
or padded. The audit carries 487 source-review flags; Mahomes' provisionally
unrepresented 2033 season is still flagged. The plan's global-finance and
native-contract validation gates still apply before deployment.

## Main test installation

Jacob approved installing the four-field candidate directly into MaddenNext27.
The two local game archives and the editable Current roster have matching
verified hashes. This is not an installer release or in-game verification.
The untouched pre-salary baseline and receipt are in Rosters/Local/PreSalary2026.
Reproduce from Rosters with python -B stage_salaries.py --baseline
Local/PreSalary2026 --out Local/SalaryCandidate-Recheck (on one line).
The game test uses a new franchise; existing saves were not changed.
