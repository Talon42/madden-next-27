# Franchise finance research index

**Current built installer 1.2.6.0:** $301.2M opening cap, $90M offer ceiling, 6% cap and salary growth across all 30 SAYR rows and 170 native SADP rows in both template members. The wide-finance guard protects ten table bodies. Offline verification passed and the stage matches the test build; live checks are pending. The previous 1.2.5.0 used the older 8% configuration and narrower offer ceiling.

The [finance guide](../../../Franchise/Budgets/README.md) is the source for release status, supported staging, and open questions. This folder retains evidence by topic; test plans below are not current installer instructions.

| Evidence | Start here |
| --- | --- |
| Native ledger, owner charges and source fields | [Owner accounting](OwnerAccounting.md), [field inventory](../../../Franchise/Budgets/Inventory/README.md) |
| Opening contracts, cap and rollover | [Opening roster sweep](Stock%20Roster%20Cap.md), [cap reconciliation](League%20Cap%20Reconciliation.md), [Year 2](Year2.md), [salary growth isolation](SLIP%20Test.md) |
| Storage boundaries and career results | [Boundary test history](Long%20Franchise%20Audit.md), [wide vs. baseline career audit](../../../Franchise/Budgets/Research/30-Year%20Audit/2026-12-18%20Wide%20vs%20Baseline%20Follow-up.md) |
| How native offers work and current trials | [Negotiations](Negotiations.md), [Veteran Balance V1](../../../Franchise/Budgets/Veteran%20Balance%20V1.md) |
| Original work orders (historical) | [2026 plan](2026%20Plan.md), [8% technical plan](Technical%20Implementation%20Plan.md), [opening contract import plan](Player%20Salary%20Implementation%20Plan.md), [prototype catalog](STAGING.md) |

## Historical opening control

**Year 1 has two financial systems.** SalaryTest.fra starts the 2026 regular season with an $80.50M league cap, penalties enabled and Owner Mode active. Ticket sales and other owner income have separate records. No evidence here shows extra sales raising an individual club’s cap.

## Opening payroll

Across 32 teams with 55 players each, the current charge matches annual base plus annual bonus for every player. Using $10,000 per contract unit, average payroll is $62.34M. All current penalties are zero. There are 460 contracts entering their final year.

|Team|Contract charges|Room before penalties|
|---|---:|---:|
|San Francisco|$81.00M|−$0.50M|
|Seattle|$79.42M|$1.08M|
|Baltimore|$76.18M|$4.32M|
|Miami|$38.65M|$41.85M|

**Historical reconciliation flag.** TEAM.TMSA disagrees with current player charges for all 32 teams. San Francisco stores 4399 against 8100 in summed PLAY.PCSA. This historical accounting gap alone does not establish an enforced deficit; see the linked cap reconciliation. Baltimore has 1041 raw units in next year's penalty field and $79.15M already scheduled.

## Annual growth

The installed DB_TEMPLATES.dat member 9 contains 30 SAYR rows. The first six cap entries are 18, 18, 16, 10, 8 and 4. Minimum increases start at 0, 1, 1, 1, 3 and 4. A separate Year 2 PC example has a $94,989,992 cap, consistent with 18% growth. Both opening entries are 18, so the exact row timing needs a rollover test. The 2026 calendar still starts at season index zero.

The preceding payroll and growth figures are historical controls, not shipped settings. Use the [finance guide](../../../Franchise/Budgets/README.md) for the current release state; see [Cap Test](Cap%20Test.md) and [SLIP Test](SLIP%20Test.md) for the controlled comparisons.

## Can Madden store 2026 dollars?

