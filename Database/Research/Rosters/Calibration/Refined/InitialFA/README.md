# Initial free agents | 19 December 2026

This page records the standalone FA calculation and historical inputs, not the main upload converter. Start with [RERATE.md](../../../../../../Rosters/RERATE.md) for the complete candidate workflow. [initial.py](initial.py) applies the separate optional evidence-driven FA adjustment. Run python -B study.py in this folder to regenerate all 2,381 rows from the pinned RL5 PLAY export. No game, salary, progression or database writes. Identification uses the original TGID, not the later club. Of 449 source FAs retained for conversion, 402 remain unsigned and 47 have clubs. Another 220 club-source players entered the final FA pool. Only the 449 qualify, including 13 whose ratings changed after being assigned to clubs. This is an initial conversion only. Never apply it on later releases or signings.

## Test-build correction (19 December 2026)

The study exports below preserve the original research comparison (source TGID eligibility). The reusable calculator now accepts optional `opening_TGID` in the raw input, and emits both `source_FA` and `opening_FA`. When supplied, the opening affiliation controls eligibility; the source affiliation is kept for provenance. This prevents penalizing previously unsigned players placed on clubs and includes former club players in the simulated opening pool. For an unchanged source roster, omit the column.

The installed native test import uses the pinned original RL5 roster, Week 14 participation evidence, the final opening team affiliation, and all 20 regenerated attributes plus project-derived Overall. 622 opening free agents were eligible; 94 changed OVR, with no club-player FA deduction. The import verified exactly two copies of all 2,381 players across 34 physical PLAY tables and changed 92,932 cells (both copies). All other fields and non-PLAY tables, including contracts, salaries, depth charts, and the native OVR formula remained unchanged. Native in-game Overall refresh and season outcomes remain unverified. Reconciliation of real-world transactions is a separate roster-data operation before a final release. See `Rosters/Working Data/Calibration-Opening-Trial/receipt.json`.

## Results and decision

Use the Week 14 version for a retrospective roster with recent evidence. For a strictly preseason replay use opening_only instead. The two answer different questions. The 2026 snapshot cannot validate itself out of sample. Do not assume a missed game means diminished talent.

| Source FAs | Mean | 75+ | 80+ | 85+ | 90+ |
|---|---:|---:|---:|---:|---:|
| Untreated conversion |69.71|78|20|3|1|
| Through 2025 only |69.43|67|18|2|1|
| Through 2026 Week 14 |69.18|58|13|1|0|

103 OVRs change in the recent case. Ages 18-24, 25-27, 28-30, 31-33 and 34+ lose 0.00, 0.02, 0.34, 1.58 and 2.91 points on average. All 60 youngest players retain their OVR. The 622 destination FAs have eight 80+, zero 85+ and 49 below 60. The prior four and 99 targets remain unmet. This exercise addresses veteran availability, not a manufactured replacement tail.

Wagner moves from 90 to 83. His prior-year workload alone leaves him at 90. The recent file records one appearance at 22% defensive share, 1.57% across 14 weeks. [Detroit's practice squad announcement](https://www.detroitlions.com/news/notebook-lions-sign-wagner-to-practice-squad-pacheco-returns-to-practice) corroborates late activity. His result follows the common MLB curve. Reid stays at 86 with substantial recent usage. No names enter rating equations.

## Reusable equations

[Parameters](model.json) are conservative scenario assumptions, not fitted age coefficients. Use a complete raw eligible CSV with the parent schema, source TGID, PAGE and PYRP (serialized blank means rookie), plus optional aligned evidence columns gap, usage, performance, documented_drop. Run python -B initial.py raw.csv candidate.csv --schema RL5 with a new destination. The study supplies evidence separately by aligned row. Future versions need the correct source FA code and year-specific evidence. Missing evidence yields no inactivity penalty. No previous output is used as input.

Let S be logistic. Career exposure = S((age - position midpoint)/2)  x  S((experience - 6)/2). Midpoints are 29 HB, 30 CB, 31 WR/FB/linebackers, 32 TE/ends/safeties, 33 DT/OL, 36 QB and 38 K/P. These encode differing role longevity with broad transitions. For W observed weeks, gap is the larger of weeks since last appearance and 0.85  x  max(0,W-1-games). This allows a bye and prevents one brief return from resetting exposure. A prior-year match with no current appearance gets W. No match gets zero effective gap. Usage is total weekly greater offensive/defensive snap fraction divided by observed weeks (17 games for full year), capped at one. K/P use games listed.

    risk = 9  x  career exposure  x  (1-exp(-gap/5))
            x  (1-0.8 min(usage/0.60,1))  x  (1+0.4(0.5-performance))
    credit = max(0, source OVR-base converted OVR) + documented_drop
    desired reduction = risk  x  exp(-0.7 credit / max(0.01,risk))

Only source FAs qualify. Credit discounts already lower converted grades (208 cases). It is a conservative overlap proxy, not proof of source aging. A single original year cannot identify an EA age adjustment. Enter only independently established prior age-related loss in documented_drop, default zero. Older survivors have higher source ratings on average, making cross-sectional age regression unreliable. Require inactivity evidence even at advanced ages.

Among the parent's eligible football skills, minimize squared residual to desired reduction plus 0.006 times weighted squared incremental changes. Reuse the parent costs and coefficient vector, nonnegative cuts only, constrained by remaining room above original policy minima. Solve by 45 bisections, round attributes to even, and recompute the unchanged project estimator. No independent OVR writes, fixed deductions, special names or FA rating ceilings. All movement, power and other protected values stay frozen. Results remain estimated until native readback.

## Evidence and validation

[Snap counts](https://github.com/nflverse/nflverse-data/releases/tag/snap_counts) use 2024-25 files from Distribution and retained 2026 snaps.csv through Week 14. Match unique exact name to one PFR ID over adjacent seasons, exclude ambiguous names. 270/449 have recent links. Absence can reflect injury, retirement, spelling or coverage. 104 have recent appearances and four reach half-season usage. These are participation proxies, not a verified census of players still available. For a prospective check, among 349 prior-linked FAs, 10/17 preseason 80+ players appeared versus 86/332 below 80. Three of those 17 reached half usage. Untreated 80+ yielded 11/19 appearances. This modest separation supports retaining viable unsigned veterans but cannot establish an optimal elite count.

[Regular-season stats](https://github.com/nflverse/nflverse-data/releases/tag/stats_player) use retained 2026 stats.csv and Distribution's 2025 file. Rank EPA per attempt/carry/target within QB/HB/WR/TE at 200/100/50/40 opportunities. Missing or unsupported roles receive neutral 0.5. Only two source FAs qualify in the current snapshot, and disabling performance changes no aggregate OVR results. No individual defensive grades were inferred. Recent season totals may include the partial next week. The strict preseason comparator excludes all 2026 data.

[Distribution](distribution.csv) contains every represented position and age group for source, destination, assigned and club samples. Lowering/raising the scale from 9 to 6/12 yields 16/12 source players at 80+ versus 13 central. The high-end outcome is sensitive to evidence timing. [Player diagnostics](players.csv) include raw mapping through the parent stages, original source keys, linked evidence, requested loss, initial attributes and derived OVR. [Opening validation](availability_opening_only.csv) and [unadjusted comparison](availability_converted_POVR.csv) use the prior-linked cohort. Tests verify repeatability, unchanged non-FA rows, no loss without evidence, protected physical ratings and the original feasible lower bounds.
For opening day use [opening_players.csv](opening_players.csv). Its initial columns use only preseason evidence.
