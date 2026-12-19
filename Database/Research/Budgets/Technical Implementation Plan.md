# 2026 franchise finance implementation plan

> Historical 8% design and implementation evidence. For the shipped 8% build, current 6% installer stage, and remaining tests, see the [finance guide](../../../Franchise/Budgets/README.md). Do not use these prototype steps to stage a release.

**[Finance 2026 test catalog and Dots staging instructions](STAGING.md)** - Offline checks passed. In-game verification pending.

**Approved annual policy** — Set both SCIP and SLIP to 8% across the 30-season schedule. The [negotiation audit](Negotiations.md) and [controlled rollover](SLIP%20Test.md) document which values move together.

This is an engineering plan. The installed game, saves and installer remain unchanged. The first milestone is a disposable build that proves how the game handles larger values. The release target is a playable 30-season franchise starting in 2026.

## Design decisions

- Start the 2026 cap at $301,200,000. Use one configurable 8% compound rate for cap growth and new salary demands. Season index zero represents 2026. There are 29 increases through 2055. Test the final transition separately.
- Preserve the native $50,000 owner accounting unit and the $10,000 player contract unit. Apply a one-time CPI factor of 336.040 / 197.6 to selected fixed owner amounts. Keep the most precise ratio until final rounding. Keep native shared revenue and TV eligibility logic for the initial build.
- Seed 2026 minimums and tenders from [global targets](../../../Franchise/Budgets/GlobalTargets.csv). Use annual 8% growth for player demand bands, bonus parameters, coach demand bands, minimums and RFA tenders. Preserve scheduled installments on existing deals. Defer individual player and coach pay edits and roster balancing. Preserve native tag calculations and fullback handling unless testing shows a failure.
- Target new franchises. No conversion of existing saves. A runtime solution must identify compatible saves before changing behavior. If a proposed fix needs a new save format or changes the approved growth curve, present the measured tradeoff before adopting it.

## 1. Establish the baseline and build contract

Use the [inventory](../../../Franchise/Budgets/Inventory/README.md), [accounting evidence](OwnerAccounting.md), [policy and sources](2026%20Plan.md) and [shared archive ownership](../../../Franchise/Schedule/Installer%20Merge.md). From this folder rerun the existing read-only checks against the original research inputs before generating candidates.

```powershell
python inventory.py
python check_owner.py
python rollover.py ../../../MaddenNext27/Saves/Saved/SalaryTest.fra ../../../MaddenNext27/Saves/Saved/SalaryTest2.fra
```

Keep a stock Patch 6 control, a Schedule plus Roster control and a finance candidate. Make changes only to disposable copies. Pin approved SHA-256 inputs for each stage, archive member layout, field types, widths, record counts and expected prior values. Research save hashes are evidence only. Use synthetic fixtures for committed tests.

Build a separate finance transformation under Franchise/Budgets, provisionally named finance-2026, as a Core contribution to the existing franchise-2026 file owner. Proposed artifacts are a versioned configuration, a dry-run planner, an offline builder, an independent reader/verifier and regression tests. Keep generated binaries, raw extracts, receipts and test saves under ignored Local storage. Use a fresh directory per run.

Every change must have a unique source, member, table, row key, field, unit, old value, rule and destination value. Include rounding error and remaining storage headroom in a CSV report. Reject unknown hashes, duplicate or missing keys, unsupported widths, out-of-range values, stale rows and repeated inflation. Rebuild checksums and read back all changed tables with Rosters/db_reader.py. Compare untouched data and archive members byte for byte except documented checksums and container metadata. Build twice from the same inputs and require identical output hashes.

## 2. Test storage and arithmetic first

[CapProjection.csv](../../../Franchise/Budgets/CapProjection.csv) uses 301200000 × 1.08 raised to the number of completed seasons. It rounds the displayed cap to the nearest dollar and floors the unrounded cap divided by 50000 for projected shared units. Negative headroom means a format risk. The projection is independent of the engine’s intermediate rounding.

|Season|Projected cap|Shared units|Concern|
|---|---:|---:|---|
|2026|$301,200,000|6,024|Verify new-franchise initialization|
|2048|$1,637,485,972|32,749|Only 18 units remain for other receipts if annual totals share this encoding|
|2049|$1,768,484,850|35,369|Shared revenue alone exceeds 15 bits|
|2052|$2,227,781,587|44,555|First projected cap above signed 32-bit dollars|
|2055|$2,806,363,199|56,127|Within unsigned 32-bit dollars|