The [NFL announced a $301.2M 2026 cap](https://www.nfl.com/news/nfl-announces-2026-salary-cap-set-at-301-2-million-per-team). That fits the 32-bit SCAD field. The bigger constraint is individual contracts. At $10,000 per unit the unsigned field widths in SalaryTest imply these upper bounds. Menus and calculations may impose lower limits.

|PLAY field|Bits|Maximum|
|---|---:|---:|
|PTSA total including bonus|16|$655.35M|
|PSBO total signing bonus|13|$81.91M|
|PCSA current charge and PSA0 first base|14 each|$163.83M each|
|PSB0 first bonus installment|13|$81.91M|

A mechanical 3.742× increase already breaks two bonus records. Josh Allen and Lamar Jackson each have a translated $35M bonus that would become about $130.96M. These are test inputs, not real contract estimates. Reject overflow before writing. Splitting a bonus across seasons still leaves the total field. Moving excess bonus to base pay changes release penalties.

**Decide the scale after testing the economy.** Compare a native control, a cap-only change, and a coordinated change to pay bands, minimums, tenders, contracts and owner revenue. Test the largest offer, save and reload, release the player, then check next year's penalty. If literal dollars fail, a common conversion factor can preserve cap shares. A display conversion would need separate validation across all financial screens.

Track CPU signings, rookies, unsigned starters, average room, owner net income and failed transactions through at least three rollovers. Hold the translated roster constant while isolating each rule. Defer individual salary corrections until the scale is chosen.

## Where the controls live

Evidence comes from MaddenNext27/Saves/Saved/SalaryTest.fra, the installed data0/DB_TEMPLATES.dat and the local AMP source under Rosters/Local/amp/MaddenEditor/Core/Record. AMP names from GameOptionRecord, SalaryCapRecord, SalaryCapIncrease, TeamRecord, Income and LeagueRevenue are leads for the PC engine. The audit confirms field values and arithmetic. It cannot prove which values the executable recalculates or enforces.

### Player market

- GOPT.OFSC, OSCP and OOWN are all 1. Compare separate new franchises with cap, penalties or ownership toggled independently where available. Disabling enforcement may leave accounting active.
- SLRI.SCAD holds dollars. SLRI.SMAD is the $14M maximum demand parameter. SAMU is a $10,000 step. SIIP and SAIP both read 2. Do not infer flat 2% growth. RFA1–4 hold $450k, $620k, $1.37M and $1.82M.
- SAYP.SMID by PYRP starts at $200k for 0, $300k for 1, $400k for 2, $450k for 3, $550k for 4–6, $650k for 7–9 and $750k for 10–18. Compare offers to players with different experience.
- SADP has 17 PDRP groups × 10 SRRI tiers. Inspect SMID, SIDO, SMAD and SBID for minimum, desired, maximum and bonus candidates. Group 0 tier 9 reads $6M, $9.6M, $14M and $3.84M. Change one tier and compare offers to a control group. SFAT changes between template and save. SACP has four COPS groups, likely staff pay, with maxima $10M, $5M, $5M and $3M. Check coach hiring separately.
- PLAY slot = PCON − PCYL. PCSA = PSA[slot] + PSB[slot]. Across 1,760 players PSBO equals summed bonus installments and PTSA equals summed base plus PSBO. Adding PSBO again double counts. Check PVTS, PVSB and PVCO after renegotiation before deciding whether duplicate fields need updates. Seven annual slots exist.
- TEAM.TCP0 and TCP1 are current and future penalty candidates. Future raw values are ARI 661, PHI 60, NYG 27, STL 330 and BAL 1041. Retain internal team IDs when interpreting legacy abbreviations. Test a cut and a trade separately with known remaining bonus. Compare both fields and cap room before, after, on reload and after rollover. Avoid assuming all players count or that TMSA is authoritative.

### Growth and ownership

[All 30 raw growth rows](../../../Franchise/Budgets/Inflation.csv) come from zero-based archive member 9. SAYR is absent from this save. SLRI, SAYP and SADP occur in members 3 and 6. Compare new and existing franchises to identify which copy feeds each screen. Member 5 supplies the project roster. Coordinate archive edits with Schedule and Rosters.

The separate AMP 05files/Miami05-pre1.fra has SEYR 1 versus 0 here. $80.5M × 1.18 = $94.99M, within $8 of that example. It is an independent save with unknown history. Test row 0 and row 1 independently using distinct small changes to SCIP and SLIP. Compare SCAD, SAYP, SADP, RFA and actual offers around the offseason. Observe whether year 30 clamps, wraps or ends before extrapolating. The schedule test ScheduleOTIWSB.fra still has SEYR 0 and $80.5M.

A [period console account](https://gamefaqs.gamespot.com/ps/920616-madden-nfl-2005/reviews/78151) describes pricing, advertising and attendance. Verify PC units with a one-click price change and paired saves.

- OWGP has 22 categories. OTGO has 704 team/category prices keyed by TGID and OWGT. OTAD has 128 team advertising rows and OADI four definitions. Compare OWGP in OTGO and OWAP in OTAD after individual changes.
- OTIW tracks weekly tickets OWIT, concessions OWIC, merchandise OWIM, parking OWIP, attendance OWFA and support OWFS. Compare OTIS season totals, OWTI team finances and OWTS sponsorships. Opening weekly amounts are zero. Cash balance location and the bonus affordability check remain open.
- OWMI.OWRI shared revenue reads 1610 here and 1899 in the comparison, consistent with 20% of each cap at the assumed scale. Test whether it follows SCAD or grows independently. OWLI and OWOI decode as 1.0 floats here. Member 9 OWII has OINM and OEXM 50000 and OWRP 83. Treat these as experimental leads only.
- Compare a home game, away game and bye. Check that week 18 posts once and postseason receipts stay separate. Compare payroll deductions across 17 games and 18 weeks. Track stadium spending, staff, advertising, sponsorship, shared receipts and cash before and after a bonus offer to distinguish liquidity from cap enforcement.

## Reproduce without writing game files

Run from Franchise/Budgets with Python 3. The audit uses Rosters/db_reader.py and validates database and selected table checksums.

```powershell
python audit_budget.py ../../../MaddenNext27/Saves/Saved/SalaryTest.fra
python audit_budget.py ../../../MaddenNext27/data0/DB_TEMPLATES.dat
```

[Opening team audit](SalaryTest.csv) reports estimated dollars separately from raw fields. Next contracts include only existing deals with another year. They exclude penalties, replacements, draft picks and extensions. Pass several saves together for comparison.

For experiments, use disposable copies and the project DB writer with checksum repair. Change one input, rebuild the archive with its other members preserved, read back the values and create a fresh franchise. For a save-only test change the corresponding .fra table on a duplicate and check persistence after reload. Restore by discarding the test copy. No installer payload or financial edits are included.

### Finance layout guard after roster changes (19 December)

Gameplay.log exposed both Owner Mode runtime patches reporting STOCK because the previous gate required the complete exact DB_TEMPLATES.dat hash, which was changed by roster edits and salary tuning even though the widened finance layouts were still intact. Reference FinanceReleaseCandidate, current installer staging and the installed test template were independently checked: all ten widened table bodies (eight contract tables plus OWMI and OTIS) matched byte-for-byte. The new runtime gate parses the TERF member directory and member 3 DB table extents, then checks SHA-256 of those ten bodies in fixed sorted order, excluding the preceding table's CRC and including each body's own CRC. It rejects altered/missing/duplicate tables, bad extents, narrow stock and byte mutations. This permits unrelated roster/schema or payload changes while preserving exact validated finance-table contents; intentional changes to those ten tables require explicit revalidation. The reference pinned digest is f02c3d2d5330ef14e2e6b0dfc3e3b78ed904e2144bc32e14c74d254e268349e2. FinanceTemplateGuardTests passed prior verified, staged and current archive positives, narrow negative, ten selected-table mutations, unrelated-byte mutation and malformed archive cases. No change to table values or runtime arithmetic by the guard; combined test DLL installed and included in built 1.2.6.0. Startup confirmation remains pending.
