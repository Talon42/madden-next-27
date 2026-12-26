# Paired low-tier live research diagnostic

Maintained read-only tool; no game, installed file, archive, journal, or
salary/finance changes. Run from Replacement Engine:

python -B paired_lowtier_live.py --plan "<paired-experiment plan.json>" --output "<new report JSON under F:/Madden 05>"

Checks the paired-experiment manifest, identical cloned save/ledger, each
run config and each recorded checkpoint save/ledger hash binding using
the existing simulator verification functions. A mismatch stops analysis.
Treat the plan's common pretreatment Camp save as the starting cohort,
not a later Reg save already affected by preseason progression.
Same exact composite identity (PGID, POID, name, height, college, birth
season and entry season), age <=25, pro0-3, starting club OVR60-64,
all eligible starters/backs/unassigned, excluding specialists and FB.
Tackle/guard/end/OLB sides share grouped position identity.

For the approved start Camp2027, cohort is 53 players, six QB and 47
non-QB. The report tracks these exact starting identities at all
available common checkpoints. Next Reg2028 is the primary same-group
club65-69 transition. Camp2028 is annual rollover, shown separately.
The second season's Post2028 is supplemental and not the next annual
rollover. >=65, >=75, FA, inactive, unobserved/missing and changed group
are separately recorded. Denominator always includes all starting
identities, including those no longer on clubs. Disappearance is not
proven retirement.

Club60-64/50-59/full band shares, league 85/90/95/99, normalized
position-player core counts, QB raw counts/age/65-79/80+/85+/90+/95+
and K/P separately are stock/guardrail context. QB ages are club
snapshot ages, not season-long participant ages. No salary metric
is assessed.

A/A dry test from Camp2026: initial cohort49; Reg2027 common endpoint
parent6 exact65-69 and10 >=65 vs challenger7 and11. Parent stalled
before Post2027, and challenger-only Post2027 is retained as unpaired,
not imputed. The actual A/B starts at the different verified Camp2027.
This is one matched-state research pair, not independent statistical
evidence; native RNG divergence already demonstrated by A/A. Report
both branch status and incomplete/failed checkpoints, no fabricated
outcome. Do not infer a promotion or full franchise audit pass.

Use paired_checkpoints -> Reg2028 -> paired_delta -> ALL for primary
paired difference (pp, counts, discordant outcomes); QB/non_QB split
directly below. Use Camp2028 to distinguish annual roster/aging
transition from next preseason. Compare stock_delta for aggregate
band and age changes. Keep exact same-group and all-club retention
separate, since the latter is not the primary endpoint.
