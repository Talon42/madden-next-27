# Global SPD / ACC / AGI — opening-roster risk screen

## Question and decision

Can the global athletic charts from [Codex research](codex://threads/01a2a446-5705-76f2-9d36-83798778ba25) replace the current conversion without wild Overall changes? **A cautious speed-only pilot is supportable; a wholesale three-attribute conversion is not yet.** No roster, game, installer, audit target, or progression rule was changed. This is a sensitivity experiment, not demonstrated on-field or quick-sim calibration. Use the same physical chart for any position and use neither OVR nor positional quotas to determine a measured attribute.

## Exact roster and Overall baseline

The installed and staged DB_TEMPLATES SHA-256 both equal `3359ee76ac7eef85d0ce737cd8e56233228124534a0dde707175a1d913fbeec5`. Exact 2,381 modern opening identities (native TGID1–32: 1,760 club players; TGID1009:621 FA). The 1,696 non-K/P club players are the RAT-02–05 population. Modern source is the already-pinned Madden 27 PLAY and identity crosswalk; name storage truncations checked per field. The calculations use **actual active member9 PORC** and the original native `70A750` equation reconstructed and independently instruction-tested in [Native.md](../../../Franchise/Player%20Progression/Native%20Research/Native.md#ovr-editor-and-draft-entry). All active OVR values in every variant agree with the pinned shared-model formula bridge `15bea3f26ec84cad5becb821aa62fae0ec25c0a12401728819c36aeb4008912f`; K/P have zero speed/burst/agility contribution. The older general roster estimator is not used.

Baseline **without any athletic changes**: stored position-player mean76.225, 90+/95+/99 =100/28/5, QB90+=5; native recalculation mean76.212, 100/32/4, QB5. Across all 2,381 players 660 cached OVRs differ from native, MAE0.278, −2 to +1. A true native rerating must distinguish this cache-refresh effect from an actual mobility effect. Below, pure-change delta is recalculated candidate minus recalculated baseline; the anchored counterfactual (stored OVR + pure delta, clipped) is a secondary diagnostic, not the native write rule.

## Evidence strength

Inputs in [Calibration](Calibration/Method.md): [nflverse PFR combine extract](https://github.com/nflverse/nflverse-data/releases/tag/combine), [separate official/mixed archive schemas](https://github.com/array-carpenter/nfl-draft-data/blob/master/docs/SCHEMAS.md). Match exact unique normalized name + mapped source entry year (2026−modern years pro), height ±2in, weight ±35lb; reject missing/default mass or nonunique source. These are probable identities and standardized historical drills, not direct current speed tracking. Use the official archive preferentially, then PFR combine and exclude disagreement above .04 seconds sprint / .10 change-direction from strict. Two verified NFL.com split values Dallas Turner and Armand Membou retained. Mixed combine/pro-day evidence has timing/provenance uncertainty. 13 matched 40 values conflict between primary archives; no direct tracking bank was available.

| Trait | Strict all 2,381 | Strict club 1,760 | With mixed all | With mixed club |
|---|---:|---:|---:|---:|
| SPD | 1,329 (55.8%) | 1,033 (58.7%) | 1,520 | 1,180 |
| ACC | 160 (6.7%) | 136 (7.7%) | 1,136 | 881 |
| AGI (one or both drills) | 782 (32.8%) | 604 (34.3%) | 1,108 | 845 |
| All 3 | 51 | 42 | 766 | 583 |

ACC's apparent coverage mostly comes from weaker mixed pro-day data. A 40 yard time cannot itself establish starting acceleration; one shuttle/cone is not an unbiased measure of change-of-direction; hold missing values. Example: Darien Porter (CB) official 4.30 and separate mixed 1.90 split, when joined, imply **25.57 mph average** over the last 30 yards, not merely peak speed. This is a suspicious cross-trial combination, not evidence he has ACC34. Hold his mixed split and request corroboration; the raw stress scenario retains the original value to show the risk. Only one row hit this conservative >25 mph joint screen.

## Results: same players, other attributes unchanged

| Scenario | Pure OVR mean Δ / MAE | Minimum to maximum Δ | ≥5 pure change | ≥10 | 90+/95+/99, QB90+ native | Stored-anchored 90+/95+/99, QB90+ |
|---|---:|---:|---:|---:|---|---|
| No athletic change | 0 / 0 | 0 | 0 | 0 | 100/32/4,5 | 100/28/5,5 |
| Strict SPD only, direct unaged | +.200/.495 | −5/+7 | 9 | 0 | 109/35/6,5 | 111/32/6,5 |
| **Strict SPD only, confidence/age** | −.018/.343 | −3/+4 | 0 | 0 | 97/31/5,4 | 96/30/5,4 |
| Strict direct all 3, no aging | +.028/.813 | −9/+7 | 38 | 0 | 112/37/6,5 | 112/35/7,5 |
| All sources direct, unaged | −.075/1.348 | −14/+13 | 91 | 4 | 118/37/7,5 | 118/38/8,5 |
| All sources direct, aged | −.864/1.602 | −14/+10 | 141 | 14 | 96/26/4,4 | 94/27/4,4 |
| Half-strength direct, unaged | −.050/.685 | −7/+6 | 6 | 0 | 104/35/4,5 | 105/33/5,5 |
| Confidence/age, all sources guarded | −.317/.742 | −6/+6 | 11 | 0 | 94/29/4,4 | 93/28/4,4 |
| Full source-model fallback, no age | −.449/2.106 | −14/+13 | 124 | 4 | 116/39/8,7 | 113/40/9,7 |
| Confidence age + 25% missing fallback | −.406/.946 | −6/+6 | 12 | 0 | 93/28/4,5 | 92/27/4,5 |

Use RAT-02/03/04 86–126 / 26–34 / 3–7, RAT-05 QB4–7 at the design population1,695 (scale first three). Confidence SPD only clears these opening counts on both native and stored-anchored checks. The strict all-three direct variant narrowly exceeds 95+ on native refresh; broad fallback exceeds 95+ and 99. Do not normalize OVR to quotas or adjust chart results to fit elite counts. RAT-07/08 distribution, RAT-05 positional/elite ages, PLY-01–05, SIM-03/04/05/06 and draft/progression remain independently required.

### Individual evidence and examples

| Player | Current SPD/ACC/AGI | Current stored/native OVR | Strict SPD confidence traits / native OVR | Combined guarded traits / native OVR | Explanation |
|---|---|---|---|---|---|---|
| Derrick Henry | 92/85/83 | 90/91 | **87/85/83 / 89** | 87/84/75 /87 | 2016 4.54, 1.56 mixed, 4.38 shuttle/7.20 cone. Straight chart86, illustrative age-adjusted78 is too strong. Shrink to current ability instead. |
| Xavier Worthy | 99/99/89 | 82/82 | 99/99/89 /82 | 99/99/89 /82 | 4.21 elite plateau; no verified AGI drill. |
| Lamar Jackson | 90/86/87 | 94/93 | 90/86/87 /93 | 90/86/87 /93 | No verified timed drill; don't infer a 40 from anecdotes. |
| Micah Parsons | 81/90/84 | 99/99 | 88/90/84 /99 | 88/90/78 /99 | 4.39 and valid COD drills; genuine high-speed defensive edge, no DE cap. |
| Josh Allen | 78/78/71 | 99/98 | 72/78/71 /97 | 72/77/71 /97 | Old 4.75, age30; mobility while carrying/escaping is not fully measured by timed 40. |
| Dallas Turner | 82/84/73 | 88/88 | 88/84/73 /90 | 88/91/73 /93 | 4.46, verified 1.54, age23; credible upward burst vs prior scale. |
| Penei Sewell | 62/70/49 | 98/98 | 57/70/49 /97 | 57/70/50 /97 | 5.13, no split, leave actual acceleration trait. |
| Jahmyr Gibbs | 99/95/93 | 98/98 | 96/95/93 /97 | 96/95/93 /97 | 4.36 maps94 on chart, confidence shrinks toward current. |
| Saquon Barkley | 95/93/91 | 89/90 | 92/93/91 /89 | 92/92/84 /87 | 4.40, 1.54; 4.24 shuttle is one noisy agility proxy. Full age adjustment would be harsher. |

The strongest raw swings are **not all credible**: unaged Von Miller at37 becomes 81→94 OVR on old drills; Montez Sweat85→98, Jadeveon Clowney83→94 and Darien Porter76→62. First-candidate max +4: Trey Moore (76→85 SPD, 74→78 OVR). Kwity Paye SPD71→81/84→87 OVR; Shemar Stewart74→82/76→79; Laiatu Latu71→79/82→85. These are supported by unique sprint matches, not position-specific adjustments. Guarded all-three still gives −6 for Devin Singletary, Ray Davis, Seth McGowan and Adam Randall, driven especially by AGI, while Chop Robinson/Trey Moore rise +6. That is a reason to independently validate COD mapping, not to force all three now.

### Positions: confidence/age all-source unguarded illustration

Mean trait deltas and native OVR, club only. The guarded variant only removed one suspicious CB split, a negligible aggregate change.

| Position | SPD / ACC / AGI mean Δ | OVR mean Δ | OVR min–max |
|---|---|---:|---:|
| QB | +0.1/+0.8/+1.3 | +.15 | −1/+3 |
| HB | −0.9/−0.3/−1.9 | −.98 | −6/+1 |
| WR | −1.0/−0.1/−2.3 | −.73 | −4/+2 |
| TE | +1.1/+0.7/+0.6 | +.43 | −2/+3 |
| LT | −1.9/−3.2/−1.0 | −.48 | −2/0 |
| LG | −1.6/−3.3/−0.5 | −.82 | −3/0 |
| C | −1.8/−2.1/−0.9 | −.69 | −2/+1 |
| RG | −1.2/−2.6/−0.1 | −.65 | −2/0 |
| RT | −1.8/−2.8/−1.5 | −.48 | −2/0 |
| LE | +2.1/+0.2/+0.6 | +.95 | −5/+6 |
| RE | +2.3/−0.3/+0.3 | +.77 | −3/+4 |
| DT | −1.5/−1.8/−2.0 | −.89 | −4/+1 |
| LOLB | 0.0/−0.1/−1.0 | −.27 | −4/+2 |
| MLB | +0.6/+0.6/−0.1 | +.13 | −1/+1 |
| ROLB | +0.7/+0.2/−0.7 | +.06 | −5/+3 |
| CB | −0.5/−0.3/−1.8 | −.57 | −6/+2 |
| FS | −0.2/+0.1/−1.0 | −.16 | −2/+2 |
| SS | +0.1/+0.3/−1.2 | −.19 | −3/+2 |
| K | −0.4/0/−0.1 | 0 | 0 |
| P | −0.1/+0.1/+0.2 | 0 | 0 |

## Confidence model and practical next step

The confidence-only candidate is transparent, not an inferred current tracking curve: use Codex global chart, convert timed result, deduct zero through age25, 1 rating per elapsed year26–29, 1.5 from age30 (illustrative sensitivity only); blend with already-calibrated current game-feel trait. Direct base confidence .85, mixed .40 or disagreement .55, single COD drill .85 multiplier; evidence recency factor 1.0 through2 years, .80 3–5, .60 6–8, .45 farther. Missing stays existing. This is deliberately a shrinkage prior on observed historic performance, not imputing missing drill measurements and not a second in-franchise aging rule. No position-dependent anchor. Do not infer the current roster's game-feel ratings are an external dataset.

**SPD first** on verified direct 40 rows only, review age/recency assumptions with player tracking and played-game tests. A strong full global source physical mapping is possible in principle: fit monotone pooled modern source SPD/ACC/AGI to chart values independent of position, then test out-of-cohort. Heldout 2024–26 SPD 476 cases MAE1.29 vs current2.49, AGI200 MAE4.37 vs5.36; ACC24 identity holdout MAE1.01 vs5.71 but no older cohort independent test because official splits are concentrated in recent years. These errors measure agreement with the **provisional chart**, not real athletic ability. Use the proxy only as a research ranking/review aid or limited missing-data sensitivity; full substitution adds large OVR/position drift and cannot be justified from measured values alone.

After a user-approved pilot: test native 10/20/40yd and acceleration/turn drills at equal size, stamina, and separately varying SPD/ACC/AGI. Then verify same-audit quick-sim paired groups, opening roster vs native regenerated draft joint attribute distributions (SPAI31–33), maturation and preserved elite balance, roster retention/stats. Apply same global physical estimand for prospects; don't tune independently to hit OVR counts. Existing draft recipes and progression remain locked unless actual evidence identifies a necessary adjustment. Do not recalibrate unrelated skill ratings, salary, cap, or injury systems to compensate for this untested chart.

## Reproduction

`python -B Database/Research/Rosters/global_movement_screen.py` writes per-player and aggregate local research under `Build Output/Global Movement Screen`. Final `Global Movement Evidence.json` SHA-256 `8322387a32083028ee1cf2044ce85391f25fc293eef0bf24ce359c51863043c2` includes all exact source pins, charts, full player/position tails and changes, heldout diagnostics, suspect split, outcome examples. `Player Sensitivities.csv` is local source-based evidence, not distributable roster data. `verify_global_movement_native.py` runs the independently proven isolated native x86 fixture on actual opening and candidate records. It does not touch a game process or modify source assets.
