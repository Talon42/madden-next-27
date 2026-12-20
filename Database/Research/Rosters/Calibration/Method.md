# Madden NEXT 27 | Opening-roster calibration

> Raw game-table exports, per-player diagnostic/source records and generated player atlases remain in the local project; they are intentionally excluded from Git. Aggregate tables, own algorithms, charts and methodology are versioned. Recreate local datasets from the pinned inputs and documented extraction commands; links to local evidence require the working dataset.

**19 December 2026 · Dry run · Original RL5 to Madden 2005 PC**

**Subsequent native rating research (December 19).** See [Importance and durability](../Durability/README.md) for the recovered `70AE00` team-based IMP formula, validated across stock and both historical careers, plus the played-game fatigue, quick-simulation injury and toughness paths. The proposed next converter revision derives affiliated-player PIMP after final club membership/position/Overall, holds inherited FA values, and retains the existing direct durability mapping. The previous distribution-only injury/stamina/toughness trials are historical diagnostics. Neither the proposed IMP rule nor another durability mapping has been approved or implemented.

[Overall charts](Atlas.html) · [Athletic comparison](Athletics.html) · [Attribute decisions](Audit.html) · [Players](players.csv) · [Validation](validation.csv) · [Remaining misses](misses.csv)

## Recommendation

Use **movement calibration followed by selective, bounded skill fitting** as the next review candidate. The order matters. Starting directly with football skills would charge defenders for a change in athletic scales. Calibrating movement first removes 208 of the 377 excess 90+ players (55.2%) and 57 of the 115 excess 99s (49.6%) relative to the original target. These are sequential, model-dependent differences. They do not prove athletes became slower or identify the game's internal calculation.

| 1,759 club players | Mean | 80+ | 85+ | 90+ | 95+ | 99 |
|---|---:|---:|---:|---:|---:|---:|
| Madden 27 source |74.97|420|206|95|38|5|
| Unadjusted legacy translation |84.45|1,297|893|493|220|118|
| Current experimental, recomputed |77.28|714|433|197|57|6|
| Movement alone |81.67|1,119|608|285|122|61|
| Movement plus independent skill corrections |81.71|1,111|606|286|119|59|
| **Final candidate** |**76.73**|**677**|**337**|**116**|**34**|**4**|
| Study center |76.41|677|335|116|33|3|

Six QBs clear 90. Allen 98, Burrow 96, Mahomes 94, Jackson 94, Williams 91 and Stafford 90. Purdy and Lawrence are at 89. The group is inside the original four-to-seven interval. Other top-end checks also pass. The four 99s are Surtain, Chase, Parsons and Crosby. Parsons' reference was 96 but even the permitted cuts leave him at 99. Resist changing his measurements to resolve that difference.

**The lower tail remains too strong.** 344 players at 70–74 versus 327, 298 at 65–69 versus 271, 88 at 60–64 versus 122, and 18 below 60 versus 32 all miss the league tolerances. At 65+ the total 1,653 exceeds the maximum 1,632. The other nine cumulative tests pass. Thirteen global integer cells miss. In the 21 individual rooms, 2,073/2,100 integers, 195/210 bands and 204/210 cumulative checks pass. Many integers have no players. Read these alongside the magnitude of the misses.

