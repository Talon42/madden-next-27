# Opening Injury (PINJ) Calibration

This converter adjusts the opening roster's injury-susceptibility rating **only**. It does not change Stamina, Toughness, importance, injuries in progress, recovery duration, progression, game/UI rules, or ratings in existing saves. The 79.5 starter anchor is a provisional Madden calibration choice, not an NFL-derived rating or a demonstrated target for quick-sim availability. Retest in a matched franchise; do not calibrate against full-availability averages from different starter/IR definitions.

## Inputs and reproducibility

Run `python -B Rosters/injury_calibration.py` from the mod repo with the opening build available; the script reads native roster archives, but only writes the ignored `Rosters/Working Data/Durability/injury_rating_dry_run.csv` and `.json` (or supply `--out`). Inputs are the original Madden 27 `PLAY.csv`, the verified allocation crosswalk in [Calibration/Refined/players.csv](Calibration/Refined/players.csv), and [career-source identity](../../../Rosters/Career%20Stats%20Sources.md). The validator checks matched GSIS and original SourcePGID, both name components (allowing legacy truncation), the exact source prior and the native roster mirrors. The output contains exact Madden identity, old and proposed PINJ, source and centered prior, exposure, observed and weighted episode counts, expected weighted episodes, confidence/fallback, and source archive hashes. To reuse for a new opening roster, provide verified current GSIS identities by source player, not old assigned PGIDs. No GSIS link or no comparable history => centered source prior only.

