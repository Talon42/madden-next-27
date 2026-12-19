# NFL injury and recovery reference benchmarks

2026-12-19. For later durability calibration, not a change to ratings, injury logic or settings. See [native mechanics](README.md) and the [2022–24 availability panel](NFL%20Availability.md).

## Medical-record incidence anchors

Mack et al., [2015–2018 NFL lower-extremity injury study](https://doi.org/10.1177/0363546520922547), Tables 3–4. The league's medical records were linked to actual game participation. The per-play figures combine preseason, regular season and postseason; the player-season fractions also include practice injuries and are based on players appearing or being injured within each position cohort. They are **not** the proportion of opening Week 1 starters who miss a regular-season game.

| NFL position pool | Madden positions | Game time-loss lower-body injuries per 10,000 player-plays (95% CI) | Players with any time-loss lower-body injury over full football year (%) |
|---|---|---:|---:|
| QB | QB | 4.5 (3.6–5.6) | 18.2 |
| RB | HB, FB | 16.0 (14.6–17.6) | 49.4 |
| WR | WR | 12.1 (11.2–13.1) | 49.7 |
| TE | TE | 10.3 (9.2–11.5) | 44.9 |
| OL | LT, LG, C, RG, RT | 7.8 (7.2–8.3) | 40.9 |
| DL | LE, RE, DT | 9.4 (8.7–10.1) | 43.8 |
| LB | LOLB, MLB, ROLB | 9.9 (9.2–10.7) | 48.8 |
| DB | CB, FS, SS | 9.6 (9.0–10.2) | 53.7 |
| K/P | K, P | 8.2 (6.3–10.5) | 16.2 |

Do not interpret these pooled rates as justification for equal individual attributes within a group, or as all-body injury rates. FB is not separately resolved. Specialists have limited exposures and pooled estimates. The regular-season league rate for this same injury subset was 9.4 per 10,000 player-plays; preseason 11.5 and playoffs 7.4. These periods differ in workload and roster composition.

The NFL's [2025 season health and safety review](https://amp.nfl.com/playerhealthandsafety/health-and-wellness/injury-data/2025-season-key-takeaways) reports stable recent overall injury frequency and missed-game burden, with reduced ACL and lower-extremity strain incidence. Use the older medical-record position ratios as context, **not** an unconditional 2026 absolute injury target.

## Recovery and severity are separate from incidence

Mack et al., Table 2, separately estimated days until full football participation from 2015–2017 injuries, with follow-up through 2018. Examples of the wide recovery-time difference between diagnoses:

| Diagnosis | Median days | Middle 50% (days) |
|---|---:|---:|
| Lateral ankle sprain | 5 | 1–13 |
| Hamstring strain | 11 | 4–21 |
| High ankle sprain | 21 | 10–41 |
| Achilles rupture | 244 | 230–288 |
| Isolated ACL tear | 290 | 245–343 |

These are calendar-time, not games missed; they include offseason recovery. [Venishetty et al. 2024, Table 3](https://doi.org/10.1177/23259671241265378) tracked 718 reported lower-extremity events in 2021–2022 regular/postseason games. Their combined surface groups had 198 events missing no subsequent game, 179 missing 1–2, 160 missing 3–6, and 180 missing >6 (one event is not accounted for by duration bins). Among 717 classified events those shares are 27.6%, 25.0%, 22.3%, 25.1%. The public game-summary sample excludes preseason, practice and non-lower-extremity events and likely has ascertainment bias; use as a broad shape check only.

A [2024 regular-season public-data study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13372203/) reported 1,149 injured players missing at least one game and 5,811 weeks missed. These are descriptive aggregate cross-checks rather than a precise rate: the study uses public injury data, does not establish a player-at-risk denominator, and weeks missed is not necessarily identical to games missed. Its published per-team averages do not reconcile exactly with division of the headline totals by 32, so avoid treating them as exact calibration targets.

## When the deferred test resumes

Measure separately: (1) new injuries per unit of exposure and share of players with any new injury, (2) game absences per eligible roster player-game and by position/role, (3) duration distribution conditional on actual injury type and severity, (4) in-game short-injury return and fatigue. Do not use injuries still active at the final save as a count of all injuries that occurred. Count games where actually unavailable with injury, not any zero-stat appearance, and exclude byes, releases and non-injury absences. Keep injuries existing at opening separate.

First compare current ratings versus a position-calibrated **INJ-only** arm with STA/TGH unchanged, and count native event attempts if possible. Only consider changes to STA after separately checking endurance/recovery; it has a one-quarter share of the 3:1 initial INJ/STA resistance weighting in quick sim, with additional played-game effects. TGH should be assessed on short-term return and functional performance while injured, not assigned from all-cause missed games or used to fix long-term severity. Match injury settings, facilities, roster, schedules, depth, gameplay/sim engine version, and seeds where controllable. Use repeated seasons for noise and compare pooled rates with uncertainty; no player-specific durability remapping follows from this evidence alone.

Current direct modern STA/INJ/TGH remain frozen. Do not carry old stock rating levels into draft/progression merely to reproduce injury counts; when tests resume, calibrate the game outcomes first.
