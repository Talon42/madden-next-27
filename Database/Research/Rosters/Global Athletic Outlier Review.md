# Global athletic review: 90% estimate coverage and 5-point outliers

**Decision: candidate for focused offline/native test, not automatic deployment.** Fit the same global physical scale to all players, retain current Madden27 as a useful secondary prior, and only propose a change when the **final integer estimate differs by at least 5**, direct reliable drill and source estimate agree in direction, and no strong dispute is present. Use the fresh-calibrated `direct_strict_only_5` bank as first candidate. Source-only, mixed timing, and strongly conflicting cases remain individually reviewable. This fulfills 90% estimate coverage without falsely claiming 90% independent measurements. No gameplay, DB, saves, installer, progression, draft, or salary changes are made. All original audit targets unchanged.

## Coverage and independent information

All 2,381 modern opening identities have complete current raw Madden27 SPD/ACC/AGI (7,143 cells), and a global estimate can be made for **100%**. Using a source-rating band of ±5 and at least 8 strict measured training records, inside the observed support range, all-age mapping supports 7,046/7,143 =98.64% cells and 2,288/2,381 =96.1% players on all three. Fresh-cohort fit alone supports all3 for2,263/2,381 =95.04%; combined source coverage2,288/2,381 =96.1%. This is model-support coverage, not measured or proven accuracy.

| Evidence level | All 7,143 trait cells | Club 5,280 trait cells |
|---|---:|---:|
| Strict direct timed chart | 2,271 (31.8%) | 1,773 (33.6%) |
| Mixed combine/pro-day only (suspect split held) | 1,492 (20.9%) | 1,132 (21.4%) |
| No timely direct/mixed result; source estimate only | 3,380 (47.3%) | 2,375 (45.0%) |

Individual strict direct coverage is SPD1,329/2,381, ACC160/2,381, AGI782/2,381. Only51 players have all three; club subset42. Original Madden05 stock curves support the scale, with 1,728 original club players and historically paired sprint anchors. They are not contemporary observations of these athletes. **The modern source and the current roster are not independent**: current converter was derived from that same Madden27 source. The global stock quantile corroborator is also a transformation of the same modern source, not another independent player observation. It is a consistency check, not proof of ability. Historical measured drills are external evidence but could also inform the Madden27 ratings. Do not claim these correlated signals are multiple independent observations.

## Model and controls

1. Match source identities and the existing, verified external combine/drill archive with exact unique names/entry year, body measurements, and timing quality. Exclude direct source contradictions and the untenable Darien Porter mixed split. The base chart/age sensitivity are documented in [Global Athletic Rating Screen](Global%20Athletic%20Rating%20Screen.md).
2. Map sprint, split, shuttle/cone to global proposed chart; age-adjust **only the historical timed result**. This is a provisional illustrative decline curve, not actual longitudinal NFL tracking. Current Madden27 is already current-age and is **not** aged again. Fit its global monotone translation to the chart using fresh entrants (≤2 elapsed years): 476 direct SPD, 160 ACC, 200 AGI. For these training identities use out-of-fold predictions; older source athletes use that fresh-cohort fit. If their source value lies outside locally supported fresh range, use larger all-age fit only as an estimate with explicit support.
3. Compare original stock-global tied-midrank distribution curve as a broad consistency diagnostic. Source-only estimate combines 80% translated current Madden27 with 20% stock-global estimate; never treat them as independent. For a timed row, combine historical age-adjusted chart and current source prior with the previous reliability/recency weights (strict direct quality .85, single COD .85 multiplier, age-of-evidence factors 1/.8/.6/.45). Mixed direct signals are separately marked. No position-specific rating bounds or OVR-target normalization.
4. For first candidate, require strict direct chart and locally supported Madden27 prior point in the same direction, both differ by at least 3 from current rating, proposed rounded integer differs by **≥5**, and direct vs prior discrepancy ≤10. Apply the final proposed value only then. All other values remain exactly unchanged. This is conservative evidence agreement, not a guarantee of accuracy. The 3-point corroboration check and 5-point final threshold are distinct. A raw measurement discrepancy of 8 that shrinks to a proposed 4 causes **no change**. A proposed 5 that rests on contradictory evidence also causes **no change**. Source-only and mixed remain review flags. This does not cap OVR or modify football skills to hide changes.

## Holdouts: agreement with proposed chart, not current athletic truth

Fresh calibration compared against 2026 rookies, completely holding them out from 2024–25 source fit:

| Trait | Train / heldout | Current source global mapping MAE | Existing rating MAE | Stock-global MAE |
|---|---:|---:|---:|---:|
| SPD | 318 / 158 | **1.06** | 2.74 | 4.80 |
| ACC | 2 / 158 | unavailable | unavailable | unavailable |
| AGI | 144 / 56 | **4.56** | 6.29 | 5.37 |