| Pos | N | Direct | Athletic | Corrected | Final | Target | MAE | Integer | Bands | Cumulative |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QB | 87 | 21 | 13 | 13 | 6 | 5 | 0.11 | 0 | 0 | 0 |
| HB | 122 | 21 | 15 | 14 | 6 | 6 | 0.63 | 4 | 3 | 1 |
| FB | 16 | 6 | 5 | 5 | 1 | 1 | 0.12 | 0 | 0 | 0 |
| WR | 190 | 34 | 29 | 29 | 13 | 13 | 0.48 | 7 | 3 | 1 |
| TE | 98 | 60 | 25 | 22 | 5 | 5 | 0.26 | 0 | 0 | 0 |
| LT | 67 | 13 | 10 | 11 | 6 | 6 | 0.0 | 0 | 0 | 0 |
| LG | 61 | 5 | 3 | 3 | 4 | 4 | 0.0 | 0 | 0 | 0 |
| C | 67 | 8 | 4 | 7 | 4 | 4 | 0.01 | 0 | 0 | 0 |
| RG | 68 | 6 | 4 | 5 | 4 | 4 | 0.0 | 0 | 0 | 0 |
| RT | 61 | 3 | 2 | 2 | 4 | 4 | 0.02 | 0 | 0 | 0 |
| LE | 83 | 67 | 19 | 19 | 6 | 6 | 1.04 | 2 | 2 | 2 |
| RE | 74 | 56 | 18 | 18 | 6 | 6 | 0.99 | 3 | 1 | 1 |
| DT | 165 | 51 | 31 | 31 | 10 | 10 | 0.65 | 5 | 3 | 1 |
| LOLB | 64 | 8 | 4 | 4 | 4 | 4 | 0.11 | 0 | 0 | 0 |
| MLB | 67 | 10 | 6 | 6 | 5 | 5 | 0.01 | 0 | 0 | 0 |
| ROLB | 66 | 21 | 11 | 11 | 4 | 4 | 0.17 | 0 | 0 | 0 |
| CB | 175 | 31 | 28 | 28 | 11 | 11 | 0.37 | 3 | 3 | 0 |
| FS | 86 | 27 | 18 | 18 | 4 | 4 | 0.07 | 0 | 0 | 0 |
| SS | 78 | 28 | 23 | 23 | 4 | 4 | 0.06 | 0 | 0 | 0 |
| K | 32 | 11 | 11 | 11 | 5 | 6 | 0.28 | 2 | 0 | 0 |
| P | 32 | 6 | 6 | 6 | 4 | 4 | 0.19 | 1 | 0 | 0 |

Counts in the middle columns are 90+ at each stage. MAE is the within-room mean absolute difference in sorted Overall from target. The final three columns count integer, disjoint band and cumulative failures. See [all cells](distribution.csv) for counts, percentages and signed deviations. The study's phase-specific current values are separate from this source-driven run.

The 622 FAs have their own references. Mean 66.95, eight at 80+ versus four desired, one 90+ against zero planned (Bobby Wagner, 91). Six FA bands and five cumulative checks miss. These are real gaps, including established unsigned players and numerous depth players who cannot be pushed lower without further trait changes. The FA mean sorted error 1.79 is worse than the current experimental 1.65. Zero-year players stay inside their existing rooms.

## Frozen inputs and identity

This calculation uses the 1,759 club and 622 free-agent identities of the [distribution study](../Distribution/Study.md), including zero-year players in their assigned rooms. The current DB_TEMPLATES.dat still matched the study digest 68485033… at capture. No installed asset is needed for a rerun.

* Original source is Rosters/Working Data/M27/ROSTER-Official, Madden-27-RL5-9280390, SHA-256 74156b370de1dd7f421747b015b8a5fd93cf71906b15c0d09bbcd9ebef930264. The supplied label does not establish its publication date. [Capture](capture.py) used the project's intake reader to check the PLAY export against decoded binary rows. The full raw [PLAY export](inputs/PLAY.csv) is frozen here.
* Join the 2,232 original portrait slots, 100 FA400 supplements and 49 December balance additions via [IDs](inputs/ids.csv). One to one on both sides. All source names match receipts and 43 current names differ by suffix removal or truncation. Current names pass prefix checks. Use retained position for evaluation, including 34 club and 15 FA changes. Raw PPOS absence means code zero. [Metadata](metadata.csv) retains current fields except ratings and derived values. Preserve the original team, money and IDs in this current snapshot. The modern source team is informational.
* [Mapping](ratings.py) matches all 20 base fields for all 2,232 earlier raw translations. Direct copies are PSPD PSTR PAWR PAGI PACC PCTH PCAR PJMP PTAK PTHP PPBK PRBK PKPR PKAC PKRT PSTA PINJ PTGH. PBKT becomes PBTK. PTHA = floor((PTAS + PTAM + PTAD + 1)/3). The generic source PTHA is retained only for inspection. Unmapped route, coverage, pass-rush and other modern specialties do not become fictional legacy traits. Modern OVR helps retain information that the 20-field formula loses. PIMP is depth dependent, outside the estimator and left unassigned in the proposal. [Reference values](importance_reference.csv) stay separate.
* No required mapped ratings are missing. Stop on missing inputs and list IDs and fields. Seek a corrected source or flag the row for a future interval analysis. No legacy value or cohort mean fills a hole. Height and encoded weight agree throughout. Three omitted PWGT zeros decode to 160 lb and are flagged as uncertain defaults for Blake Grupe, KaVontae Turpin and Kalif Raymond. Preserve them without treating them as confirmed measurements. No independent combine verification is claimed.
* Source traits, source Overall, retained room and population, era-scale estimates and [frozen study counts](inputs/ratings.csv) drive the fit. Current values are comparators. The input files and copied code are pinned in [hashes.json](hashes.json). Individual evidence checks are held out of the fit.



