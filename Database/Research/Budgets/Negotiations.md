# Coach and player salary negotiations

[Project page](https://chatgpt.com/space/page_aa5942e33f0c8191b06dfc45a355b80a) · [Coach market summaries](../../../Franchise/Budgets/CoachMarkets.csv) · [Position bands](../../../Franchise/Budgets/PlayerBands.csv) · [Player correlations](../../../Franchise/Budgets/SalarySignals.csv)

**Recommendation** — Inflation-adjust the four coach salary bands and opening staff contracts together for the first test build. Keep the game's candidate-specific variation. Use real-world figures later as role-level benchmarks if the resulting market feels too low. Replacing only the starting contracts leaves the market for replacements anchored to older settings. No changes to game data were made.

## Coach salary generation

The installed PC game separates three stages. Member 3 of DB_TEMPLATES.dat supplies SACP with one row per job. The executable contains a query for SMID, SMAD and SIDO by COPS. In offseason saves, OSCE stores one expected salary and term per coach ID and role. OCSS records a team and proposed terms, OWSC holds the market state and COCH contains staff contracts. These records are separate from player cap charges.

|Role|Opening minimum|Initial amount|Configured maximum|Observed expected term|CPI initial amount|
|---|---:|---:|---:|---:|---:|
|Head coach|$100k|$3.50M|$10M|3 years|$5.95M|
|Offensive coordinator|$100k|$700k|$5M|2 years|$1.19M|
|Defensive coordinator|$100k|$650k|$5M|2 years|$1.11M|
|Special teams|$100k|$150k|$3M|2 years|$260k|

The CPI column illustrates the project factor of 1.700607 rounded to $10,000. These figures are model targets. They are not estimates of real NFL salaries. The corresponding maximums would be $17.01M, $8.50M, $8.50M and $5.10M. Verify coach salary units on the hiring screen before writing. The $50,000 owner ledger conversion applies to accounting totals.

**Evidence of individual variation.** SalaryEndY1 and SalaryEndY2 contain 97 and 106 candidates, each evaluated for all four jobs. That gives 812 expectation rows across two snapshots. Among the 79 Year 1 candidates without a team assignment, head-coach expectations have 26 distinct amounts from 286 to 404 raw units. The same group has 16 distinct offensive, 14 defensive and seven special teams amounts. Even before matching a team, role alone cannot explain the figure.

**Offers and limits.** All 18 Year 1 and 65 Year 2 OCSS records match OSCE salary and term for the same coach and role. OWSC also agrees on salary, term and team. This proves consistency at capture. OSCE has an update query, so a later snapshot cannot prove the original ask, a bidding premium or an acceptance threshold. Member 9 COCO has apparent term bounds of 1–5 years for head coaches and 1–3 for assistants, consistent with opening COCH terms. The configured salary maximum is a strong candidate for a demand limit. No test forced a quote or user offer across it. CESL and CSAL are 14-bit fields with 16,383 raw values above zero. Storage capacity and negotiation rules are separate limits.

**Ratings and personality.** No single coach OVR field appears in the OSCE lookup. The candidate table includes motivation, chemistry, knowledge, ethics, age and position skills. Across the full pools, motivation correlates with head-coach expectations at +0.37 and +0.52, chemistry at +0.33 and +0.44. Assignment status and candidate mix can confound these relationships. The data do not establish weights, a random component or a personality multiplier. A quote keyed by coach and role exists without a bidding team. Cap space is therefore unnecessary to look up that quote. A club’s budget may still affect bidding or acceptance.

## Inflation

The first transition raised the player cap about 18% while the coach bands were flat within one dollar. The second raised the cap about 18% again while the four coach minimums, initial amounts and maximums rose about 1%. The head-coach initial amount moved from $3.50M to $3.535M. Median head-coach expectations remained 355 raw units in both pools. Existing contracts and the market reference values must be tested separately.

All 170 player demand rows also moved approximately 1% on minimum, initial amount, maximum and nonzero bonus at the second transition. The two increment fields stayed at $10,000. This fits the observed SAYR.SLIP sequence of 0 then 1. A controlled SLIP change is needed to prove the linkage. Before implementing the 8% cap curve, test whether changing player minimum growth also moves coach bands, tenders and player demands. Avoid applying growth twice.

## Player negotiations

The game has 17 position groups with ten SRRI tiers each in SADP. SMID, SIDO, SMAD and SBID are minimum, initial demand, maximum and bonus parameters. The top QB row starts at $6M minimum, $9.6M initial, $14M maximum and $3.84M bonus. Top-tier maximums range from $3M for punters to $14M for QBs and corners. SLRI.SMAD also starts at $14M. Nine opening rows have an initial amount below the configured minimum. The fields alone cannot establish how the game clamps a final ask. SFAT tracks the top-five salary benchmark and should be tested separately from ordinary demands.

All five SalaryTest and SalaryEnd snapshots had empty FAPL, RFPL, PLRS, DROS and SIOF tables. The executable’s free-agent queries include position, OVR, expected salary, bonus, length and offered amounts. They establish what is stored. Exact OVR cutoffs, bonus tradeoffs and acceptance logic remain open.

**Signed contract evidence.** In SalaryTest2, 316 rostered veterans had all contract years remaining. Annualized total pay equals PTSA divided by PCON, with bonus already included. The correlation with OVR is +0.69 overall and +0.79 after subtracting each position group's mean. Within identical position groups and OVR, 195 players have peers. Residual pay correlations are +0.03 for importance and approximately zero for morale. These are signed contracts in a translated roster, not a direct sample of opening asks. None exceeded the corresponding top-tier maximum on annual average, which does not prove hard enforcement.

A [contemporary GameSpot review](https://www.gamespot.com/reviews/madden-nfl-2005-review/1900-6104311/) describes player preferences for weather and prestige in negotiations. That supports testing team appeal separately from the amount requested. Morale is a different measure from personality. Available cap room could constrain the maximum offer without changing a player’s expected pay. No current save isolates either effect.

## Decision tests

1. Capture a staff market before the first bid. Reload separate branches and offer the same coach the same job at the expected amount, one menu step below and above, then change only the term. Compare OSCE before and after each bid, OCSS, OWSC and the signed COCH row. Check whether staff expense affects owner cash and player cap independently.
2. On fresh builds vary only the head-coach SIDO by 20%, then only SMAD below a normal quote. Separately change opening CSAL while retaining the original bands. Check whether new candidates, renewals and user offer controls follow each input. Repeat on multiple openings to separate random variation. Change one candidate trait at a time before expectations are generated.
3. Compare identical free agents at the start of bidding and after one offer. Preserve a pre-bid branch. Track FAPL or RFPL expected total, first-year charge, bonus and term versus offered amounts. Vary OVR one point at a time around tier boundaries. Test competing offers, preference, morale and team cap space independently. Compare a fixed total with different bonus splits. Record screen maximum, rejection reason and signed terms.
4. Run a cap-only control and a minimum-growth-only control through offseason, renewal and another hiring cycle. Accept a coach policy only after verifying replacement hires remain comparable to opening staff. If CPI targets diverge from the intended market, calibrate the four role anchors and starting salaries together.

## Reproduction

Run `python negotiations.py` from Franchise/Budgets using the existing installed research snapshots. The script emits aggregates only. SalarySignals uses Pearson correlations after subtracting group means and dropping singletons. Band means five OVR points. Blank correlations indicate no variation. Positions follow Rosters/derived.py and the grouping in inventory.py. SalaryTestOS1 is excluded from the two-season coach count to avoid combining parallel offseason runs.

For role order see the local AMP checkout under Rosters/Local/amp/MaddenEditor/Forms/CoachEditControl.Designer.cs. For field interpretation see Core/Record/CoachExpectedSalary.cs, CoachRecord.cs, RestrictedFreeAgentPlayers.cs and PlayerSalaryDemands.cs. Static query references in the installed mainapp.exe include the SACP lookup at file offset 0x45D990 and OSCE insert, select and update strings at 0x46DF98, 0x46E560 and 0x46E698. These are build-specific data references, not executed arithmetic traces.
