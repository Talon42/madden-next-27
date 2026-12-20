# Reusable calibration | Opening rosters

[Charts for every room](Atlas.html)  |  [Players](players.csv)  |  [All distributions](distribution.csv)  |  [Model comparisons](summary.csv)  |  [Exceptions](exceptions.csv)

## Decision

**Native PIMP is now integrated.** With final legacy opening affiliations in `TargetTGID`, the converter appends native `converted_PIMP` for clubs and preserves verified FA `ExistingPIMP`. Use `GeneratedRookie=1` only for a genuinely generated unsigned rookie with no previous PIMP; unresolved unsigned rows fail the CLI instead of falling back to the obsolete depth estimator. Without `TargetTGID`, the converter cannot recalculate PIMP. The required canonical final pass is documented in the [roster guide](../../../../../Rosters/README.md#opening-roster-importance-pimp). The production converter applies the provisional INJ-only calibration by default; STA/TGH stay direct-source. See [mechanics and validation](../../Durability/README.md).

Use the refined converter for the next independent roster evaluation. Keep the previous candidate as the distribution benchmark. Neither warrants game import yet. The new rule eliminates a direct employment effect and reduces pressure on defensive skills. It does **not** solve the lower tail. Active sorted mean absolute error rises from 0.32 to 0.35 OVR and FA from 1.79 to 1.80.

| Group | Previous | Refined | Center |
|---|---:|---:|---:|
| Active below 60 |18|27|32|
| Active below 65 |106|111|154|
| Active 65-74 |642|659|598|
| Active 75+ |1011|989|1007|
| Active 90+ |116|114|116|
| Active 95+ |34|34|33|
| Active 99 |4|5|3|
| QB 90+ |6|6|5|
| FA below 60 |53|48|99|
| FA 80+ |8|11|4|

All six disjoint active bands above 74 pass. Below that, 340 at 70-74, 319 at 65-69, 84 at 60-64 and 27 below 60 miss. Active mean 76.50, SD 8.65, median 76, P10/P90 66/88. FA mean 67.04, SD 5.59. Do not convert unsigned status into a skill penalty. Wagner 90, Hill 85 and Decker 84 illustrate that decision.

## Reproduce

Keep this folder under the [original package](../Method.md). Its frozen inputs, unchanged formula, mapping, motion and policy modules are dependencies. Python 3.14 with the original requirements. From this directory run:

    python -B study.py
    python -B checks.py
    python -B tests.py
    python -B verify.py

The first two regenerate the study from original PLAY plus a verified identity/position crosswalk. Only after fitting are current and previous attributes joined. The verifier compares all 61 CSV, SVG and HTML products byte for byte across regeneration. [Test log](tests.txt) includes three held-out cohort checks. The 2,381 players, affiliations and contract data stay linked through the original [metadata](../metadata.csv). No import writer.

For new uploads and conversion commands, use the [canonical rerate guide](../../../../../Rosters/RERATE.md). This folder retains the research model and its read-only replay, not an alternate production workflow. For historical CLI controls, `--no-injury-history` keeps direct-source PINJ. Research scripts importing `convert()` must supply explicit injury inputs to opt into the newer model.

[Configuration](config.json) maps canonical to input headers. RL5 uses PPOS 0-20 (serialized blank means QB only here), POVR, the 18 DIRECT fields in [ratings.py](../ratings.py), PBKT and PTAS/PTAM/PTAD. The latter become rounded mean accuracy. The synthetic legacy-flat-v1 adapter expects POS, OVR, PBTK and single PTHA, with remaining direct codes unchanged. Empty, ambiguous, fractional, missing, out-of-range or incompatible ratings stop processing. Use the same semantic scale and position codes. Version mappings translate columns, not incompatible football concepts.

Only RL5 was found. Exact equality passed across reshuffling, metadata removal, name/ID/team replacements, equivalent single-accuracy schema and repeated conversion. Tiny identical 0 and 99 cohorts and invalid inputs were tested. Dropping each third in turn and comparing remaining players to their full-cohort scores changed OVR by 0.57-0.71 on average. This measures composition sensitivity, not out-of-year accuracy. Raising/lowering source OVR by four with traits fixed produced league-plus-FA means 74.28/73.83 around 74.01. Genuine differences survive, but the rank prior attenuates them. No other commercial edition is validated.

## Algorithm

1. Translate from scratch using the original base mapping. Learn the [movement parameters](movement.csv) on all eligible supplied rows within each destination position. No roster-status variable enters. Use the parent method's median gap, P90-P10 slope, small-sample shrinkage, 25% shared movement correction and smooth upper tail. For LE/RE/DT multiply the learned shift by 1.18 to address their persistent legacy gap. After this mapping let d be positive residual P10 excess over stock, capped at six. With at least 20 rows, subtract 0.75d / (1 + exp((x-median)/4)) from each mapped movement score x in that room, round and clamp. This monotone correction tapers for exceptional athletes. It is a scale hypothesis. Stock maxima never cap a rating.
2. Apply the [eight earlier skill priors](../policy.py) using supplied medians, skipping rooms under eight. For WR break tackle and HB pass block only, large positive source gaps justify testing a limited correction. For median gap d, subtract clip(.35(d-5),0,7)  x  exp(-.5((x-modern median)/20)^2), round and clamp. These fields had large era differences and weak direct OVR leverage. The noBridge comparison shows very little distribution benefit. Confidence is low. Freeze movement, strength, jump, throwing and kicking power, durability and return fields. Keep the parent's eligible skill list, costs and limits except cap both DE awareness and tackling changes at 12.
3. Compute unclipped linear legacy score L on corrected traits. Use midrank F=(average ascending rank-.5)/N within the pooled room. Rank .60 F(source OVR) + .40 F(L). Evaluate the combined active plus FA study integer distribution at those fractional ranks, interpolating through midpoint plotting positions. This rescales reference frequencies to any N. Actual active/FA counts are used only for reporting. Blend the result Q toward source OVR + 1 by alpha=max(.06,8/(8+N)). One point approximates the broad modern-to-target center difference. This term and bounded traits preserve some generation effects.
4. For reference g minimize (L+c*z-g)^2 + .006 sum cost  x  z^2 over allowed shifts and 0-99. Parent coefficients and [bounded solution](../Method.md) apply. Perform four further deterministic updates. Re-rank achieved continuous scores, evaluate the same target quantile Q2 and use initial g + .4(1-alpha)(Q2-Q). This permits a partial change of assignment when lower skill limits prevent the desired order. Retain the original anchor each time. This is a fixed iteration heuristic, without a global optimum claim. Round shifts with ties to even and call unchanged [overall](../derived.py). Stored experimental OVR is a comparator only. Native equivalence remains unverified, with stock errors up to one point.
5. Numeric defaults are design choices. [Summary](summary.csv) compares the same pool and frozen targets. W1 is mean absolute sorted OVR distance. Previous, fixedRanks (no reassignment), standardMovement (no front adjustments or tighter DE protection), noTail, noBridge, rankOnly (small-sample safeguard still applies), absolute20, modern80, endProtect (25% front lift and 10-point caps), tripled/third penalty and a diagnostic 20% wider envelope are included. The wide case reaches 143 below 65 but buys that with unsupported football changes. Low penalty alone gets 114. Fixed ranks yield 108. NoTail gives 108. EndProtect gives 110. Model choice favors a modest depth improvement and physical evidence rather than chasing an exact elite count.

## Why depth misses

[Depth diagnostics](depth.csv) compare low-reference players to stock players below 75, a broader comparator. In HB/WR/LE/RE/DT/CB order, the numbers capable of reaching below 65 under the final bounds are 1/1/1/4/8/5. Stock had 8/19/3/5/9/24 on different room sizes. The small number attainable for skill positions cannot be explained by optimizer penalties alone. HB and WR low-reference awareness already averages 49.6 and 52.2 vs stock depth 58.0 and 57.2. CB is 48.2 vs 55.0. More blanket cuts would damage their profiles. Compact modern speed and receiving ranges, the legacy weights and unusually athletic fringe players can coexist with missing specialist skills in the translation.

DE raw tackling medians exceed stock by four/three points and awareness by five/three. Previous -12 tackling and -9 awareness therefore mostly represented OVR compensation. Refined changes still average -9.49/-9.61 tackling and -7.10/-7.36 awareness. Low-reference DE tackling averages 64.9/66.0 against stock depth 71.6/71.5. This is a risk, not evidence of deficient modern technique. The historical LE/RE tackle correlations of .54/.52 support protecting order, not a point penalty. Revisit defensive archetype mapping before relaxing limits. Keep the under-65 target as a warning and re-estimate it by actual roster depth and usage on another edition before changing it. Separate FA size assumptions from ability.

[Role sample](league_roles.csv) uses source depth zero, then >=25% prior usage, then years pro <=1, then listed reserve or unknown, with FA separate. Usage is [2025 regular-season snaps](../../Distribution/snap_2025.csv), summed maximum offensive/defensive game share divided by 17, unique exact name matches only. Missing is unknown. Specialists and injured players are poorly covered. Draft round above seven is an undrafted proxy. First/rotation/development/backup counts 612/431/325/264, with mean experience 4.88/4.81/.39/4.51 years and undrafted shares 14/13/20/28%. Among 186 matched backups usage averages 9.8%, versus 15.3% for 348 matched FAs. FAs average 4.48 years and 36.5% undrafted. In [126 shared cells](paired.csv) matching position, five-point source OVR and experience 0-1/2-4/5+, equal-cell reserve minus FA gaps are .30 source, 1.75 previous and 1.02 refined. This includes within-cell differences in skills. Only relabeling the same rows establishes status invariance. Changing pool membership can still affect peers.

## Trait, performance and market evidence

[All traits](traits.csv) includes within-position order reversals, spread ratios and largest shifts. Median within-player profile rank agreement is .985 across both populations. HB catching and TE run block have weaker rank preservation (.82/.86). K/P accuracy spreads are about 86% of source. [Physical checks](physical.csv) reuse the [documented measurement joins](../Method.md). Negative time correlations indicate faster players score higher. DE and DT speed ordering remains strong. [Above-stock flags](athletes.csv) retain measured times where available. Do not interpret absent drills as confirmed athletic exceptions. Bench and vertical are imperfect proxies. Strength and jumping remain untouched even where historical scales diverge.

[Performance](performance.csv) uses existing 2023-25 workload-qualified ranks and the archived QB Index. On 44 QBs, experimental/previous/refined correlations are .667/.661/.665. The Week 15 comparison drops .773 to .716. The earlier experimental QB review used editorial ranks, so this comparison favors it. On 45 TEs, raw modern .360, direct .441, experimental .497, previous .391 and refined .381 indicate that emphasizing modern order sacrifices some receiving agreement. Musgrave and Engram contribute large increases in absolute percentile error versus experimental. Watson and Stafford do so for QB. See [matched errors](rank_errors.csv). Receiving EPA omits blocking, passing omits rushing, and availability affects opportunity. Controlled QB accuracy/awareness responses and TE usage associations in [research notes](../../Research%20Notes.md) justify monitoring these fields without fitting raw modern statistics or assuming causation.

[Market exposure](market.csv) prices every active slot at the [frozen veteran quote grid](../../Distribution/salary.csv) using the same service-floor assumption as the distribution study. Annual replacement quotes divided by 32  x  $301.2M fall from 61.60% to 60.96% installed and 77.19% to 76.35% experimental VetMid. Installed QB share moves 3.57% to 3.61%, still well below the study's 8.29% NFL hit benchmark. These definitions differ and this is not actual contract payroll. No salaries or simulation settings changed.

[Review queue](exceptions.csv) flags references outside reachable limits by more than half a point, rank movements above 15 places, skill changes >=14 or profile correlation below .90. The [player file](players.csv) retains source IDs, raw mapping inputs, direct/current/previous/converted traits, all alternative Overalls, rank and bounds. The [distribution table](distribution.csv) includes every integer, band and cumulative threshold for clubs and FAs. All outputs are diagnostics only.
