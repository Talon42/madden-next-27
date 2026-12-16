# Financial database inventory

[Project page](https://chatgpt.com/space/page_c4cd3f00a44081919749f3daa3009b16) · [2026 plan](../../../Database/Research/Budgets/2026%20Plan.md) · [Generator](../inventory.py)

**The primary owner price catalogs are in data0/StreamedData.db.** DB_TEMPLATES.dat supplies league settings, growth rates and opening price copies. Franchise saves record transactions and balances. This inventory covers the installed MaddenNext27 databases and three SalaryTest snapshots. It identifies stored values and observed relationships. No game file was changed.

## How to read the evidence

A match means the values agree in the available data. An editor label comes from the local Madden AMP source. A candidate still needs a controlled test. Owner amounts below are raw game units. Do not apply the $10,000 player multiplier to owner accounts without confirming the screen amount. Record the quote, debit, year-end posting and reload separately.

SalaryTestOS1 and SalaryTest2 show different upgrade choices for the same stadiums. Treat them as separate examples. They cannot establish a continuous transaction history.

## League and contracts

|System|Source and destination|Finding and action|
|---|---|---|
|Options|DB_TEMPLATES member 8 GOPT and save GOPT|OFSC, OSCP and OOWN are cap, penalty and ownership switches. Defaults read 0/0/1 and all saves read 1/1/1. OSCP has one bit. Locate penalty math with a controlled release.|
|Cap and tenders|Members 3 and 6 SLRI|SCAD is dollars. SMAD is the demand limit candidate. SAMU is the step. RFA1–4 are tender amounts. Test menu order and which template wins. SAIP and SIIP both read 2. Neither explains the observed 18% increase.|
|Salary floors|Members 3 and 6 SAYP|19 PYRP rows with SMID in dollars. Both copies match the opening save. Test $5,000 differences through the $10,000 contract interface.|
|Inflation|Member 9 SAYR|30 SEYR entries with SCIP and SLIP. No SAYR table in the saves. Test the first two rows independently.|
|Position demands|Members 3 and 6 SADP|170 PDRP and SRRI pairs. SMID, SIDO, SMAD and SBID are the minimum, initial, maximum and bonus inputs. SBLA and SBMA are increment leads. SFAT is a derived value in the save.|
|Team charge|TEAM and PLAY|TMSA equals summed PCSA plus TCP0 in all 32 clubs in both offseason and Year 2. Opening totals fail for all 32. TCP1 holds future penalties. Do not add TCP0 twice.|
|Offer state|PFTA, RFPL, RFST, FAPL, PLRS, DROS and SIOF|PFTA has player and team IDs only. RFST is the AMP tender record. Capture saves during actual offers. Empty tables do not supply global prices.|

**Tag calculation lead.** Across all 51 position-group observations, every one of the ten SADP.SFAT tiers equals the integer part of the average of the top five rostered PLAY.PCSA values in that group. For Year 1 QBs the five raw charges are 865, 865, 853, 853 and 853. The average is 857.8 and the stored value is 857. The 17 Madden groups combine left and right tackles, guards, ends and outside linebackers separately. Modern NFL categories combine additional groups. Treat SFAT as a computed benchmark. Check a real tag offer and prior-pay floor before implementing an override. Writing template SFAT alone is unlikely to persist.

## Owner accounts and income

|System|Tables and fields|Evidence|
|---|---|---|
|Shared receipts|OWMI.OWRI, OWLI, OWOI and member 9 OWII|Member 3 OWRI starts at 0. Opening and offseason saves read 1610, then Year 2 reads 1899. OS1 already has the $94,989,992 cap. Shared revenue can lag the cap. OWII.OINM and OEXM are both 50000 and OWRP is 83. Test units and timing independently.|
|Selective TV|StreamedData OTVI to OWTI.OWIV and OWTY|40 offers. Amounts 44–174, terms 1–3. All three Year 2 pairs match the catalog. CIN 80/1, DEN 82/3, BAL 104/3. AMP confirms the field labels. OTVM ranges from 8 to 16. Eligibility and OBIN.OTVX/OTVZ remain unverified.|
|Operating statement|OTIW and OTIS|OWIT tickets, OWIC concessions, OWIM merchandise, OWIP parking, OWFA attendance and OWFS support. All 282 positive ticket entries in OS1 match the 272 regular and 10 postseason home dates through week index 20. OWIS and OWES remain zero in OS1. Compare their later totals with the owner statement.|
|Cash and limits|OWTI, OWMI, OWII and OTIS|No unique opening cash or borrowing limit has been identified. Check one purchase with no week advance, then one weekly advance. Compare OINB, OWEF, OWIO, OWER and displayed cash against accumulated income less expenses. Do not assign a balance to a zero field by name.|
|Advertising|Member 3 OADI, OTAD and member 9 OTAI|Four definitions, 128 club rows and 80 parameter rows. Match OWAT, change one OWAP amount and compare weekly OWEA.|
|Commercial agreements|Member 3 OWTS|50 records. TFOS is a quote candidate, TFSA an assigned amount, TFYL a term and TGID the recipient. Verify the agreement type separately from naming rights.|
|Stadium naming rights|StreamedData OSSI to STAD via SSID|97 offers. SSIC and SSYL match all 8 active OS1 deals and all 11 Year 2 deals. SSI1–3 are candidate choices.|
|Market and demand|OWCI, OWFI, OGAA, OWFS, OWCG, OWFW, OACI and OFAC|Keep ratios and attendance parameters separate from prices. OACI and OFAC have indices 0–16. Check week 18 access before extending either table.|

## Prices and stadiums

- **Opening prices** — All 704 entries agree across DB_TEAMS, member 3 OTGO and the saves. Map template TGID to save TEAM.TOID, then use save TGID. Direct TGID matching fails for most entries. All 192 seating prices match OWSP.OWGA by SGID and OWGT. All 512 remaining prices match OWCP.OWGA by CYID and OWGT. Member 3 OWGP has 22 category definitions. Luxury boxes have OWGM 100. Test that multiplier before pricing. Change each copy independently to establish precedence.
- **Upgrades** — StreamedData OSUI defines 46 options. Join OSUP.STID to OSUI.STID and OSUP.SGID to TEAM.SGID. All 17 OS1 costs match STUC against OWTI.OWEU. OSUP stores IDs. OWEU resets to zero in Year 2 despite installed improvements. Preserve STUB, STUF, SUII and STRY unless independently decoded.
- **Maintenance** — Start with OWSM.OWEM by SGID and add OSUI.STUM per upgrade. This predicts 32/32 opening, 32/32 offseason and 31/32 Year 2 OWTI.OWEM values. NYJ stadium 16 has upgrade 5 and maintenance 170 versus predicted 180. Investigate posting time. Solar panels, passive ventilation and rainwater collection decode to −20, −12 and −28 as signed 16-bit adjustments. Verify savings before scaling.
- **Construction** — OCRS has 122 component rows. Inspect SSEC and SSCO alongside seat counts, OWEM, SRCS and SCST. Compare builder quotes while changing one section. OWST has 13 stadium presets. The Year 2 OTRL row for team 12 points to new stadium 31. ORCC 5064 plus ORTC 1266 equals OTRO 6330. A single 80/20 split does not establish a universal financing rule.
- **Relocation** — ORPI has 102 offer rows. The three active CITY pairs match OWRC and OWRY within CTDI–CTDX demand bands in both OS1 and Year 2. Mexico City’s 361/2 also appears in OTRL. ORCA, ORAD and ORBA are leads for response and financing behavior.

## Implementation order

1. Test one upgrade purchase and one TV award on copies to establish owner units and posting dates. Record cash before and after. Include a maintenance-saving upgrade and a nonrecipient.
2. Isolate each duplicate source with a small distinct change, then compare a new franchise and a reloaded save. Confirm which values regenerate and which are copied once.
3. Test cap, tender, tag and penalty calculations independently. Keep player and staff conversion deferred. Verify annual funding and owner cash at the same franchise stage.
4. Merge with Schedule and Draft Class using a single coordinated build per file. Preserve the 704-row OTIW capacity, 22 OWFW rows, existing schedule changes and draft data. Verify untouched tables and repeat the inventory after installation.

## Reproduce and inspect

Run `python inventory.py` from Franchise/Budgets. Input paths are relative to the project. Use the listed filenames and build. The script reads source files and replaces only its CSV reports. It validates DB v8 directory, header and table checksums with the existing Rosters reader. Counts are specific to the files in [Sources](Sources.csv).

- [Tables](Tables.csv) covers all template, streamed and save tables plus selected team archive tables. Member numbers start at zero. The scan validated 2,506 tables in 248 databases. Empty archive slot 10 is skipped.
- [Fields](Fields.csv) contains 2,608 field occurrences across selected tables and sources, including transaction and contextual fields. DB_TEAMS identical layouts appear once per schema with ranges for that representative member. PLAY, TEAM and GOPT are filtered to relevant fields. Offsets are bits from the start of a record. Numeric statistics are unsigned bit patterns. Decode signs and float representations separately. Type 0 is text.
- [Checks](Checks.csv) gives sample counts. Zero tested means no evidence. [Markets](Markets.csv) gives the season stage, cap, revenue and weekly capacity. [Clubs](Clubs.csv) joins teams to stadiums and accounts. [Tag basis](TagBasis.csv) compares 17 group averages against 510 tier values.
- [Upgrade costs](UpgradeCosts.csv), [TV offers](TV.csv) and [price categories](Prices.csv) use raw values. Common labels describe the most frequent category name. Local/ holds reproducible numeric extracts for OCRS, ORPI, OSSI, OWTS, SAYP, SLRI, SAYR, OWSM and OADI. These local extracts are ignored by Git.
- Editor labels come from Rosters/Local/amp/MaddenEditor/Core/OwnerRevenue.cs, EditorModel.cs and Record/{Income,LeagueRevenue,SalaryCapRecord,SalaryCapIncrease,PlayerSalaryDemands,TeamRecord,StadiumRecord}.cs. See [schedule research](../../Schedule/Integration%20Evidence.md) and [archive ownership](../../Schedule/Installer%20Merge.md).
