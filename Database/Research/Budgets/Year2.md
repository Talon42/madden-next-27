# Year 2 franchise finance audit

[Project page](https://chatgpt.com/space/page_6e1a58b4c4308191879c70f4ccc546c3) · [Year 2 audit](SalaryTest2.csv) · [Club comparison](../../../Franchise/Budgets/Rollover.csv)

**The first rollover raised the cap by 18% and reconciled team payroll.** SalaryTest and SalaryTest2 are both at week index 0, with season indices 0 and 1. Cap enforcement, penalties and Owner Mode stayed on. Both saves specify 18 regular-season weeks.

## What changed

|Measure|Year 1|Year 2|
|---|---:|---:|
|League cap|$80,500,000|$94,989,992|
|Average club player charges|$62.34M|$79.30M|
|Current penalties across league|$0|$36.57M|
|Next-year penalties across league|$21.19M|$84.63M|
|Rostered players|1,760|1,718|
|Expiring deals|460|363|
|Teams whose stored total reconciles|0|32|

## How to calculate room

In Year 2, TEAM.TMSA equals the sum of PLAY.PCSA plus TEAM.TCP0 for every club. Subtract TMSA × $10,000 from SLRI.SCAD once. Subtracting TCP0 again would double count penalties. Year 1 fails this check for all teams, so rebuild opening totals from contracts during roster construction and verify the result in a fresh franchise. The saves establish that reconciliation occurred somewhere between snapshots.

All five opening TCP1 amounts reappear exactly as TCP0. Baltimore carries $10.41M on top of $80.10M payroll, leaving $4.48M. Another $19.08M sits in TCP1 for next year. Twelve additional clubs also have current penalties. The two saves cannot establish which transactions created them.

All 1,718 current charges match annual base plus bonus. Among 1,184 players matched by ID and name with the same team, contract length, total and bonus, and one fewer remaining year, every charge matches the next installment already in Year 1. Preserve contract schedules when changing league inflation.

## Inflation and offers

SCAD is $8 below exact 18% growth. All 19 SAYP minimums and four RFA tenders stayed unchanged. This fits SAYR row 0 (18, 0), but both first cap entries are 18. Year 3 can distinguish another 18% ($112.09M) from 16% ($110.19M) if the installed curve remains unchanged.

SADP minimum, desired and maximum amounts stayed within $1 of their prior values. The league demand maximum fell from $14,000,000 to $13,999,999. SFAT changed across all 170 rows, rising in 15 position groups and falling in two. Group 0 went from 857 to 963 while group 12 went from 537 to 513. Test offers for otherwise identical players before assigning a formula to SFAT. A larger cap alone does not establish equivalent growth in generated salaries.

## Owner finances and roster pressure

OWMI.OWRI rose from 1610 to 1899, consistent with truncating 20% of the cap in $10,000 units. A causal link needs a separate cap experiment. All 704 OTGO prices stayed identical. OTIS retained 32 completed season records. Six show OWIS below OWES (CIN, DEN, CLE, PHI, STL and PIT). Verify these fields against the owner income statement before interpreting them as losses. Weekly OTIW records have reset.

No Year 2 club exceeds the reconstructed cap. New England has 45 players and about $330K available. The Giants have 51 and $440K. Detroit has 50 and $710K. Baltimore also has 45 players despite $4.48M available. Check roster requirements and whether the CPU fills vacancies after another week before attributing short rosters to the cap.

**2026 design priority** — validate opening team totals, CPU roster depth and future penalties before converting real contracts. Compare the same save at the next rollover to test inflation timing.

Run from Franchise/Budgets with Python 3. The comparison estimates room from contracts and current penalties independently of TMSA. The difference column is stored minus reconstructed. Owner fields remain in raw units.

```powershell
python rollover.py ../../../MaddenNext27/Saves/Saved/SalaryTest.fra ../../../MaddenNext27/Saves/Saved/SalaryTest2.fra
```