## Independent athletic calibration

The pinned raw PC archive is Rosters/Research Inputs/Stock DB_TEMPLATES.dat (recovered from the original Xbox-label stock capture). Its full SHA-256 14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae matches the stock Patch 6 pin. Member 5 is byte-identical to the earlier stock member. [Extraction](athletic_capture.py) verifies identities, position, five traits and Overall against the stock export. Original club samples are 1,728 PC and 1,932 RL5, excluding FA, historical teams and modern position 21. The fitted cohort uses 1,759 retained clubs. A move changes the destination room, never the raw values.

[Quantiles](movement_quantiles.csv) include min, P10/25/50/75/90/95/99 and max for all five snapshots. Use the all rows for calibration. First means matching team, ID and primary position with depth zero. Reserve means a positive matched slot. A second WR can start. Missing entries are unknown. Stock has 670 first, 928 reserve, 130 unknown. RL5 has 614/939/379. Retained rows carry the original role when listed, even if reassigned. [Median, mean and tail differences](inflation.csv) show that the gap varies both by role and trait.

| position | PSPD | PACC | PAGI | PSTR | PJMP |
| --- | --- | --- | --- | --- | --- |
| QB | 27.0 | 28.5 | 22.5 | 6.0 | 28.0 |
| HB | 2.5 | 2.0 | 0.5 | 5.0 | 16.0 |
| FB | 13.0 | 8.5 | 9.5 | 8.0 | 24.5 |
| WR | 2.0 | 2.5 | 0.0 | 11.0 | 3.0 |
| TE | 15.0 | 14.0 | 14.0 | 4.0 | 22.0 |
| LT | 18.0 | 3.0 | 15.0 | -3.0 | 46.0 |
| LG | 17.0 | 6.0 | 15.0 | 0.0 | 50.0 |
| C | 15.0 | 5.5 | 12.5 | -1.0 | 47.0 |
| RG | 17.5 | 6.0 | 14.5 | -2.0 | 49.0 |
| RT | 18.0 | 5.5 | 12.5 | -3.0 | 45.0 |
| LE | 15.0 | 12.0 | 12.5 | 2.0 | 29.0 |
| RE | 12.0 | 9.0 | 12.0 | 4.0 | 29.0 |
| DT | 12.0 | 6.0 | 6.0 | 1.0 | 28.0 |
| LOLB | 10.0 | 7.5 | 3.5 | 1.0 | 24.0 |
| MLB | 10.0 | 10.0 | 8.0 | -3.0 | 25.0 |
| ROLB | 10.0 | 9.0 | 4.5 | 0.0 | 21.0 |
| CB | 1.0 | 2.0 | -2.0 | 9.0 | 1.0 |
| FS | 4.0 | 4.0 | 0.5 | 3.5 | 5.0 |
| SS | 4.0 | 5.0 | 1.0 | 2.0 | 8.0 |
| K | 28.0 | 28.0 | 17.0 | 16.0 | 30.0 |
| P | 22.5 | 19.0 | 17.0 | 16.0 | 39.5 |