Fresh identity OOF MAE SPD .998 vs current2.508; ACC1.792 vs5.587 (158/160 strict ACC results are 2026, hence no independent prior-year test); AGI4.463 vs5.374. Older source fit errors against aged drill targets are SPD4.756 (+4.15 bias) and AGI5.357 (+2.67 bias). That may indicate age-model uncertainty, not proof of slow veterans. An all-age fit would bias new cohort predictions downward; older-to-fresh temporal SPD source MAE3.97 vs current2.51. Prefer fresh training, not blanket age decline baked into current source.

When predicting a **source-only outlier** on held-out measured rows with no direct result allowed in the estimate, confirmation that the actual chart discrepancy has same direction and reaches threshold is weak: all-age ≥5 SPD144/348=41%, AGI152/259=59%, ACC77/83=93%; ≥7 SPD24/101=24%, AGI71/128=55%, ACC50/53=94%. Fresh OOF ≥5 SPD14/24, AGI23/45, ACC77/83; ≥7 SPD9/10 (too few), AGI7/19, ACC50/53. These are **chart** disagreement tests, not validation against actual current tracking. The ACC source prior is promising for recent entrants but unverified over older cohorts and derived from the same source family. Therefore source-only holds are appropriate even where estimated coverage is high. The original thresholds alone do not distinguish signal from calibration bias.

## Exact native OVR outcomes

1,696 non-specialist club players. Original stored 100/28/5 QB5 at90+/95+/99; unchanged-traits native100/32/4 QB5. Fluctuations below measure native candidate minus native baseline, not cached OVR refresh. The original native formula is computed from **active PORC**, cross-checked with exact pinned bridge, and verified against native `70A750` decoded x86 for 40,477/40,477 actual player/variant cases. Threshold arithmetic also verified; no integer change <5/7.

| Scenario | Natural club players edited | Trait fields | Pure OVR mean/MAE | Δ range; ≥5 | Native90+/95+/99, QB90+ |
|---|---:|---:|---:|---:|---|
| **Fresh strict direct only, 5** | **344** | **376** | −.027/.351 | −4/+5; 3 | **102/34/5,5** |
| Fresh strict direct only, 7 | 232 | 244 | −.036/.267 | −4/+5;2 | 102/33/5,5 |
| Fresh measured incl mixed, 5 | 580 | 660 | −.264/.601 | −4/+7;4 | 100/33/5,5 |
| Fresh measured incl mixed, 7 | 441 | 468 | −.256/.492 | −4/+6;3 | 101/32/5,5 |
| Fresh all corroborated including source-only, 5 | 1,005 | 1,246 | −.638/1.053 | −4/+7;5 | 98/33/6,7 |
| Fresh all corroborated including source-only, 7 | 747 | 802 | −.525/.798 | −4/+6;3 | 99/31/5,7 |
| Fresh selective recent ACC source5 sensitivity | 725 | 812 | −.374/.718 | −4/+7;4 | 100/33/5,5 |
| All-age strict+mixed consensus,5 | 606 | 797 | −.456/.686 | −6/+6;17 | 97/32/4,5 |
| All-age strict+mixed+source consensus,5 | 1,036 | 1,557 | −.968/1.245 | −6/+6;27 | 93/32/4,7 |
| All-age unguarded outliers,5 | 1,369 | 2,183 | −1.419/1.800 | −8/+7;77 | 84/30/3,7 |

Recommended 5: stored-anchored counterfactual 101/31/6 QB5, native 102/34/5 QB5 within RAT-02–05. Of all 2,381 players 466 edited, **510 trait fields** (SPD175 ACC78 AGI257; direct evidence only). Club natural fields121/67/188. No actual trait delta below5; no OVR change≥10. Native FA mean66.726 vs baseline66.670, 80+10 vs8, zero85+; specialists K no edits and P two SPD edits (zero native OVR change). K/P may be left out of the initial gameplay pilot absent useful relevance. The 7 threshold has fewer player-level changes but does not make any data source more independent.

### Recommended 5: position-level means (all club roles)

