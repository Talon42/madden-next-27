# Franchise Finances (Budgets)

Modernizes Madden 2005's franchise economy for the 2026 NFL.

## Features

- Starting salary cap: $301.2 million.
- Annual salary cap and salary demand growth: 6%.
- Minimum salary: $885,000 for rookies, increasing with experience.
- Veteran salary and signing bonus demands based on position and overall.
- Draft picks receive fixed four-year contracts by pick number. New offers scale with the current cap.
- Maximum annual contract offer: $90 million in the first season.
- Modernized restricted free agency tenders and selected Owner Mode prices.
- Expanded financial limits and billion-dollar displays.
- Prevents invalid injured-reserve cap credits for players who no longer belong to a team.

Salary cap room and owner cash are separate. Unused cap room cannot be spent on stadium upgrades.

## How this mod works

This mod has two parts.

1. Database edits control what the game charges and pays. The starting cap, annual growth, salary demands, salary minimums and owner prices can all be changed using the CSV files listed below.

2. The expanded database layout and game code fix limitations in the original Madden 2005 finance engine. These are not normal CSV settings:
   - Expands contract and owner ledger storage. For example, the old signing bonus field could hold only $81.91M; the new field can hold up to $1.31B. These storage limits are not guaranteed safe contract offers.
   - Fixes the annual calculation of an owner's cash balance when revenue and expenses become large.
   - Fixes shared league revenue calculations when the salary cap exceeds the old signed-dollar limit.
   - Displays amounts of $1 billion or more as billions (for example, $2.13B instead of $2132.21M). Smaller amounts retain the original format.

The expanded database fields and game code work together. The code is built into MaddenMods.dll, which is already part of Madden NEXT 27. There is no separate Budgets DLL. You do not need to run or change the source files to customize the CSV settings. Changing the game code itself requires rebuilding the shared DLL through Gameplay/Build-Test.ps1; see Technical Guide.md.

## What is in this folder?

Source
- OwnerCashTrial.cpp: annual owner cash calculation and finance display fixes.
- OwnerRevenueTrial.cpp: shared league revenue overflow fix.
- OwnerCashMath.h: the corrected arithmetic and billion-dollar formatting.
- FinanceNewsBillions.inl: billion-dollar formatting in news and finance text.
- InjuryCapGuard.cpp: verifies current club membership before injury cap relief.
- RookieScale.h and RookieScaleTrial.cpp: draft-slot pay, four-year terms and locked signing controls.

Tools
- audit_budget.py: inspect the cap, payroll, penalties and future contract commitments in a franchise save. It can also read the annual growth table.
- rollover.py: compare the finances of two consecutive seasons.
- compare_market.py: compare free-agent prices and cap changes between two offseason saves.
- Tools/README.md contains the commands for these optional tools. They do not modify the game or saves.

Tests
- InjuryCapGuardTests.cpp: native x86 selection and commit regression checks.
- OwnerCashTests.cpp: automated checks for large cash amounts, negative balances, unit conversions and billion-dollar formatting. It is used when building the game code, not during gameplay.

Research
- Findings and examples about how contracts, the cap and owner finances work, including the 30-year franchise tests and NFL contract benchmarks. These files explain why the settings and fixes were chosen; they are not settings or active game code.

Technical Guide.md covers the field limits and a worked example of changing the billion-dollar display threshold, rebuilding the DLL and testing the change.

## Customize

All editable settings are in the Database folder. Paths below are relative to Madden Mods.

Starting salary cap
- Database/TEMPLATES.SLRI.3.csv and Database/TEMPLATES.SLRI.6.csv
- SCAD = opening salary cap in dollars.

Annual growth
- Database/TEMPLATES.SAYR.csv
- SCIP = annual cap growth; SLIP = annual salary demand growth.
- Both use whole percentages (6 means 6%).

Maximum annual offer and RFA tenders
- Database/TEMPLATES.SLRI.3.csv and Database/TEMPLATES.SLRI.6.csv
- SMAD = annual offer limit; RFA1 through RFA4 = tender amounts, in dollars.

Minimum salaries
- Database/TEMPLATES.SAYP.3.csv and Database/TEMPLATES.SAYP.6.csv
- PYRP = years of experience; SMID = minimum salary in dollars.

Veteran salary and bonus demands
- Database/TEMPLATES.SADP.3.csv and Database/TEMPLATES.SADP.6.csv
- PDRP = position group; SRRI = rating tier.
- SIDO = salary; SBID = bonus; SMID and SMAD = band limits.

Owner Mode
- Database/STREAM.OSUI.csv: STUC = upgrade cost; STUM = annual upkeep ($50,000 per unit).
- Database/STREAM.OWSP.csv and Database/STREAM.OWCP.csv: OWGA = reference price.
- Database/TEMPLATES.OTGO.csv and Database/TEAMS.<club>.OTGO.csv: OWGP = opening item price.
- Database/STREAM.OWSM.csv: OWEM = stadium maintenance ($50,000 per unit).
- Database/STREAM.OTVI.csv: OTVI = local TV revenue ($50,000 per unit).

Edit both copies where listed. Keep column headings, IDs and row order unchanged. For field definitions see Database/_TableDictionary.md.

## Example: change annual growth from 6% to 5%

1. Open Database/TEMPLATES.SAYR.csv.
2. Change SCIP and SLIP to 5 on all 30 rows.
3. Save the file and close Madden.
4. Run Database/_Test Import.cmd and select your game folder.
5. Start a new franchise. The opening cap should remain $301.2M and increase to approximately $316.26M in the second season.

To restore 6%, change both columns back to 6 and repeat steps 3-5.

## Notes

- Start a new franchise after editing opening financial tables. Existing franchises retain their own values.
- Existing signed contracts retain their salary schedules.
- The game blends adjacent salary tiers; changing one band does not guarantee an exact signed contract.
- Owner prices were adjusted once for inflation from 2005 to 2026. They do not all grow by 6% annually.
- Draft-slot pay applies only on Sign Draft Picks. Free agency and extensions use the normal rules.

## More information

- Technical Guide.md: mechanics, limits and development.
- Tools/README.md: inspect financial values in franchise saves.
- Research/README.md: findings from finance tests and NFL salary benchmarks.

## User rookie signing screen

At the Sign Draft Picks task, user-owned teams explicitly choose Sign Players and confirm Yes. The full remaining class is preflighted against exact current-year fixed four-year contract charges, actual roster slots (55), identities and native validation before the first acceptance. A deterministic shortage signs nobody and shows the exact required cap room and/or roster slots; the game does not cut user players. Successful Yes refreshes the visible list and ratings. Coach-management Sign Draft Picks is removed from the UI; an explicitly confirmed Skip All Offseason Tasks on the normal schedule path safely signs compliant human classes or stops on the task and prompts. CPU native signing remains unchanged. The distinct stock direct full-year simulation path is not overridden; unexpected native mid-commit faults are not advertised as crash-atomic rollback.