Historical data are 2022–24 completed regular seasons, from [nflverse injury reports](https://nflreadr.nflverse.com/reference/load_injuries.html), [weekly rosters](https://nflreadr.nflverse.com/reference/load_rosters_weekly.html), [played schedules](https://nflreadr.nflverse.com/reference/load_schedules.html), and [PFR snaps](https://nflreadr.nflverse.com/reference/load_snap_counts.html); see [NFL Availability](Durability/NFL%20Availability.md) for publication URLs, cache setup and eligibility details. 2025 was not verified in the comparative injury-report release and is not guessed. The input hash receipt identifies the exact used datasets; source and sample definitions differ from clinical studies.

## Calculation

1. Canonicalize raw physical labels into 13 broad regions, remove duplicate practice/game listings and left/right wording, and use only the latest observed weekly report. Exclude nonphysical reasons (e.g. rest, illness, personal, coach), unsupported free text, and unsupported statuses; expand explicitly separable supported mixed labels. Broad regions trade missed distinction for reduced alias/same-injury duplication.
2. Follow one GSIS player with the same club in the same completed regular season. An exposure is an adjacent actual team-game transition with a previous-game positive PFR workload and observed eligible roster state in both weeks. Bye does not break a team-game sequence. Count newly appearing regions relative to the previous report; continuous same-region listings are not repeat events. A first observation, team change, missing adjacent game, or preceding no-snap game does not prove onset; listed regions at those transitions are tracked as censored listings, not new episodes. This misses some injury events around long absences and IR moves that never have a specific report. Do not infer injuries from zero snaps, add IR time separately, or add duration to susceptibility.
3. Rate baseline uses preceding game's workload buckets 1–15, 16–45 or 46+ total snaps, grouped by position family, year, and workload. Pool OL, DL, LB, DB, specialists, and RB/FB to stabilize the data. Each cell is shrunk with 250 league-equivalent transitions in the same year/workload bucket. Weight recent history (2022=.65, 2023=.80, 2024=1.0); compare weighted reported region onsets with expected at each player's observed exposure. Limited exposure naturally shrinks the adjustment; the label “established proxy” means 24+ observed transitions across at least 2 years, not statistical certainty.
4. Within each family, center the original Madden 27 PINJ against the mean of that family's actual-club native depth-zero starters, shrunk by 16 league-equivalent starters to avoid small-sample position drift. Preserve 90% of original point differences around that baseline. Apply `clip(-3 × log2((observed + 2) / (expected + 2)), -4, 4)` with an exact zero correction for no exposure. The pseudo-count is conservative regularization; the result is a bounded ordinal modifier, not an absolute personal medical prediction. One intercept shift anchors natural-position club starters to mean 79.5 before rounding and clamping to 0–99. It does not map clinical events to injuries per Madden snap.

An onset is a **new report of a body region**, not a medically verified injury. Minor practice reports, split descriptions, team differences in reporting, recurrent trauma, and workload affect counts. The baseline uses previous-game workload as a coarse proxy for exposure, not hours/practice load. The underlying prior may already contain older injury history; limit the incremental effect rather than treating both signals as independent. The hard cap concerns only adjustment from the centered prior. Validating an absolute Madden anchor and workload deployment still requires a matched sim.

## Opening dry run

Native 643-starter set exactly matched the prior conversion cohort. All 2,381 priors independently matched original Madden 27 values. Across 69,994 comparable regular-season transitions, the source yielded 6,730 detected region onsets (2022: 2,144; 2023: 2,265; 2024: 2,321). These are source diagnostics, not player injuries or prevention targets. Across the full opening roster, 1,133 players have the established proxy, 541 have limited history, and 707 are prior-only.

| Cohort | N | Mean before → after | SD before → after | After range |
|---|---:|---:|---:|---:|
| Full opening roster | 2,381 | 88.149 → 78.577 | 3.563 → 3.673 | 63–91 |
| Natural-position first depth, active clubs | 643 | 89.137 → 79.507 | 3.509 → 3.725 | 63–90 |

| Cohort | <60 | 60–69 | 70–79 | 80–89 | 90+ |
|---|---:|---:|---:|---:|---:|
| Full roster, before | 0 | 0 | 44 | 1,465 | 872 |
| Full roster, after | 0 | 32 | 1,372 | 974 | 3 |
| Starters, before | 0 | 0 | 5 | 330 | 308 |
| Starters, after | 0 | 5 | 311 | 325 | 2 |

| Position | N | Full roster before → after |
|---|---:|---:|
| QB | 108 | 88.01 → 78.26 |
| HB | 159 | 88.09 → 78.87 |
| FB | 19 | 87.16 → 78.37 |
| WR | 283 | 87.51 → 78.12 |
| TE | 156 | 88.12 → 78.59 |
| LT | 90 | 88.91 → 78.86 |
| LG | 79 | 87.82 → 78.23 |
| C | 83 | 88.77 → 78.99 |
| RG | 83 | 89.08 → 79.22 |
| RT | 76 | 88.63 → 78.34 |
| LE | 114 | 87.76 → 77.87 |
| RE | 103 | 88.60 → 78.51 |
| DT | 243 | 88.47 → 78.49 |
| LOLB | 79 | 88.00 → 79.05 |
| MLB | 91 | 88.36 → 79.30 |
| ROLB | 83 | 87.65 → 78.87 |
| CB | 243 | 87.73 → 78.00 |
| FS | 100 | 88.92 → 79.33 |
| SS | 95 | 88.60 → 78.90 |
| K | 52 | 86.87 → 78.42 |
| P | 42 | 88.71 → 80.43 |

| Illustration | Comparable transitions | Reported-region onsets | Modern prior → centered prior → proposed |
|---|---:|---:|---|
| Denzel Ward, above matched report baseline | 42 | 16 | 88 → 78 → 74 |
| T.J. Edwards, below matched report baseline | 48 | 0 | 90 → 81 → 85 |
| Diego Pavia, no verified NFL identity/history | 0 | 0 observed | 95 → 84 → 84 |

Verified multi-label aggregation, exclusion of a nonphysical label, consecutive body-region suppression, gaps/left-censored weeks not counted as new cases, exact zero no-history correction, monotonic signs and four-point evidence cap, distribution and native starter ID equality. For the next paired sim, use the same roster/depth/controls, compare injury/onset proxy and games missed separately, record starting health and matched denominator, and leave recovery severity, STA and TGH fixed.
