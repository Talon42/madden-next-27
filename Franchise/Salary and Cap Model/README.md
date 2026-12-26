SALARY AND CAP MODEL - Madden NEXT 27
===================================

Use this offline utility for two purposes.

1. Calculate actual contract charges and cap room from a saved Week 1 roster.
2. Compare salary pricing on the same observed roster and season, with the
   same contract moves and signing dates held fixed.

Both read existing archives and saves in place using the CRC-checked project
parser. Python 3.10+ is sufficient. Use -B to keep interpreter caches out of
the shared parser folder. Paths in this guide are relative to Madden Mods;
run the following commands from this Salary and Cap Model folder.

    python -B franchise.py calculate --run latest --season 2032
    python -B franchise.py compare --run latest --season 2032 --candidate staged_salary
    python -B -m unittest -v

Use --team CIN to focus the console on one club. The CSVs still contain all
32 teams. Omitting --season selects the last archived Week 1 in that run.
The --run choices are latest, prior, modern30 and joint30. Their actual run
IDs and data are resolved in data.py. --help shows the supported commands.

CAP ACCOUNTING
--------------
CAP-03 defines the ledger check. Saved PLAY.PCSA is the player cap charge.
The active slot is PCON minus PCYL; its PSA plus PSB must equal PCSA. All
amounts are converted from native $10,000 units to dollars.

    Observed charge = sum of saved PCSA + current TEAM.TCP0
    Observed room   = saved SLRI.SCAD - observed charge

TEAM.TCP1 is shown separately as the saved next-year penalty. It is not part
of the current room calculation. TMSA is a stored team cache; its residual
is TMSA minus the player charges and current dead money. Slot discrepancies
and cache residuals are reported separately from spending.

CAP-05 measures Week 1 league-wide cap usage against the approved 90% target,
with 85-95% on a complete rolling three-season average. The calculator reports
the actual percentages. No per-club spending floor is imposed. Under $5M
room and under 2% of the current cap are two separate tight-room indicators.

The player CSV includes the saved base and bonus schedules, current slot and
charge, next slot if still under contract, headline total and bonus, and
remaining bonus after the current slot. These are observed contract data.
The eligibility bounds use saved INJY by team/player ID. Injured-reserve
players are unavailable and other uncertain injury status yields a range.
The two/three replacement flags stress the applicable floor after any roster
deficit. They indicate funding risk for that snapshot.

FIXED-ROSTER COMPARISON
-----------------------
The compare command reads the archived Reg sequence from 2026 through the
selected season. Opening deals remain inherited unless the candidate makes
an explicit opening adjustment. At each inferred new signing it estimates
the price change using the ratio of candidate to captured demand anchors,
retains the observed term and base/bonus profile, and carries the repriced
schedule until the observed deal changes. It uses each archived observation's
roster memberships. The signing OVR and timing are estimates because Week 1
snapshots alone cannot resolve every transaction or exact negotiation quote.

A drafted first contract is identified by slot and inferred service at signing
regardless of term. Current four-year rookie slots use the native pick-scale
ratio. Legacy drafted contracts retain their recorded terms and schedules
unless --modern-rookie-overlay is selected, which is explicitly an estimate.

The observed accounting columns contain the saved PCSA, TCP0 and cap. The
modeled scenario applies the repriced-schedule difference to observed player
charges on that exact roster. The primary room delta holds saved current TCP0
fixed and includes it once. estimated_dead_delta_usd and the room with that
estimate are provided separately for the previous inferred-departure penalty
calculation; its timing and amount need native verification. The modeled
columns show pricing sensitivities and do not establish actual CPU roster
responses, transaction outcomes or a release verdict.

WORKED COMPARISON
-----------------
Compare the installed pricing captured by the latest career with the staged
salary profile on Reg2032. The staged archive matches its receipt and differs
from installed in 13 non-QB tier-6 SIDO anchors. The command reads it without
editing either archive. Run from this folder:

    python -B franchise.py calculate --run latest --season 2032 --team CIN
    python -B franchise.py compare --run latest --season 2032 --candidate staged_salary --team CIN

Results for the saved roster and the fixed pricing sensitivity (rounded):

                                  Observed       Staged sensitivity
  League cap usage                93.14%          96.23% (+3.09 pp)
  Rolling three-year usage        92.77%          95.80%
  Player cap charge               $12.596B        $13.018B (+$421.8M)
  Teams under $5M room            6               15
  Teams over cap                  0               14
  Cincinnati room                 $0.09M          -$11.06M

Current league dead money is $138.54M in both columns. The 2032 saved slots
and team caches reconcile for all 32 clubs. Inferred dead-money delta is zero
in this example. A modeled club over cap identifies price pressure on that
fixed roster, since signings and roster decisions remain observed rather than
rerun. To reproduce the no-change comparison, select --candidate baseline.

CONFIGURATION AND OUTPUT
------------------------
config.json holds offline settings only. The preserved cap and salary growth
rates are 0.06. Defaults use captured demand anchors and service floors.
The candidates include baseline (captured), staged_salary (staged profile),
opening_only (inherited base -5%), elite_taper (tier-7 base -20%), rebalanced
(tier-specific veteran multipliers), and larger_cap ($320M starting cap).
These are existing pricing sensitivities. Select a named candidate with
--candidate, or use --candidate baseline --salary-profile installed/staged
to select an explicit independent native pricing profile. Candidate anchor,
ceiling, floor, rookie and opening adjustments affect only the offline model.

All output belongs to Model Outputs/Local/ (existing root ignore rule).
Default folder names include command, run, season and candidate. The optional
--output argument selects a single folder name there. Each result is limited
to the selected saved season, with three-year context in league.csv; the
history itself is read in place. No game files or saved franchises are copied.

  league.csv        Observed usage and totals, separate modeled results/deltas
                    and rolling usage if all three checkpoints exist.
  clubs.csv         All 32 clubs, cap, charges, room, cache residual, eligibility
                    bounds, and tight-room and replacement indicators.
  contracts.csv     Each rostered contract and saved schedule; comparison adds
                    modeled contract components and individual price delta.
  salary_profiles.csv and salary_profile_differences.csv (compare only)
                    Named archive anchors, hashes and changed monetary cells.

FILES
-----
  franchise.py   Supported CLI and accounting/comparison output.
  data.py        Read-only adapter to Rosters/db_reader.py, archive profiles.
  model.py       Shared contract schedule, pricing and replay logic. Experimental
                 roster forecast routines are retained here, unused by the CLI.
  config.json    Offline calculator and pricing sensitivity configuration.
  test_model.py  Focused native accounting and fixed-roster regression tests.
  Shelved Forecast Research/  Reversible research source/config/tests. See its
                 short note for the archived evidence and condition for reopening.
  Model Outputs/Local/  Ignored results, including earlier research evidence.

Consult Franchise/Franchise Audit Checklist.md, Franchise/Budgets/README.md,
Database/Research/Budgets/Research Notes.md and Negotiations.md for the governing
finance evidence. The utility reads the selected observed save and documented
archive profiles. It does not require any game deployment or new franchise.

VETERAN CONTRACT AND REQUIRED-REPLACEMENT DIAGNOSTICS
---------------------------------------------------
For archived Trial54/55/65 contract vintage, renewal, cap-share,
composition and specific injury affordability research, see
Veteran Contract Diagnostics.md. Run:

    python -B contract_economics.py --run all
    python -B contract_economics.py --incident-only

This is separate from fixed-roster repricing and does not change prices or
game data.
