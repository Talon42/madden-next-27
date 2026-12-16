# Salary cap and free agent demand

## Cap350Y2 rollover

**The cap carried through rollover. Player demands grew much more slowly.** Cap350UFA and Cap350Y2 are at the same unrestricted bidding stage in successive seasons (MCSA 21, PSOD 29, no bidders). SCAD went from $350,000,000 to $412,999,936, about 18%. OWRI advanced to 7,000 units ($350M for the outgoing season). Baltimore used $76.45M with zero penalties and had $336.55M available after display rounding.

Across all 170 SADP rows, minimum, initial, maximum and bonus parameters matched 1% growth within $2. Those fields also match SalaryEndY2 at a $112,088,184 cap. That comparison save is earlier in the offseason. The SFAT benchmark differed in 130 rows. All four coach salary bands and 19 minimum rows match the lower-cap save.

The market changed from 861 to 611 players. Median annual asks rose from $790k to $990k and the top ask from $5.66M to $6.80M. For 268 returning players matched by ID, name, position and OVR, the median individual change was +1.07% using PESA divided by PECL. Holding PSRR constant as well leaves 153 players with a median change of +1.00%.

This rules out a one-season catch-up for these saved bands. It does not establish how a fresh franchise seeds its economy. Test a new franchise with only the initial cap changed against an otherwise identical control before finalizing demand multipliers. Keep annual cap growth and demand growth independently testable.

## Verified two-cap result

**Raising the cap from $94,989,992 to $350,000,000 changed zero of 840 matched opening requests.** CapBaseUFA and Cap350UFA supersede the earlier same-cap comparison. Both are at MCSA 21 with active unrestricted bidding, PSOD 29 and no bidders. Baltimore’s $85.45M charge and $10.41M included penalty match both screens.

The pools contained 862 and 861 players. The 840 common IDs span all 17 position groups and match on age, experience, position and OVR. Every expected total, term, bonus and first-year charge matched exactly. Median annual demand was $790,000 and the maximum was $5.66M in both markets. FAHD differed for 558 shared players. Its meaning remains unverified.

**Implementation decision** — Calibrate player demand bands independently of SCAD. Test one SADP position group against unchanged controls before scaling all 170 rows. Check the global SMAD limit, salary minimums and bonus storage. Verify annual growth separately because SLIP also tracks coach and tender changes. This experiment isolates a mid-offseason cap change. It does not test fresh-franchise initialization, competing bids or final contracts. No additional baseline save is needed.

Reproduce with `python compare_market.py ../../../MaddenNext27/Saves/Saved/CapBaseUFA.fra ../../../MaddenNext27/Saves/Saved/Cap350UFA.fra`. The MOIN warning reflects only MNAI (773 versus 763).

## First unrestricted market comparison

**Both ufabase.fra and ufa350.fra store $350,000,000 in SLRI.SCAD.** CapBaseResign.fra still has $94,989,992. The cause of the change is unknown. The two market files provide a repeated high-cap observation. This pair was superseded by CapBaseUFA and Cap350UFA.

Both markets are active (FAIN.SOST 1, PSOD 29). All bidder IDs are 1023. Annual demand uses FAPL.PESA × $10,000 divided by PECL. The bonus is already part of the total under the contract convention.

|Metric|ufabase|ufa350|
|---|---:|---:|
|Players|846|853|
|Median annual ask|$790,000|$790,000|
|Maximum annual ask|$5.66M|$5.66M|
|90+ OVR players|6|5|
|Median ask at 90+ OVR|$5.10M|$5.20M|

All 836 shared PGIDs match on expected total, years, bonus and first-year charge. Only FAHD differs in the shared FAPL rows. All 170 SADP rows match. The highest ask equals 1.62% of the cap. The sample tops out at 91 OVR. This is an observed maximum, not proof of a hard ceiling.


## Re-signing checkpoint

CapBaseResign and Cap350Resign reached MCSA 16 from 15. REIN.ROST is 1. RFPL cleared and FAPL, PLRS, SCON and SIOF were empty. I initially described the starting point as unrestricted free agency. The stored progression is restricted free agency, re-signing, then open bidding.

Both branches retained their caps ($94,989,992 and $350,000,000). Baltimore had $75.04M in current player charges plus $10.41M penalties in both. The $350M screenshot correctly shows $85.45M used and $264.55M available. All 170 SADP rows and all SAYP rows matched. Across 2,589 PLAY records matched by PGID, the only differences were PFHO and PLHY on four players. The five restricted offers already stored before the split became identical deals in both branches. The other four entered the free agent pool. These results cannot establish the response of newly generated demands.

AMP tentatively calls PFHO a holdout indicator. Four records had PFHO 1 under the original cap and zero under the higher cap. The Baltimore record was Stanley. Hawkins had PFHO 0 and morale 1 in both. A trade request alone cannot demonstrate a salary-demand failure. Repeat the baseline to test variation.


[Project page](https://chatgpt.com/space/page_0fd58122f2208191ac8ac5898f49c388)

**A larger cap alone is unsafe to rely on for player salary growth.** SalaryTestUR has an active restricted market (RFIN.SOST = 1), nine RFPL expectations and five RFST records. FAIN.SOST = 0 and FAPL is empty. The unrestricted market has yet to populate in this snapshot.

## Observed growth

The cap rose from $80,500,000 to $94,989,992. Across all 170 position and tier combinations, each minimum, initial demand, maximum and bonus stayed within $1 of the original. At $112,088,184 the same parameters were within $3 of 101% of the opening values. That matches the first two minimum growth entries of 0% and 1%. This establishes separate growth in the saved bands. A cap multiplier during offer generation remains untested.

The nine restricted expectations annualize to $600,000–$5.20M with a median of $2.80M using PESA divided by PECL at $10,000 per unit. This small pool is not representative of all positions. The opening top QB initial amount of $9.60M represents 11.93% of $80.50M and 2.74% of $350M if unchanged. The configured $14M upper parameter would be 4% of $350M. Its enforcement remains open.