**The earliest failure may be annual income or expense totals.** OWMI.OWRI and OTIS.OWIS/OWES each have 15 bits. At $50,000 each, 32,767 units represent $1,638,350,000. If shared revenue and local receipts are combined, annual income runs out of room before shared revenue does. Also check accumulated cash and one-off stadium charges. The raw 32-bit SLRI.SCAD field does not establish signedness in runtime arithmetic. Test both dollars and intermediate products.

|Probe|Inputs|Pass condition|
|---|---|---|
|Baseline and scale|Stock, $301.2M, $500M, $1B, $1.5B, $2B, $2.5B, $3B|Create, display, transact, save, reload and advance without losing value|
|Owner boundary|32,766, 32,767 and 32,768 requested units, then combine smaller shares with local revenue|Observe pre-write calculation and posted totals. Never force an invalid value into a packed field|
|Signed boundary|$2,147,483,646, $2,147,483,647 and $2,147,483,648, plus a rollover crossing the boundary|Positive, correctly ordered values and consistent cap room|
|Contract pressure|Synthetic offers around PSBO 8,191, PCSA 16,383 and PTSA 65,535 units|No silent truncation, corrupted neighboring bits or impossible CPU offers|
|Long run|Projected 2047–2055 checkpoints plus full simulation|Correct history, cash, AI spending and next-season initialization|

Use isolated cap-only and representative payroll cases. An elevated cap with unchanged 2005 payroll can mask expense failures and exaggerate profit. For each probe record the requested and actual amount at creation, opening week, after the Pro Bowl, after owner transactions, after preseason initialization and after reload. Compare the same season’s receipts with its outgoing cap. Capture UI and raw values separately. Report rejection, saturation, wraparound, display-only error and crash separately. Do not treat a successful write as a passed simulation.

## 3. Select the smallest proven remedy

1. Keep native behavior wherever the boundary tests pass. An unsigned SCAD path alone cannot solve the 15-bit owner limits.
2. For intermediate arithmetic failures, prototype widened calculations with explicit checked conversions in a dedicated Gameplay.dll rule. Require supported executable hash, expected bytes, complete coverage of affected reads and writes and a clean fallback on mismatch. Register via Gameplay/Runtime/ModuleRegistry.cpp. Keep stock behavior intact when disabled.
3. If persisted totals overflow, compare a fixed, versioned owner storage scale for new franchises with an extended ledger. For a scale change, derive the minimum unit from peak gross receipts, expenses and safety margin. Verify display, rounding, yearly history, affordability, AI, shared revenue and every conversion. Recalculate owner record units from original dollar targets to avoid applying CPI twice. For an extended ledger, prove save identity, copy, rename, reload and recovery before selecting it. Avoid widening packed columns in place.
4. If neither approach passes, calculate a safe maximum cap from the tightest proven limit after reserving local revenue and expense headroom. Model a coordinated late-career slowdown or ceiling for cap and compensation. Document the first affected season and request a decision before changing 8%. Keep unsafe builds out of the installer.

## 4. Implement league rules

[Slip8Y2](SLIP%20Test.md) isolated 8% salary growth while cap growth remained 18%. The combined 8% build still needs validation. Run native inflation once. Keep shared revenue tied to the outgoing cap and fixed owner prices on their separate one-time CPI policy.

The [paired UFA test](Cap%20Test.md) found 840 identical opening packages at two different caps. Test SADP independently with a single position group before setting league-wide demand growth. Keep owner CPI separate.

