# Opening payroll, cap and salary growth

## What was investigated
The project separated salary-cap enforcement from owner cash, reconciled opening and rollover payroll, and isolated cap growth, salary growth, and offer limits. This is evidence, not installer instructions. For current settings see Franchise/Budgets/README.md and Franchise/Budgets/Technical Guide.md; for native width and code traces see Long Franchise Audit.md in this folder.

## Findings
- Historical stock-width control SalaryTest.fra: $80.50M cap, 1,760 rostered players (55 per club), $62.34M average player charge, zero current penalties, 460 final-year contracts. All 32 stored TEAM.TMSA caches initially disagreed with summed PLAY.PCSA; San Francisco stored 4,399 units versus 8,100 of player charge. Disagreement alone does not establish native cap enforcement.
- PLAY charge selects slot PCON minus PCYL; PCSA equals current PSA plus PSB. In the opening sample PSBO equals the sum of yearly bonus installments and PTSA equals total base plus PSBO. Bonus is already included in total. Seven slots exist. TEAM.TCP0 is current dead money, TCP1 is next year. Reconciled TMSA includes TCP0 once; do not add it again when deriving cap space.
- Historical 2026 opening cap sweep: 14 clubs had at least $25M more room than the outside reference and six had at least $50M more. Adding the full reference's current dead money would put 27 teams over a universal cap or 18 over inferred adjusted caps; NFL and Madden roster/charge populations differ. Miami's old $172.09M display omitted $23.23M of current penalty; matching-model room was $148.86M.
- Match published base years, signing bonus schedules and distinct dead money in the translated roster. Avoid amount overrides to force arbitrary opening cap room. Do not encode a negative credit in unsigned TCP0. Actual use of all real-world dead money or cap credits remains unverified.
- Native rollover provides separate knobs: SCIP affects league cap; SLIP affects salary-market amounts. Season index starts at 0; member 9 has 30 SAYR rows. Original cap rows started 18, 18, 16, 10, 8, 4, not a flat 2%. In the controlled Year 2 test only index 1 SLIP changed 1% to 8%; both branches ended at $412,999,936 cap and 7,000 shared-revenue units.

|Team|Contract charges|Room before penalties|
|---|---:|---:|
|San Francisco|$81.00M|$0.50M|
|Seattle|$79.42M|$1.08M|
|Baltimore|$76.18M|$4.32M|
|Miami|$38.65M|$41.85M|

|Parameter|Cap350Y2 (1%)|Slip8Y2 (8%)|
|---|---:|---:|
|Top QB initial amount|$9,695,998|$10,367,998|
|Global maximum parameter|$14,139,998|$15,119,998|
|Head coach initial amount|$3,535,000|$3,780,000|
|Rookie minimum|$202,000|$216,000|
|Highest RFA tender|$1,838,200|$1,965,600|

The same controlled salary rollover scaled all 170 SADP rows, four SACP rows, 19 SAYP floors, four RFA amounts and global SMAD within $1 of the 8% calculation. 419 of 422 matched unbid annual asks rose; median +6.78% vs predicted +6.93%; all terms matched. All 91 also matching PSRR rose (median +6.94%). PSRR semantics and universal signed-deal scaling are unknown.

## Data map and what matters now
- SLRI.SCAD is raw dollars, SLRI.SMAD is the league annual offer ceiling, and SAMU is the $10,000 salary-unit/step. Do not confuse league SMAD with SADP row maximum. Starting cap, salary bands, and growth are separate from booked owner cash.
- DB_TEMPLATES members 3 and 6 carry SLRI, SAYP, SADP; member 9 SAYR holds growth, and member 5 is the roster. SADP: 17 PDRP groups x 10 SRRI rows; SMID/SIDO/SMAD/SBID are floor/base anchor/maximum/bonus anchor. SAYP.SMID minimum by PYRP and RFA1-4 tender values were independently observed to scale. SACP coach bands are described in Negotiations.md.
- The 32-club SalaryTest and SalaryTest2 CSVs retained here are compact evidence of the old controls, not a current roster recommendation. Larger historical copies were removed. The optional read-only Franchise/Budgets/Tools/audit_budget.py can inspect a supplied supported save or template, and the rollover tool can compare newly produced checkpoints. Exact old replay requires the original fixtures; do not fabricate them from the extracts.
- Current policy last verified at the built 1.2.7.0 profile: $301.2M starting cap, $90M annual offer ceiling, 6% SCIP and SLIP across all 30 rows. For any later release verify canonical Database CSVs and the current guide. The two historical careers used 8%, so they do not validate the current salary/roster calibration.
