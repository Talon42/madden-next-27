# Overall rating (POVR): position formulas

December 19, 2026. This reference describes the **project's offline Overall estimator**, not a verified decompilation of Madden 05's native calculation. Retain the native game formula, rate underlying traits on credible evidence, and initialize stored Overall consistently when importing edited ratings.

**Native calculation research update:** [Progression native analysis](../../../Franchise/Player%20Progression/Native%20Research/Native.md#ovr-editor-and-draft-entry) separately reconstructs the stock `70A750` formula, normalization, x87 truncation and actual PORC weight fetch. The following estimator documentation remains the reference for the existing converter. [Importance and durability](Durability/README.md) recovers the independent native `70AE00` PIMP calculator, using final stored POVR, position-group and club means, with no depth rank input. PSTA, PINJ and PTGH have gameplay mechanics beyond the base Overall calculation. The new conversion proposal is unimplemented pending review.

## Calculation used by our roster tools

The calculation is implemented in `Rosters/derived.py` (`overall(position, ratings)`), based on the [MaddenAmp positional calculation](https://github.com/keylimesoda/MaddenAmp/blob/f10982720d17b934ec8cd7d3a4dee5e01f6f1acb/MaddenEditor/Core/Record/PlayerRecord.cs#L2650) without height or weight adjustment.

For QB through SS, let r be each actual attribute value (0–99) and w its position-specific coefficient:

`POVR = clamp_0_99(base + round(sum(w * (r - 50) / 10)))`

Sum terms in the listed order, round the sum once using Python's nearest-integer rounding (ties to even, subject to floating-point representation), then add the integer base and bound to 0–99. A weight of 4 means a ten-point trait increase contributes four unrounded points of Overall; a one-point increase contributes 0.4. The weights are not percentages. Fields not listed have zero direct influence in this estimator, not necessarily in the game.

| PPOS / position | Base | Weights per 10 rating points above 50 |
| --- | ---: | --- |
| 0 QB | 28 | PTHP 4.9, PTHA 5.8, PBTK 0.8, PAGI 0.8, PAWR 4, PSPD 2 |
| 1 HB | 27 | PPBK 0.33, PBTK 3.3, PCAR 2, PACC 1.8, PAGI 2.8, PAWR 2, PSTR 0.6, PSPD 3.3, PCTH 1.4 |
| 2 FB | 39 | PPBK 1, PRBK 7.2, PBTK 1.8, PCAR 1.8, PACC 1.8, PAGI 1, PAWR 2.8, PSTR 1.8, PSPD 1.8, PCTH 5.2 |
| 3 WR | 26 | PBTK 0.8, PACC 2.3, PAGI 2.3, PAWR 2.3, PSTR 0.8, PSPD 2.3, PCTH 4.75, PJMP 1.4 |
| 4 TE | 35 | PSPD 2.65, PSTR 2.65, PAWR 2.65, PAGI 1.25, PACC 1.25, PCTH 5.4, PBTK 1.2, PPBK 1.2, PRBK 5.4 |
| 5 LT | 26 | PSPD 0.8, PSTR 3.3, PAWR 3.3, PAGI 0.8, PACC 0.8, PPBK 4.75, PRBK 3.75 |
| 6 LG | 28 | PSPD 1.7, PSTR 3.25, PAWR 3.25, PAGI 0.8, PACC 1.7, PPBK 3.25, PRBK 4.8 |
| 7 C | 28 | PSPD 1.7, PSTR 3.25, PAWR 3.25, PAGI 0.8, PACC 1.7, PPBK 3.25, PRBK 4.8 |
| 8 RG | 28 | PSPD 1.7, PSTR 3.25, PAWR 3.25, PAGI 0.8, PACC 1.7, PPBK 3.25, PRBK 4.8 |
| 9 RT | 26 | PSPD 0.8, PSTR 3.3, PAWR 3.3, PAGI 0.8, PACC 0.8, PPBK 4.75, PRBK 3.75 |
| 10 LE | 30 | PSPD 3.75, PSTR 3.75, PAWR 1.75, PAGI 1.75, PACC 3.8, PTAK 5.5 |
| 11 RE | 30 | PSPD 3.75, PSTR 3.75, PAWR 1.75, PAGI 1.75, PACC 3.8, PTAK 5.5 |
| 12 DT | 29 | PSPD 1.8, PSTR 5.5, PAWR 3.8, PAGI 1, PACC 2.8, PTAK 4.55 |
| 13 LOLB | 29 | PSPD 3.75, PSTR 2.4, PAWR 3.6, PAGI 2.4, PACC 1.3, PCTH 1.3, PTAK 4.8 |
| 14 MLB | 27 | PSPD 0.75, PSTR 3.4, PAWR 5.2, PAGI 1.65, PACC 1.75, PTAK 5.2 |
| 15 ROLB | 29 | PSPD 3.75, PSTR 2.4, PAWR 3.6, PAGI 2.4, PACC 1.3, PCTH 1.3, PTAK 4.8 |
| 16 CB | 28 | PSPD 3.85, PSTR 0.9, PAWR 3.85, PAGI 1.55, PACC 2.35, PCTH 3, PJMP 1.55, PTAK 1.55 |
| 17 FS | 30 | PSPD 3, PSTR 0.9, PAWR 4.85, PAGI 1.5, PACC 2.5, PCTH 3, PJMP 1.5, PTAK 2.5 |
| 18 SS | 30 | PSPD 3.2, PSTR 1.7, PAWR 4.75, PAGI 1.7, PACC 1.7, PCTH 3.2, PJMP 0.9, PTAK 3.2 |
| 19 K | Special | See kicking formula below |
| 20 P | Special | See punting formula below |

Kicker (19): `POVR = clamp_0_99(round(-177 + 0.218*PAWR + 1.28*PKPR + 1.47*PKAC))`.

Punter (20): `POVR = clamp_0_99(round(-183 + 0.218*PAWR + 1.50*PKPR + 1.33*PKAC))`.

K/P use raw trait ratings without subtracting 50 or dividing by ten; round after summing the full expression. With 80 awareness, 90 kick power and 90 kick accuracy, K=88 and P=89. A QB with all six weighted attributes at 80 projects to 83; raising awareness from 80 to 90 takes projected OVR to 87.

## Attribute key (PLAY fields)

PSPD speed; PACC acceleration; PAGI agility; PSTR strength; PAWR awareness; PTHP throw power; PTHA throw accuracy; PCTH catching; PCAR carrying; PBTK break tackle; PTAK tackle; PPBK pass blocking; PRBK run blocking; PJMP jumping; PKPR kick power; PKAC kick accuracy. PPOS selects position and POVR stores Overall. The offline formula does not directly use age, experience, height, weight, injury, toughness, stamina, kick return, tendency, or importance. It is not a formula for quick-sim outcomes or played-game abilities.

## Verification against stored ratings

December 19 read-only check: the original Patch 6 NFL/FA export (`Rosters/Working Data/Stock/NFL.csv`) contains 2,009 players. The estimator agrees exactly with 1,643 (81.8%); every remaining record is within one point. This demonstrates close stock calibration, not exact native equivalence.

Current readback: Installed member 5 contains 1,760 club players and 621 free agents; all 2,381 cached POVRs match the estimator exactly. That proves initialization consistency, not the native formula. Historically, the earlier Phase 5 trial had 322 matches and a maximum difference of 12 because most non-QB cached OVRs were not refreshed. The table below records that earlier trial.

| Position | Stock exact / rows | Stock max error | Earlier trial exact / rows | Earlier trial max difference |
| --- | ---: | ---: | ---: | ---: |
| QB | 80 / 111 | 1 | 108 / 108 | 0 |
| HB | 91 / 131 | 1 | 15 / 159 | 6 |
| FB | 44 / 53 | 1 | 1 / 19 | 10 |
| WR | 182 / 227 | 1 | 15 / 283 | 7 |
| TE | 99 / 117 | 1 | 9 / 156 | 12 |
| LT | 59 / 71 | 1 | 9 / 90 | 12 |
| LG | 61 / 72 | 1 | 24 / 79 | 9 |
| C | 69 / 76 | 1 | 9 / 83 | 11 |
| RG | 65 / 80 | 1 | 25 / 83 | 11 |
| RT | 65 / 78 | 1 | 7 / 76 | 12 |
| LE | 68 / 78 | 1 | 6 / 114 | 8 |
| RE | 82 / 86 | 1 | 14 / 103 | 9 |
| DT | 116 / 142 | 1 | 9 / 243 | 8 |
| LOLB | 61 / 79 | 1 | 10 / 79 | 9 |
| MLB | 89 / 97 | 1 | 15 / 91 | 8 |
| ROLB | 74 / 82 | 1 | 2 / 83 | 11 |
| CB | 129 / 177 | 1 | 21 / 243 | 9 |
| FS | 67 / 85 | 1 | 8 / 100 | 6 |
| SS | 66 / 85 | 1 | 6 / 95 | 8 |
| K | 38 / 40 | 1 | 3 / 52 | 9 |
| P | 38 / 42 | 1 | 6 / 42 | 5 |

When editing, calculate estimates before import, preserve unrelated fields, and independently check game-displayed results and roster/depth-chart synchronization. A fresh franchise and later native recalculation can produce differences. PTEN (tendency) and PIMP (importance) are separate from Overall.

## Native PORC position weights (stock PC database)

The decoded original game's `PORC_readable.csv` stores these floating-point values for all 21 positions (zero-valued coefficients omitted). PRDL and PRDH are recorded literally; their exact role in native normalization and rounding is unproven. These weights are not interchangeable with the MaddenAmp-derived estimator. The full native formula, including processing order, rounding, clipping, and any additional adjustments, remains unverified. For example, native QB PAWW=3, PTAW=4, PTPW=3.5, whereas the offline model has weights 4, 5.8 and 4.9 respectively. Do not substitute native values into the offline calculation.

| Position | PRDL | PRDH | Nonzero raw PORC coefficients |
| --- | ---: | ---: | --- |
| QB | 35 | 89 | PTAW 4, PSEW 1.5, PAGW 0.5, PINW 0.5, PTPW 3.5, PBTW 0.5, PAWW 3 |
| HB | 35 | 90 | PCAW 1, PPBW 0.5, PACW 1, PSEW 2.5, PAGW 2.5, PINW 0.5, PCRW 1.5, PBTW 2.5, PSTW 0.5, PAWW 1.5 |
| FB | 35 | 73 | PCAW 3, PPBW 0.5, PRBW 4, PACW 1, PSEW 1, PAGW 0.5, PINW 0.5, PCRW 1, PBTW 1, PSTW 1, PAWW 1.5 |
| WR | 35 | 93 | PCAW 3, PACW 1.5, PSEW 1.5, PAGW 1.5, PINW 0.5, PBTW 0.5, PSTW 0.5, PJUW 1, PAWW 1.5 |
| TE | 35 | 77 | PCAW 2, PPBW 0.5, PRBW 2, PACW 0.5, PSEW 1, PAGW 0.5, PINW 0.5, PBTW 0.5, PSTW 1, PAWW 1 |
| LT | 35 | 92 | PPBW 3, PRBW 2.5, PACW 0.5, PSEW 0.5, PAGW 0.5, PINW 0.5, PSTW 2, PAWW 2 |
| LG | 35 | 88 | PPBW 2, PRBW 3, PACW 1, PSEW 1, PAGW 0.5, PINW 0.5, PSTW 2, PAWW 2 |
| C | 35 | 88 | PPBW 2, PRBW 3, PACW 1, PSEW 1, PAGW 0.5, PINW 0.5, PSTW 2, PAWW 2 |
| RG | 35 | 88 | PPBW 2, PRBW 3, PACW 1, PSEW 1, PAGW 0.5, PINW 0.5, PSTW 2, PAWW 2 |
| RT | 35 | 92 | PPBW 3, PRBW 2.5, PACW 0.5, PSEW 0.5, PAGW 0.5, PINW 0.5, PSTW 2, PAWW 2 |
| LE | 35 | 84 | PACW 1, PTCW 1.5, PSEW 1, PAGW 0.5, PINW 0.5, PSTW 1, PAWW 0.5 |
| RE | 35 | 84 | PACW 1, PTCW 1.5, PSEW 1, PAGW 0.5, PINW 0.5, PSTW 1, PAWW 0.5 |
| DT | 35 | 86 | PACW 1.5, PTCW 2.5, PSEW 1, PAGW 0.5, PINW 0.5, PSTW 3, PAWW 2 |
| LOLB | 35 | 86 | PCAW 0.5, PACW 0.5, PTCW 2, PSEW 1.5, PAGW 1, PINW 0.5, PSTW 1, PAWW 1.5 |
| MLB | 35 | 90 | PACW 1, PTCW 3, PSEW 0.5, PAGW 1, PINW 0.5, PSTW 2, PAWW 3 |
| ROLB | 35 | 86 | PCAW 0.5, PACW 0.5, PTCW 2, PSEW 1.5, PAGW 1, PINW 0.5, PSTW 1, PAWW 1.5 |
| CB | 35 | 88.5 | PCAW 2, PACW 1.5, PTCW 1, PSEW 2.5, PAGW 1, PINW 0.5, PSTW 0.5, PJUW 1, PAWW 2.5 |
| FS | 35 | 85 | PCAW 2, PACW 1.5, PTCW 1.5, PSEW 2, PAGW 1, PINW 0.5, PSTW 0.5, PJUW 1, PAWW 3 |
| SS | 35 | 84 | PCAW 2, PACW 1, PTCW 2, PSEW 2, PAGW 1, PSTW 1, PJUW 0.5, PAWW 3 |
| K | 60 | 93 | PKAW 3.5, PKPW 3, PAWW 0.5 |
| P | 60 | 92.5 | PKAW 3, PKPW 3.5, PAWW 0.5 |

Source: [Roster field audit](Audit.md), local stock export `Rosters/Working Data/Stock/PORC_readable.csv`, and [Roster Research Notes](Research%20Notes.md). Documentation only; no ratings, formula code, saves or installer assets modified.


## Team overall (Patch 6, 19 December 2026)

The native team calculator at RVA 0x308C00 reads the active PLAY and DCHT tables, evaluates position-specific player ratings (0x2ECF40), and multiplies up to 29 depth slots by a signed-int16 29 x 11 weight matrix at RVA 0x4D6628. The position map is at RVA 0x4D4FB8. All 11 columns sum to 100. Native output is integer (weighted sum + 50) / 100, clipped to 0-99. The 0x308E90 wrapper commits TRQB, TRRB, TWRR, TROL, TRDL, TRLB, TRDB, TROF, TRDE, TRST and TROV. This is separate from player POVR. Existing pregame depth-chart refresh also calls the calculator.

| Overall component | Native TROV weight |
| --- | ---: |
| QB1 | 13% |
| HB1 | 11% |
| WR1/WR2 | 6% each |
| TE1 | 2% |
| LT/LG/C/RG/RT | 3/2/2/2/2% |
| LE/RE/DT1 | 5/5/6% |
| LOLB/MLB/ROLB | 5/5/5% |
| CB1/CB2 | 5% each |
| FS/SS | 4% each |
| K/P | 1% each |

FB, WR3 and all remaining backups and specialist slots have zero weight in TROV (some contribute to other unit ratings). The offense weights are QB 24%, HB 23%, FB 1%, WR1/2/3 13/11/3%, TE 3%, OL 22%. Defense: DL 32%, LB 30%, DB 38%. Special teams: K 37%, P 25%, KR/PR 19% each. Native calculation is position-specific, not necessarily the player's cached POVR; an offline estimate using POVR at these depth slots reproduces 29/32 stored end-season TROV exactly, remaining three within 1.

### Opening versus postseason after the 57-player polish

Source: TestSim.fra (training camp; SHA256 23061a00af69047d5a01c80e5ab34ca29615ab4d6c4233570fa560eceee905fd), TestSimEnd.fra (end regular season; 83f0362555b52eb02375e8eb213b0d015e057eb454b850bddd0fd5725cb8ad83). Both contain the same league of 32 clubs, 1,760 club players.

| Metric | Opening | End |
| --- | ---: | ---: |
| Stored TEAM.TROV range | 82-90 | 81-90 |
| Stored mean | 87.19 | 86.03 |
| Fresh weighted stored-POVR estimate range | 79.39-88.01 | 80.93-90.36 |
| Club player mean OVR | 76.48 | 77.63 |
| Club players 85+ | 324 | 423 |
| Club players 90+ | 110 | 187 |
| Club players 95+ | 30 | 46 |
| Club players 99 | 5 | 13 |

Opening cache differs from the fresh lineup approximation by an average 3.03 points; the end cache matches within one point (mean absolute error 0.094). The opening cache predates the roster recalibration. Stock 05 shipped displayed TEAM ratings 62-99 (mean 80.94), whereas stock lineups at the native weights estimate 78.88-89.01 (mean 84.83); published opening team values clearly were not simply the current native weighted mean. Therefore updating caches alone does not achieve a wide spread.

### Fixed-scale presentation candidate (original model)

Preserve the native position evaluation and team weights. For an illustrative fixed presentation scale use round(83 + 2.5 * (unrounded weighted OVR - 84)), clipped to 0-99. This is one design calibration, not a discovered NFL rule; do not normalize by yearly rank or force quotas. Opening: 71-93, 9 teams in the 70s, 19 in the 80s and 4 in the 90s; end: 75-99, 4/14/14. End inflation reflects the unretuned progression system, not a reason to reduce opening player ratings. Example opening projections (stored -> estimated current raw -> proposed display):

| Club | Stored | Weighted | Candidate |
| --- | ---: | ---: | ---: |
| Rams (STL internal) | 90 | 88.01 | 93 |
| Detroit | 89 | 87.51 | 92 |
| Buffalo | 90 | 86.76 | 90 |
| Baltimore | 90 | 86.64 | 90 |
| Chicago | 89 | 85.17 | 86 |
| Washington | 86 | 82.50 | 79 |
| Arizona | 85 | 80.28 | 74 |
| Tennessee | 82 | 79.58 | 72 |
| Miami | 82 | 79.41 | 72 |
| Indianapolis | 83 | 79.39 | 71 |

The weight matrix is executable data, not an editable database table. Static cache-only edits will be overwritten by native refreshes. Do not scale internal team fields globally until their consumers (simulation, roster and franchise logic, AI, UI) are verified. A display-only calculation is safer if the fields influence game behavior; avoid creating a new standalone DLL. Opening and in-season updates must use the same fixed mapping, preserve player attributes, chart choices, salary bands and morale, and be verified against matched saves. No game files or saves changed in this analysis.


### 99-overall attainability check

The illustrative mapping reaches a displayed 99 at a raw weighted lineup score of 90.20 (98.50 before half-up rounding). It does not require every starter to reach 90. TestSim has 22 positively weighted slots per team: 109/704 (15.48%) are at 90+; the per-team count ranges 0-8. The weighted-score mean is 84.07, sample SD 2.36; the 99 threshold is 2.60 SD above this opening mean. This is descriptive, not a guarantee of a normal distribution or a fixed probability of 99 over time.

| Opening lineup | Weighted score | Display | 90+ starters | 95+ starters | Lowest weighted starter |
| --- | ---: | ---: | ---: | ---: | ---: |
| Actual Rams | 88.01 | 93 | 6 | 4 | 74 |
| Hypothetical Rams dynasty | 90.20 | 99 | 7 | 5 | 76 |
| Actual end-season Rams | 90.36 | 99 | 13 | 4 | 78 |

The hypothetical lineup modifies only six grades in the actual opening Rams data: QB 90 to 95, HB 88 to 91, RT 75 to 83, LOLB 74 to 84, ROLB 78 to 86, CB2 82 to 85. The other 16 weighted slots remain identical. This adds 2.19 weighted points; its unweighted starter average is 88.36, with 15 of 22 weighted slots below 90. It proves mathematical feasibility with plausible individual grades and differentiated positions; simultaneous roster construction under the frozen salary cap and the eventual draft/progression system remains untested. The end-season Rams qualify largely amid known progression inflation and should not be treated as a healthy long-term frequency benchmark. No game or save edits.

A separate balanced illustrative lineup also reaches 99 with only six 90+ starters (three at 95+): QB97 HB92 WR95/88 TE87; LT88 LG87 C86 RG86 RT85; LE95 RE88 DT94; LOLB85 MLB89 ROLB86; CB94/88 FS89 SS88; K83 P83. Score 90.60, starter mean 88.77, lowest 83. That is a dominant team with exceptional depth across its starters rather than 20 superstars; cap feasibility is not yet established.

### Desktop display-only trial (19 December)

The Patch 6 executable also references TROV outside the menu getters (for example RVA 0x335959 and 0x35A262/0x35A4A9/0x35A566); shared TEAM writes are therefore deliberately avoided. The test module intercepts only three pinned UI query call sites, RVAs 0x1648F6 (matchup callback), 0x187D6A (row provider) and 0x22B779 (formatted team OVR). Original query return codes and non-TROV reads are unchanged. On a successful TROV query, it reads the active DCHT/PLAY cursors and applies the approved fixed scale to the 22 weighted slots using their cached player POVR, the same input as the dry run. Missing/ambiguous slots, invalid player grades, incomplete roster ownership or native query failure leave the original UI rating unchanged. A 250 ms in-memory per-team cache avoids repeated scans during presentation; only first success/failure per path is logged to the existing Gameplay.log. Native team-strength fields, player attributes, financial settings and saves remain unchanged. The other ROUTE/reference sites and all simulation inputs remain stock; wider display coverage requires in-game verification.

Unified test profile: Gameplay/Build-Test.ps1 -FranchiseCandidate -DepthChartRelease -SkipStartupVideos -FranchiseHistory -FinanceCandidate -TeamRatingTrial -EditPlayerTrial. TeamRatingScale.h/TeamRatingTrial.cpp/TeamRatingTests.cpp reside in Franchise/Depth Chart. Tests cover 0-99 bounds, monotonicity, 99 threshold, actual and hypothetical Rams, and invalid grades. Combined test DLL E837537C42F839DD41B75872127DBDBF3D9C58140FA72734E3D661055EC0A8FF installed in the desktop test build; native signature/UI interaction still awaits live confirmation. Prior DLL backed up in Gameplay/Local/TeamRatingTrial. That was the initial trial. Combined Gameplay 1.7.3 with display-only team ratings and Edit Player matches the test build, canonical stage and embedded installer 1.2.6.0. Offline verification passed; live UI checks are pending.

## Native tendency classification (PTEN)

Patch 6 classifier at VA `0x705C90` is called by the native editor at `0x64AFD0`. The first argument is primary position, the second selects rookie thresholds (`PYRP==0`), and the third is the ordered attribute vector. It uses absolute trait thresholds, not Overall, age, or Awareness. The output codes are position-specific; 2 usually means balanced. At veteran QB, Pocket (0) requires SPD <=65, AGI <=60 and ACC <=65; otherwise Scrambling (1) requires SPD >=67, AGI >=64 and ACC >=65; remaining cases are Balanced (2). Rookie QB uses the same Pocket rule but SPD >=70 for Scrambling once outside Pocket. The complete rule set for all 21 positions is in [Rosters/tendency.py](../../../Rosters/tendency.py).

Dec 19 verification: translated classifier agreed with an independent instruction-by-instruction replay of the captured native routine for 2,009 stock records, all 2,381 current opening players, and 63,000 seeded random rating vectors across 21 positions and both experience modes. The original stock stored PTEN disagrees with the native recalculation for 607/2,009; stored labels are not the same as the recalculated output and may reflect authored or older ratings. The recalculated tendency is not a direct measurement of real-life style.

The current opening roster had 1,089/2,381 stale stored labels (78/108 QB), including Lamar Jackson and Josh Allen (Pocket 0 -> Scrambling 1). The canonical reset corrected exactly 2,178 PTEN cells in 34 mirrored PLAY tables; all other logical records, OVR, finance table pins, 133 AWPL slots and non-opening player records remained unchanged. Desktop test archives verified after import; existing franchise saves and the built installer were not changed. Re-run `python -B Rosters/reset_tendencies.py` (dry run, add `--apply` to refresh the canonical mirrored CSVs) after final roster trait/position/experience changes and before database import/staging. No automatic in-franchise mod is needed for this opening-roster correction.

### Approved calibrated tendency model (desktop test)

The native recalculation was correct but not sufficiently selective: 58/108 opening QBs became Scrambling (Burrow, Mahomes and Stroud included); all 52 kickers became Power. Jacob accepted a soft 20% specialty A / 60% Balanced / 20% specialty B target for each position. A fixed trait-contrast score and thresholds were chosen using the 2026 roster, not forced per-year quotas. `Rosters/tendency_calibration.py` is the single definition: integer weights and strict cutoffs, with the already-balanced FB group retaining the stock rookie/veteran classifier. QB score = 0.45 SPD + 0.30 ACC + 0.25 AGI, below 64 Pocket, above 75 Scrambling, otherwise Balanced. Other groups compare athletic speed vs strength/break tackle or catching, receiving vs blocking, PBK vs RBK, mobility vs tackling/strength, and standardized kick accuracy vs power. The fixed coefficients and cutoffs for every position are in the source. Do not change individual ratings to force a style.

The reset tool now uses the calibrated model. Readback in both test archives matched all 2,381 players: codes 0/2/1 = 468/1,441/472. Relative to the prior native reset, exactly 1,039 players (2,078 mirrored PTEN fields) changed; every other parsed table/field, finance pins and AWPL capacity were unchanged. Burrow Balanced, Allen and Jackson Scrambling. Existing saves and the 1.2.6.0 installer remain unchanged.

The runtime `Gameplay/Runtime/TendencyTrial.cpp` hooks the verified native classifier at VA 0x705C90 (RVA 0x305C90) using the original cdecl three-argument form. Four direct call instructions at RVAs 0x24B08F, 0x360F40, 0x36A065, 0x36BF7B were independently located in the decoded Patch 6 code and pinned at runtime alongside the function entry signature. The hook replaces just the returned tendency for valid calibrated positions; FB and invalid inputs call stock. No DB write or per-year quota in the hook. The build generates C++ constants and 10,752 seeded cross-language vectors from the Python source; guard, editor, finance and team-rating tests passed. Startup/caller logs are bounded and use the existing Gameplay.log. Complete test DLL SHA-256 3DE0B4CF3BA431ABE905EE7D6AFC40AD928158952003ACA96B2FE865EFBAE644, built with the additional `-TendencyTrial` flag. Live multi-year validation is recorded below; the goal is agreement for truly recalculated and new rookie rows, not a prescribed future distribution. The native editor currently does not persist automatic preview PTEN changes via its guarded individual-rating commit; keep this distinct from the roster/draft calculation.

### Live franchise validation (19 December, four rollovers)

Source: desktop simulator run `Run-20261219-152933-20504`, 28 raw franchise checkpoints from Pre2026 through Camp2030. Read-only verification applied the exact Python classifier to the saved position, experience and attributes for every club and free-agent PLAY row. All **67,220/67,220** player observations matched stored PTEN (zero discrepancies), including the opening season, regular/postseason, re-sign, RFA, before/after UFA and training camp. Repeated checkpoints are observations, not distinct players. Excluded non-club/non-FA records. The log confirmed the runtime active plus three native generation/recalculation callsites, including rookie and veteran calls.

| Training camp | Returning/veteran rows | All rookie rows | New generated rookies | New rookies differing from stock classifier | Returning identities changing tendency vs previous year |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2027 | 2,278 | 257 | 257 | 127 | 85 |
| 2028 | 2,212 | 273 | 257 | 122 | 80 |
| 2029 | 2,161 | 267 | 257 | 101 | 71 |
| 2030 | 2,080 | 267 | 257 | 109 | 63 |

All 1,028 newly generated rookies match the calibrated classifier; 459 would have received different labels under stock. All 299 observed returning-player label transitions agree with recalculation at their new attributes and same position. Example: Josh Allen moved Scrambling to Balanced by Camp2030 (SPD/ACC 77->76 and AGI 70->69); Tory Taylor moved Power to Balanced in 2028 with KAC 83->86. This demonstrates actual recalculation over time, not merely retaining the opening-roster labels. No evaluation of long-run distribution, progression balance or manual Edit Player persistence is claimed. No saves changed. Subsequently staged at Jacob's request: 1,305 corrected opening players (2,610 mirrored PTEN cells against installer 1.2.6.0), all four installer profiles verified, with the player-calendar and duplicate Edit Player corrections in the same Gameplay 1.7.4 runtime. Installer 1.2.6.0 itself remains unchanged. The later verified Gameplay 1.7.5 stage preserves these features and adds career history/year/award presentation.