Positive entries indicate higher modern medians. For example LT speed increases 18 points while acceleration rises only three and P90 acceleration falls 5.8. Left ends gain 15/12/12.5 in speed, acceleration and agility. MLB gains 10/10/8. Modern QB composition includes more runners. K/P have unusually low original movement ranges. Avoid literal era equivalence. Jump differs by 45–50 points on the line, but does not directly enter OL Overall. Strength differs by −3 to 0 on OL. No reliable evidence justifies remapping jump or strength globally. Preserve both, all arm and kick power, and all size fields. A high jump rating in an OL room is a scale flag, not proof of exceptional leaping.

### Mapping learned without Overall

For each position and each of SPD/ACC/AGI let m and o be modern and old medians, S and T their P90−P10 spans and n the smaller room size. Define r = .9n/(n+8). This discounts small samples and retains a modern component. First estimate d = r clip(m−o,−17,17), then D = .75d + .25 mean(d for the three movement traits at that position). This retains trait differences and limits distortion of the joint profile. Define slope b = 1 + .45r (clip(T/max(1,S),.7,1.5)−1). Use a partial spread adjustment because of role/era changes and noisy tail estimates.

    width = max(2, S/7)
    tail(x) = 1/(1 + exp(−(x − modern_P90 − 2)/width))
    adjusted(x) = clip(round(x + (b−1)(x−m) − D + .55 max(D,0) tail(x)),0,99)

The upper tail recovers part of a positive deduction smoothly. Slopes stay positive before rounding. [All 6,300 input cases](movement_lookup.csv) are checked for monotonicity. [Parameters](movement_coefficients.csv) give every knot and coefficient. Use the same curve for club and FA within a room. The 17-point cap, .45 spread, .55 tail and bandwidth are protective assumptions. They limit dependence on historic extremes. No player-specific exception changes the curve.

The [joint-profile test](profile_test.csv) compared shared weights 0, .25, .40 and .60. The number of clubs' players with at least a ten-point change in any SPD–ACC, SPD–AGI or ACC–AGI gap fell from 103 to 9, 3 and 0. Choose .25 to remove most large changes while retaining the league median ACC−SPD gap of three and most of each independent correction. Nine remaining flags, four LT, four RG and one LG, merit review. [Profiles](profiles.csv) records each pair's correlation and separation.

### Independent measurements and exceptions

