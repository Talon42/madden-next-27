# Four refinements to Core14

**Use blend24 for further offline work. Hold implementation.** This candidate improves positional balance and breaks the lifetime link to a rookie learning draw. It still overproduces elite players early, falls short of 95+ late and has too little evidence of genuine late breakouts.

Parent Core14 from [Decision.md](Decision.md). No accepted franchise baseline. Audit v2.5.0, unchanged RAT-02 through 08 and PRG-01 through 03b. Seventeen exploratory variants, four shared seeds 401-404 and SIM-014/018 donor environments, 136 modeled 30-year paths. Same SIM-018 incoming supply, retention model and extrapolation as [Methods.md](Methods.md). No new draft, salary or simulation settings. All comparisons here are modeled, including the refreshed parent. They share a small seed set used in selection. No claim of independent confirmation.

## Career variation

Replace the permanent player draw Z with Z next = 0.72 Z + sqrt(1 - 0.72 squared) times a new independent standard normal draw each year. Keep the separate annual shock and physical wear draw. The starting draw's coefficient falls to 0.14 after six transitions. Completed learning remains. Use learning scale 24 instead of 22 because faster turnover reduces the number of sustained exceptional learners.

Among bottom-quartile initial draws, 14.12% gained at least four OVR by service year seven, versus 0% in the fixed-draw comparison. Among top-quartile draws, 9.04% gained at most one, versus 0.98%. These are averages conditional on club membership at both observations, across generated entrants through 2048. A poor initial draw is still a disadvantage. The bust measure concerns learning, not draft round.

An important miss persists. Among players rostered in service years three and seven, 4.07% started that interval below 80 and gained three or more, versus 4.28% for Core14. Early recovery improved, late blooming did not. A future test should reserve some practice for role changes after service year three. Do not guarantee a breakout.

## Performance

Keep the small signed QB correction. At each event recompute cumulative sum of confidence times the clipped B2 residual. For HB, WR, TE pay one technique point when the sum reaches 3.3. For primary DL, LB and DB use 1.65 because their confidence is halved. DL get TAK, LB/DB get AWR, HB get BTK, WR/TE get CTH. Use only the difference from the prior cumulative award. A subsequent slump can reverse the provisional bonus but never take it below zero. No repeated points for crossing twice. No box-score award for OL, K or P. Practice still responds to participation. No evidence means no new performance credit or penalty.

This paid only 10.8 non-QB bonuses per league season on average at the last evaluation. Too rare to promise most users a visible reward. In Years 11-15 the matched QB-only variant blendQuiet yielded 110.11 / 29.02 elite counts versus 112.98 / 30.15 with bonuses. This is a small observational screen. Human play and deliberate stat farming remain untested. Verify bonus frequency by position and display progress before increasing it.

## Balance

From Core14, multiply the training dose by 1.28 for CB and 0.60 for MLB. Use a QB learning-factor floor of 0.45 before the existing diminishing returns. These large positional multipliers are provisional. The QB floor limits practice busts. Signed accuracy adjustments remain available. Add preseason STA conditioning of min(7, max(0,80-STA) times 0.28) times max(0,1-service/6), stochastically rounded. For club players replace physical STA loss with stochastically rounded 0.09 times max(0,new age-30). FA still use Core14 aging in this screen. Injury rating is untouched by this refinement.

| Years 11-15 | Parent | blend24 |
|---|---:|---:|
| CB 90+ | 6.13 | 12.78 |
| MLB 90+ | 7.18 | 2.63 |
| Primary QB median OVR | 79.38 | 82.63 |
| League STA | 66.15 | 73.54 |
| WR STA | 60.42 | 69.76 |

Opening league STA was 85.60. Large deficits remain even after conditioning. Inspect generated entry and selection before raising all stamina. These simulations do not recalculate injuries or fatigue-driven usage from changed attributes. CB overshoots early at 15.19 and MLB drifts to 1.53 in Years 26-30. Changes are bundled, not individual causal estimates.

## Checkpoint timing

Book 35% of the unadjusted annual learning factor at Pre W3. Add 15% plus 0.4 times window confidence divided by three at each regular W5/W11/W18. Final cumulative factor equals 0.8 plus 0.4 times mean confidence. Recompute cumulative growth against starting traits with shared rounding draws and commit differences. Recalculate native OVR, rerank natural team-position rooms with prior order as tie break and resample the next window by new role and OVR with the same underlying uniform rank. No W17 payment. The first postseason appearance can update evidence once. Age after the season.

| Same blend24 settings, Years 11-15 | 90+ | 95+ | Elite QB |
|---|---:|---:|---:|
| Annual | 101.16 | 24.51 | 4.28 |
| Checkpoints with frozen donor workloads | 106.43 | 26.68 | 4.63 |
| Checkpoints with updated workloads | 112.98 | 30.15 | 5.38 |

The dynamic paths averaged 9.91 newly primary players after preseason reranking and 4.84 / 5.25 / 5.60 after the three regular events. These are assignment changes, not measured starts. Annual vs checkpoint also changes Week 1 measurement because preseason work is visible sooner. Frozen vs dynamic better isolates opportunity feedback.

The opener is already a Week 1 save. Its first preseason is a proxy applied after recording the reference. Later preseason is modeled after market selection, before recording Week 1. No actual preseason stats, weekly injuries, team-consistent opponent outcomes, every eligible playoff boundary, or live coaching decisions were reproduced. PRG-01 remains unverified.

## Audit

| Period | 90+ | 95+ | 99 | QB 90+ |
|---|---:|---:|---:|---:|
| Required | 96-136 | 29-37 | 1-5 | 4-7 |
| 2-5 | 136.66 | 41.39 | 5.17 | 7.63 |
| 6-10 | 127.98 | 37.56 | 5.37 | 6.53 |
| 11-15 | 112.98 | 30.15 | 4.21 | 5.38 |
| 16-25 | 109.55 | 27.26 | 4.20 | 5.70 |
| 26-30 | 104.72 | 24.54 | 3.13 | 5.00 |

First seven complete classes, generated rostered pro years 4-7, equal class weights, averaged 49.25 / 23.75 / 10.15 / 3.09 per 100. All four PRG-03 averages are in range. Later years reuse incoming classes. All unmeasured gates remain untested.

[Period means](refinements.csv) · [Seed and donor results](refinement_paths.csv) · [Position bands](refinement_bands.csv). Learning diagnostics, first-class maturation and event averages are path-wide and repeated across period rows. Run python -B refine.py then python -B refine_results.py from this folder after the original extracts and signals. Earlier arms include annual/frozen/liveOrder with 0.88 persistence and a lighter balance correction, quiet without non-QB bonuses, moderate with a lower QB floor, strong with scale 24, moving without balance changes, dual with stronger corrections, refresh/reset/resetPlus at 0.60 persistence, and blend with scale 23.5. No game integration or staging.