- Probe DB_TEMPLATES.dat members 3 and 6 separately with distinct small changes to SLRI.SCAD, SAYP and RFA fields. Confirm which source initializes each screen and which values regenerate. Then synchronize applicable copies.
- In DB_TEMPLATES.dat member 9, require exactly one SAYR row per SEYR from 0 through 29. Set SCIP and SLIP to integer 8 on every row. Reject a missing, duplicate or mismatched rate in the candidate. Read back all 60 values. Retain the stock [inflation table](../../../Franchise/Budgets/Inflation.csv) for comparison.
- Map all 19 SAYP.PYRP rows to the 2026 credited-season bands. Treat 2027–2030 CSV minimums as historical policy references only. Apply no yearly CBA override. Preserve exact dollar targets until a contract field requires rounding. Round an unrepresentable floor upward at the offer boundary.
- Verify 2027 and 2028 caps of $325,296,000 and $351,319,680 and rookie floors of $955,800 and $1,032,264 before contract rounding. Record any engine rounding differences. Check every SADP, SACP, SAYP and RFA amount against its prior value times 1.08, excluding derived tag benchmarks and fixed increments. Compare matched opening asks, signed installments and demand-to-cap ratios over time. Investigate drift before release.
- Verify RFA1–4 by compensation rights. Treat tag figures as reference checks. Verify SADP.SFAT recalculation, the prior-pay rule and whether SMAD restricts tags. Exercise zero through five rostered fullbacks in synthetic tests. Preserve normal logic when it works.
- Reconcile room using TMSA including TCP0 exactly once. Verify a no-bonus release, known unamortized bonus, trade and next-year TCP1 transfer. Check the separate owner salary expense anomaly with an unpenalized control. Do not rewrite player or staff records in the finance build.

## 5. Apply one-time owner adjustments

For verified fixed amounts multiply the original units by the CPI ratio and round once to the nearest representable unit, with ties away from zero. Preserve zero, signs and sentinel values. Decode signed STUM before scaling. Exclude derived totals, percentages, eligibility thresholds, IDs, term lengths, capacities and multipliers.

|Source|Action and verification|
|---|---|
|StreamedData.db OSUI and OWSM|Scale STUC, annual STUM and base OWEM. Nine upgrade screen quotes confirm $50k per unit. Check a cost increase and a savings upgrade. The affordability preview deducts purchase plus first annual cost. Verify the actual posting separately.|
|StreamedData.db OTVI|Scale annual OTVI only. Keep OTVM and OWTY. Verify the preseason announcement and year-end receipt. 84 units should become 143 ($7.15M).|
|DB_TEMPLATES member 3 OTGO, DB_TEAMS OTGO, StreamedData OWSP and OWCP|Test source precedence, then update consistent starting values across 704 prices. Join by TOID, SGID or CYID as documented. Check direct dollar parking prices separately from luxury-box multipliers. Preserve unavailable categories.|
|OSSI, OWTS, OCRS, ORPI, OADI and related tables|Verify a quoted and posted amount for naming rights, sponsorships, construction, relocation and advertising before enabling each field. Report unresolved categories explicitly. Preserve financing shares and demand bands.|
|OWMI and OWII|Leave native conversion and shared calculation untouched in the first build. Expect 6,024 shared units for the 2026 season. Investigate deviations before enabling any override.|

Acceptance examples include medical facility 272 purchase units and 68 annual units, massage seats 510 and 102, and Baltimore base maintenance 1,054. Check that an upgrade's first annual charge is counted once. Measure eight versus nine home dates, bye, Week 18 and postseason separately. Verify that displayed owner cash equals prior finalized balances plus current net income.

## 6. Integrate and release only after verification

Compose changes before final payload hashing in the [installer candidate workflow](../../../Franchise/Schedule/Installer%20Merge.md). Keep a single writer for each shared archive. Protect controller member 4, schedule seeds and capacities, roster records, optional fullback rules, draft distributions, 704 OTIW slots and the 22-row OWFW expansion. Record original, intermediate and final hashes and bump versioned manifest behavior as needed.

Run unit and negative tests, installer suite and dry runs for Vanilla Portable, Core Only, Full and applicable Custom selections. Require failure for duplicate writers, unexpected assets, missing dependencies and incorrect baseline hashes. Verify a fresh disposable install, startup, a representative game, CPU simulation and an offseason. Simulate the complete 30-year run and retain annual summaries for all clubs with detailed checkpoints at seasons 1, 2, 3, 5, 10, 20 and 22–30. Compare native controls and finance builds. Keep final profitability tuning separate until modern contracts exist.

Deliver the change report, source hashes, test results, known approximations, first failing boundary and selected remedy. Any unexplained financial wrap, missing history, double charge or broken save blocks promotion. Roll back by discarding disposable outputs and rebuilding the verified baseline. Keep test saves isolated. Follow the existing approval-only release workflow.