The existing roster research covers biometrics, historic distribution experiments and simulation traits. I found no separate reusable player-level timed combine file in this workspace before sourcing the following. The [nflverse PFR extract](https://github.com/nflverse/nflverse-data/releases/tag/combine) and [dictionary](https://nflreadr.nflverse.com/articles/dictionary_combine.html) supply forty, cone, shuttle, bench and vertical. The [official and mixed archives](https://github.com/array-carpenter/nfl-draft-data/blob/master/docs/SCHEMAS.md) supplement 10-yard splits. Frozen CSVs were retrieved December 19. Match unique normalized name and estimated entry year 2026−PYRP, remove punctuation and common suffixes, require height within two inches and weight within 35 lb and reject default mass. These are probable matches. No missing time is inferred. Draft measurements are imperfect estimates of current ability.

Of 881 club splits, 134 use the official archive, 745 are mixed combine/pro-day evidence with weaker provenance and two are independently checked on NFL.com. [Dallas Turner](https://www.nfl.com/news/2024-nfl-scouting-combine-what-we-learned-during-thursday-s-activities-in-indianapolis) ran 4.46/1.54. [Armand Membou](https://fantasy-www.nfl.com/news/2025-nfl-combine-stock-up-stock-down-day-4) ran 4.91/1.74. Their proposed SPD/ACC are 83/85 and 64/72 respectively. Keep timed evidence separate from rating units. The model uses it to assess scale and rank retention, never as a manual bonus. [Player measurements](movement_players.csv) include source tags and all deltas.

[Spearman checks](measurements.csv) use higher-is-better signed times and require eight observations. Across club positions, modern → calibrated correlations are .959 → .947 with 40 time (1,008), .846 → .821 with split (881), .826 → .799 with shuttle (561) and .904 → .850 with cone (513). Bench and vertical remain .779 and .933. Between-position ordering degrades somewhat, especially cone. This is a cost of restoring legacy separation. Within positions monotonicity preserves ordering apart from ties. A modern timed rank is not an objective Madden score.

[Exceptions](exceptions.csv) lists every above-stock maximum on the five audited physical fields. Among 267 active SPD/ACC/AGI exceptions, 117 involve the specialist scale gap. Seventy-two have an upper-quartile drill check, 25 warrant review, nine have small comparison samples and 161 lack measurements. Compare higher-is-better midranks among matched club peers, averaging available cone/shuttle percentiles for agility. Stock maxima are never ceilings. Adebawore's 4.49 supports exceptional DT speed 82 against a stock max 70. Jordan Davis's 4.78 supports 74 and Membou's 4.91 supports RT speed 64 versus 59. These justify the direction of the exception only. The unsupported specialist cases remain uncertainties, not verified elite athletes.

## Full selective audit

[Browse all decisions](Audit.html) · [462 position/field records](decisions.csv) · [Full quantiles](audit_quantiles.csv) · [Modern-only source fields](modern_only.csv)

Of 420 base position/field pairs, 63 movement mappings are rescaled, 84 physical pairs retained, 56 football skill pairs eligible for the bounded fit, 133 football skills retained, and 84 insufficiently understood pairs held. The 42 other records document derived OVR and importance handling. PIMP is a different scale (modern median about 10 versus 55 stock). Its raw value is archived. Keep current metadata unchanged rather than introducing a new depth estimate. OVR is a derived football summary. It never acts as an independently writable decision. The modern-only inventory includes possible non-rating codes for transparency. Retain all raw values. No standalone legacy counterparts are invented.

Report era medians and full quantiles before comparing. A mapped minus stock median ≥3 means higher, ≤−3 lower, else comparable. This descriptive flag does not trigger automatic normalization. For PTHA separate the generic source field from the three-depth translation. For PBTK use PBKT. The 05 PORC field crosswalk is inferred from field names and usage patterns. PORC values are raw table weights, not marginal OVR effects. PINW attribution to injury is provisional. Empty PORC fields mean unavailable. Project sensitivity is the unrounded partial derivative, zero for omitted inputs. Historical association values in the audit carry outcome code and sample size, from both careers' all subset. Confidence covers the conversion choice, not causality. Prioritize controlled results, then repeated role evidence and scouting, with stock medians only as context. Where field-level NFL evidence is absent, keep confidence low.

### Correct before fitting

Start with translated raw traits, apply movement, then make **eight limited skill corrections** before looking at target percentiles. Eligible cases have a plausible outcome link and an absolute median gap of at least five. They are HB carrying (fumbles), WR awareness (YAC), TE catching (receptions/drops) and run blocking across all five OL rooms (unit rushing and pancakes). These are scale hypotheses, not observed per-player changes. For each, define m as full modern median and d = clip(.30 × median gap, −4,4). Apply round(x − d exp(−.5((x−m)/16)²)). The bell-shaped change protects exceptional players, retains order and discounts the historical reference. The width is a broad rating neighborhood, not a fitted standard deviation. No adjustment to OL pass blocking is made in this first step because the sack evidence is weak. All eight centers and signs appear in the audit. This pass alone slightly increases 90+ from 285 to 286. It is independent of the target.

PINJ, PSTA, PTGH and PKRT are held across positions. In particular the large injury gap gives no measured injury probability. No injury normalization or tendency edit. Off-role traits, weakly justified QB/receiver break-tackle changes, HB pass blocking and LB catching are locked. Only meaningful contributors listed in [policy.py](policy.py) can move during the fit. A movement permitted by the policy is a plausible conversion interval, not proof a player deserves that exact change.

## Equations and implementation

Let x be the 20-vector after movement and selective skill corrections. Let L(x) = h + c·x be the **unrounded and uncapped** legacy score. For standard positions the project weights w give c = w/10 and h = base − 5Σw. For K use −177 + .218 PAWR + 1.28 PKPR + 1.47 PKAC. For P use −183 + .218 PAWR + 1.50 PKPR + 1.33 PKAC. Full coefficients and aliases are preserved in [derived.py](derived.py). Every displayed legacy Overall comes from its unchanged overall() with the original summation order, rounding and clamp. The linear surrogate separates players above the 99 cap during fitting. See [formula notes](../Overall%20Formula.md).

On 2,009 original PC players, 1,643 match stored Overall exactly, mean absolute error 0.182 and maximum one. On the 2,381 current players, 322 match exactly, error 2.796 and maximum 12. Older trait edits left cached ratings stale. Neither comparison identifies the native formula exactly. The proposal has no native readback.

### Reference curve

Group by current primary position and club/FA status. No role-specific exceptions within a room. For n players sort the study's exact integer frequencies into t₁…tₙ. Define Q(q) by linear interpolation through ((j−.5)/n,tⱼ), extending endpoints flat. Use midrank F(v) = (ascending average rank − .5)/n. Ties share the same percentile.

1. Compute b = .60 F(modern OVR) + .40 F(L(x)). Modern rankings carry position skills omitted in 2005. The second term protects legacy-relevant differences such as awareness and physical traits. Re-rank b so averaging percentiles does not collapse the tails.
2. Club reference g = Q(F(b)). Tied inputs interpolate equally. No ID tiebreak. No explicit 90 or 95 cutoff in the loss. Fit each position on the frozen complete cohort, never on an isolated player or previous proposal.
3. For free agents let D be the club mean target minus club mean L at this position. Set α = .85 / (1 + exp((modern OVR−78)/3)). Use g = α Q_FA(F_FA(b)) + (1−α)(L(x)+D). This gives ordinary depth the separate FA reference while letting unusual unsigned talent approach the club conversion. The pivot near the starter boundary, three-point transition and 85% maximum are design assumptions. A market-status change can move g. Reassess status before any import.
4. The study minimum and maximum counts are acceptance tests, not hard feasibility constraints. Rank targets are soft individual references. Independent fitting is a tractable approximation to matching sorted distributions. The solution need not retain the order of g.

### Trait fit

For adjustable fields find shifts z minimizing

    (L(x) + c·z − g)² + λ Σⱼ wⱼ zⱼ²     with λ = .012 / fidelity = .006

subject to max(−Bⱼ,−xⱼ) ≤ zⱼ ≤ min(Bⱼ,99−xⱼ). Here w denotes cost, separate from formula weights. Only eligible policy fields with positive estimator coefficients may move. The seven physical traits are now frozen. All other traits stay equal to x. The same positive quadratic costs apply in either direction. They preserve a player's starting vector while permitting larger changes where the two scales diverge. The following weights are reviewable judgments, not estimated simulation coefficients.

| Field | Cost | Maximum absolute shift |
|---|---:|---:|
| PAWR | 1 | 12 QB, 5 K/P, 15 elsewhere |
| PTHA | 2.2 | 8 QB |
| PKAC | 3 | 5 K/P |
| PTAK | 1.6 | 14 ends, 12 DT, 10 LB and secondary |
| PCTH | 1.6 | 14 WR, 10 HB/FB/TE and secondary |
| PCAR | 1.7 | 9 HB |
| PPBK and PRBK | 1.6 | 10 OL/FB/TE |
| PBTK | 1.5 | 13 HB |

[Parameters](parameters.csv) gives coefficients, bounds, costs and D by room. The strictly convex problem has a unique continuous minimum. Set zⱼ = clip(μ cⱼ/wⱼ,lower,upper). Solve c·z + λμ = g−L(x) by 45 bisections on [−500,500]. This interval covers the bounded solutions for the snapshot. Round x+z to nearest integer, ties even. Recalculate Overall. This is a rounded continuous solution, with no discrete search to chase a one-point miss. The movement rule changes continuously until a bound, the percentile grid and final integer rounding add discreteness. A fixed cohort avoids processing-order dependence.

### Evidence behind protection

The [controlled experiments and unit studies](../Research%20Notes.md) and [associations](inputs/association.csv) inform trait selection and protection costs. QB accuracy treatment yielded 60.68% versus 52.26% completions. Awareness yielded 59.21% versus 54.91% and fewer sacks. Throw power mainly changed yards per attempt. Preserve arm strength and penalize accuracy movement. Awareness still matters. Review the mean QB PTHA change −4.83 and PAWR −7.38 carefully. K accuracy separated FG rates 83.66% versus 62.37%. P power separated net averages 34.87 versus 32.58. Both support a strict power lock and small PKAC allowance.

HB acceleration had adjusted rank correlation +.45 with YPC. WR catching was associated with lower drops and +.37 reception share within depth. TE speed had +.51 share association. The five-man line study found average run blocking +.263/+.305 with team YPC and pass blocking −.079/−.092 with sacks per dropback. Usage, depth, scheme and playing time confound these results. They support preserving movement, protecting catching, carrying and blocking, and avoiding strength cuts. They do not identify literal native coefficients or justify correcting simulation opportunity through player ratings.


## Comparisons and remaining problems

The [sensitivity tests](sensitivity.csv) rerun the full process. [Alternatives](alternatives.csv) reports every player. Weighted positional sorted MAE pools the 21 within-room distances. Global sorted MAE allows cancellation across positions.

* A position-specific offset replaces the requested per-player OVR change by each club room's mean target minus mean corrected score. It uses the same bounds and weighted projection. This monotone translation away from rating limits yields 124 elites, 13 at 99, nine 90+ QBs and 2.17 points of positional error. It misses dispersion badly.
* With no movement correction the same selective skill policy yields 140 elites, eight at 99 and 1.31 points of error. Preferred calibration yields 116, four and 0.33. Movement changes 4,985 club ratings, with no further athletic changes during the technical fit. The added skill shifts average 16.30 absolute points per player summed across 20 traits. LE/RE tackling shifts average −11.87/−12.00, and awareness −9.20/−9.12. Review defensive skills before adoption.
* Multiplying the movement correction by .75/1.10 produces 119/117 elites and eight/six elite QBs. Changing modern rank weight from .60 to .40/.80 moves 661/593 club Overalls, 29/13 by at least three. The elite counts are 116/117. Doubling the regularization (fidelity one) gives 118 and six 99s. Increasing fidelity to three saves just .015 point of positional error. Applying 1.5× cost to skill fields other than awareness and break tackle yields 117 elites. Removing the eight early corrections changes 107 players' OVRs and gives 117 elites.
* Shrinking all skill limits to 75% (nearest even) gives 123 elites and 0.87 error. Widening to 125% gives 115, 0.14 error, five elite QBs and three 99s. That version changes 56 club grades by at least three against preferred. Tighter constraints preserve evidence at the cost of a crowded upper tail. Wider constraints give little reason to trust the extra football-skill movement. Do not select weights solely for the headline count.

### Limits and outliers

[Reachability](feasibility.csv) recomputes the minimum and maximum from all permitted skill bounds. All adjustable coefficients are positive so these endpoints bound every feasible grade. 179 club and 199 FA individual references are outside by more than half a point. This is conditional on both the chosen rank assignment and these policy limits. [Misses](misses.csv) counts players forced inside each interval and those whose ranges intersect it. A forced count above maximum or possible count below minimum proves a marginal conflict even with reassignment. There are 23 such active and 38 FA checks including overlapping aggregates. A feasible marginal range does not prove joint attainability.

At most one HB and one WR can reach 60–64 against targets eight and nine. Kameron Johnson and CJ Donaldson stop at 65 against 54. Tyler Batty stops at 65 against 56. No edits are authorized to close those gaps. A changed roster composition or genuinely new skill evidence would be required. The misses are concentrated in HB, WR, LE, RE, DT and CB bands. Revisit assignment and role first.

* [Reversals](reversals.csv) counts 2,037 reversed and 1,941 newly tied pairs among 89,351 initially distinct within-position club OVR pairs. The global source rank correlation is .952. Biggest gains include Sai'vion Jones (+39.5 places), with Otito Ogbonnia down 36.5. The median within-player 20-trait rank correlation is .985, partly driven by unchanged fields. TE run block (13.18% reversed pairs), HB catching (12.75%) and FB catching (10.26%) need archetype review. A high OVR correlation does not certify those individual traits.
* K accuracy falls from 18 distinct grades to 14 with 73% of original standard deviation. P accuracy retains 86% of its spread. These are compression flags. 328 preferred club grades are multiples of five versus 351 modern. The four 99s are within tolerance. [Outlier flags](outliers.csv) mark absolute goal gaps over four, changes ≥20, position switches, defaults or unusually low physical values, rank moves ≥15, worst eligible trait movement ≥30% of room size, sensitivity spans ≥5 or within-player rank correlation below .90. Sensitivity spans omit the offset and no-movement baselines. [Movement flags](movement_players.csv) and above-stock exceptions are independent checks.

### Modern football cross-checks

[Correlations](crosscheck.csv) use matched active players only, average tied ranks, no trait adjustments. The [prior study](../Distribution/Study.md) freezes 2023–25 nflverse performance estimates. Use its exact-name/position screens, treating them as provisional. In QB/HB/WR/TE order, sample sizes are 44/48/86/45. Proposed rank correlations .661/.002/.455/.391 compare with experimental .667/−.053/.448/.497. The HB per-carry EPA screen has near-zero association. Receiver opportunity, blocking and QB rushing confound single-metric grades. TE results weaken. Do not infer that the fit improves NFL realism everywhere.

The [2025 QB Index](https://www.nfl.com/news/ranking-all-63-starting-quarterbacks-from-the-2025-nfl-season) and the project's archived Week 15 snapshot give .892 (54) and .712 (31), versus .906/.773 experimental. Keep the prior QB candidate as an external comparator. [NFL.com's 2025 defender review](https://www.nfl.com/news/scariest-nfl-defenders-to-block-in-2025-ranking-the-top-five-right-now) places Garrett and Parsons together at the top. Both are 98+ here. This supports the tier and offers no basis for deciding between adjacent integers. No matched individual scouting grades were established for the whole league. Use [evidence.csv](evidence.csv) to see exact coverage. Defensive, specialist and line scores remain particularly dependent on the original roster and position model.

## Reproducibility and validation

Run from the unpacked directory using Python 3.14 with the versions in [requirements.txt](requirements.txt). The script also recognizes the previously installed study dependencies when present. No network or game access is needed. Do not use optimized Python because checks must execute.

    python -B run.py
    python -B verify.py

The first command rebuilds the analytical CSVs, HTML and SVGs. The second runs twice in fresh processes and compares file hashes. Both executions agreed on the [output manifest](outputs.json). [Capture](capture.py) and [stock verification](athletic_capture.py) record one-time project provenance and are unnecessary for normal calculation. The [frozen hashes](hashes.json) protect the included tables and original mapping code. Routine recalculation reads no prior output as a feature. A new source snapshot requires its own ID receipts, compatible population counts and new hashes. Do not disable validation or silently fit partial cohorts.

Read [players.csv](players.csv) by current PGID. SourcePGID is separate. Raw includes all mapped source components. Direct, athletic, corrected, current and proposed prefixes distinguish stages. Fit is proposed minus corrected, delta is proposed minus direct, and vs_current compares the experimental snapshot. Rank change is modern minus proposed ordinal, positive for improvement. [Impact](impact.csv) summarizes each stage. [Attributes](attributes.csv) uses matched translated fields for apples-to-apples comparisons. Raw throw components and the source generic PTHA are in [raw attributes](raw_attributes.csv). [Parameters](parameters.csv) and [decision rows](decisions.csv) specify the position policy. [Overall quantiles](quantiles.csv) retain all percentiles. HTML charts are offline and [standalone SVG sheets](charts) cover every position and both populations.

The main checks enforce source alignment, identity uniqueness, domain limits, monotonic movement, protected traits, per-field bounds, global sums, stock and cached residual reporting, and SVG validity. Results are a design candidate only. Keep all identities, teams, contracts, tendencies and other non-rating fields unchanged. No roster writer, game launch, simulation, salary change or installer action is included.