| Position | Players changing | SPD / ACC / AGI mean Δ | Native OVR mean Δ | Native Δ range |
|---|---:|---|---:|---|
| QB | 24 | +1.15/+0.08/+1.63 | +.36 | 0/+3 |
| HB | 20 | 0/−.33/−.99 | −.36 | −4/0 |
| WR | 47 | 0/−.28/−1.84 | −.48 | −4/0 |
| TE | 37 | +1.89/−.01/+.48 | +.56 | 0/+3 |
| LT | 7 | −.09/−.94/0 | −.10 | −1/0 |
| LG | 10 | −.13/−1.79/0 | −.33 | −3/0 |
| C | 11 | −.58/−.54/−.42 | −.24 | −2/0 |
| RG | 9 | −.09/−1.14/−.09 | −.20 | −2/0 |
| RT | 9 | 0/−1.26/−.26 | −.15 | −1/0 |
| LE | 32 | +2.80/+.10/+.41 | +1.11 | 0/+5 |
| RE | 31 | +2.81/0/+.46 | +1.05 | 0/+4 |
| DT | 33 | 0/−.51/−1.04 | −.22 | −3/0 |
| LOLB | 7 | +.11/0/−.61 | −.09 | −2/+3 |
| MLB | 7 | +.57/0/0 | +.03 | 0/+1 |
| ROLB | 4 | +.23/0/−.09 | +.08 | −1/+2 |
| CB | 33 | 0/−.12/−1.50 | −.27 | −3/0 |
| FS | 12 | 0/−.08/−.93 | −.14 | −2/0 |
| SS | 11 | 0/+.06/−.95 | −.15 | −2/0 |
| K | 0 | 0/0/0 | 0 | 0 |
| P | 2 | +.31/0/0 | 0 | 0 |

DE and TE are systematically faster under the global chart, which can shift sack and receiving opportunities even when league OVR counts pass. Conversely WR/CB AGI falls. These are genuine guardrail hypotheses, not demonstrated gameplay outcomes. Preserve same-SIM comparator and independently verify SIM-03,04,05,06 and PLY-01–05. Do not change simulated-stat calibrations or football skills automatically.

## Concrete examples and holds

| Player | Current SPD/ACC/AGI | Final 5 candidate | Native OVR | Rationale |
|---|---|---|---|---|
| Dallas Turner | 82/84/73 | **89/92/73** | 88→93 | 4.46 and verified1.54 split; robust disagreement with earlier DE conversion. |
| Micah Parsons | 81/90/84 | **90/90/84** |99→99| 4.39 verified, no artificial DE speed floor/ceiling. |
| Armand Membou | 63/73/63 | **63/63/63** |86→85| 1.74 verified, age22; burst evidence agrees with current source conversion. |
| Travon Walker | 76/82/72 | 86/82/78 |84→89| sprint/agility evidence, max +5 OVR. |
| Chop Robinson | 78/82/70 | 88/82/78 |81→86| sprint and COD evidence, max +5. |
| Patrick Mahomes |72/72/72|72/72/80|94→95| direct COD suggests AGI difference; proposed SPD75 and ACC76 below5, unchanged. |
| Derrick Henry |92/85/83| **unchanged; review SPD87** |91→91| 2016 timed aged estimate78, current translated M27 ~93: strong contradiction; proposed blend87 is exactly five but not sufficiently corroborated. Prior strict SPD-only game-feel sensitivity87 remains useful to discuss with Jacob; recent tracking needed. |
| Xavier Worthy |99/99/89|99/99/89|82→82| 4.21, speed99; proposed AGI85 missing direct and <5. |
| Lamar Jackson |90/86/87|90/86/87|93→93| estimated95/94/90 from source; no validated direct timed results. Review, not automatic. |
| Darien Porter |96/93/93|96/93/93|76→76| mixed 1.90 split rejected; 4.30/verified COD show no >5 confirmed correction. |
| Von Miller |70/70/71|70/70/71|81→81| age37, old drills high, elapsed age uncertain; no return to old raw +13 OVR. |

## Reproduction and pins

Run `python -B Database/Research/Rosters/global_movement_outlier_screen.py`, then `global_movement_outlier_fresh_screen.py`, `verify_global_movement_fresh_temporal.py` and `verify_global_movement_outliers_native.py` in that directory. Prior source/evidence is pinned internally and read-only. Outputs under `Database/Research/Rosters/Build Output/Global Movement Outlier Screen`:

- `Outlier Evidence.json` `96a04e8cd1b7deeae3c78d7da54981a567fb7035e9e584468d05f82e04c7a803`: all-age source fit, support/threshold validation, complete scenarios/position and examples.
- `Fresh Calibration Evidence.json` `02087e65ae767fa62150b3d3d30937cefeae16f5ff5040a1cfd61649609a2aaf`: fresh fit/OOF tests and full candidate variants.
- `Fresh Temporal Holdout.json` `cce2e76145ec6b57518fca48885bc81f8ee07c33bc210638da3b61065a7fceb3`: 2024–25/2026 independent cohort test.
- `Native x86 Outlier Parity.json` `79284337f1e29bd99063358c2a155f18923fbe391564c85a25b9763fdfc8b866`: zero mismatches across40,477 native x86 OVR and change-threshold checks.
- `Player Outlier Sensitivities.csv`, `Fresh Player Sensitivities.csv`: per-player candidate values; local roster-derived artifacts, not exported or installed.

Next action, if approved: review strict direct-only outliers and conflicting source-only suspects, then prepare a separately pinned test roster only. Do not change relative position distributions or force elite totals. If the observed play/sim or long-run rookie-supply balance breaks, diagnose it before any progression or skill calibration. Current data proves the candidate's arithmetic, not its on-field accuracy.
