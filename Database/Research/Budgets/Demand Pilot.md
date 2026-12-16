# Franchise contract demand pilot

DemandPilot.fra is a separate copy of the verified opening DemandTest franchise. No roster, installed archive, executable, existing save, or installer is changed. Use the same Ravens ownership and cap settings for comparisons.

## Evidence

- Rodgers at 85 OVR: original Expects $3.81M/year on three years, $2.49M total bonus. Raising only SIDO by 50% raised annual base from approximately $2.98M to $4.47M with the bonus and the $14.01M one-year maximum unchanged.
- Raising only the global SLRI.SMAD from $14M to $30M left that quote alone but moved the ceiling to $30.01M. The next offseason showed $32.41M, consistent with 8% ceiling inflation. The tested floor moved from $1.30M to $1.31M, not 8%.
- Wagner accepted Expects ($5.50M/year, $4.02M bonus, three years) below the prefilled Wanted ($18.15M total, $4.41M bonus). The acceptance floor is unknown.
- Tanner McKee (70 OVR) had identical Expects in offseason free agency and preseason: $1.38M/year, $350K bonus, five years. Wanted changed from $7.21M/$0 to $7.59M/$400K as displayed club interest changed too. No phase-specific adjustment in the pilot.

## Scope and test gates

Only SADP.SIDO, SBID and SMAD in tiers 5–9 of QB, defensive end (both LE/RE), and MLB change. Outside linebackers share a separate group with coverage linebackers and remain unchanged. Existing minimums and the low tiers are unchanged to protect the injury-replacement market. This is a deliberately bounded curve: the signed annual roster medians are benchmarks, not the generated quote or a claim that contracts match one-for-one. Global offer ceiling is $65M, not an ask, and league cap is still $301.2M. The test does not establish unbounded long-term contract storage or whether the CPU can use the entire range. Before production verify seven-year total, annual charge and total-bonus width constraints under inflation.

1. Compare the prefilled and Expects quotes on Rodgers, Judon, and Wagner with DemandTest. No offers for this step. Check one low-band free agent or unchanged position if the result deviates. Compare base (annual total minus the annualized bonus), bonus and term separately.
2. Compare an opening extension and a Year 2 offseason re-sign. Keep enough future cap room for accepted deals; use separate saves for outcomes. Do not confuse a cap rejection with a salary-band problem.
3. Sim a matched control and pilot through two offseasons and compare new veteran annual pay, bonuses, depth and cap compliance. Expect appropriately higher premium QB/DE deals, lower MLB anchors at a comparable tier, and unchanged low bands. Investigate unfilled required positions, premium players left unsigned in batches, new steady-state cap violations, or extreme annual/total/bonus fields before expanding to other positions.
4. Only consider a stage-specific demand change if the signed market demonstrates a timing problem; one unchanged McKee expectation is not a universal phase rule.

To reproduce: run [stage_demand_pilot.py](stage_demand_pilot.py) against the original DemandTest and a new output directory. Local/DemandPilot-2026 holds the receipt, exact pilot field changes and signed 2026 roster medians.

### Signed extension control: PostSign

The signed PostSign branch used the original $14M global offer ceiling, not the pilot. Lamar's 5-year contract with 2 remaining became 4 total / 4 remaining. His saved new base slots are $13.72M, $13.72M, $13.72M, and $13.71M, and the saved bonus slots are $7.25M each. The aggregate new-bonus field is zero; the entire $29M in annual bonus slots matches the unpaid old bonus. This confirms that stock extension transactions can replace the remaining salary schedule while retaining unpaid bonus, and shows why annual bonus slots and the aggregate field must be checked separately. The first cap hit moved from $48.67M to $20.97M and the team ledger fell by $45.60M including the separate releases of Vega Ioane ($5.15M) and Cam Jurgens ($12.75M). The baseline $720K cached-versus-active difference persisted. This branch does not validate the separate pilot's $99.20M preview. Do not use it as the CPU-market control. Contract term generation and append-versus-replace remain separate deferred work.

## First pilot rollover (PilotY2)

Read-only audit of the first Year 2 preseason (SHA-256 0ad15af697c1519b38e2d4c75dd738b79a6e72ee71d612a1c18d1839127860f3). The $325.30M cap and $70.20M global offer ceiling both grew by 8%. All 32 team payrolls matched current player charges plus current penalties, all were under cap, and the smallest headroom was Chicago at $4.83M. Every active contract's PCSA matched the current slot. The save has 533 veteran contracts with all years remaining, including 17 QB, 41 DE and 22 MLB. This is a snapshot, not a matched-control causal comparison.

Release blocker: Green Bay's four-year Jordan Love contract has PTSA/PVTS $253.00M and PVSB $82.52M, but PSBO is $0.60M, exactly the new bonus modulo the 13-bit field range ($81.92M). The four PSB slots instead carry $120.02M total, including $37.50M of unpaid bonus. Salary plus bonus annual charges are $57.55M, $65.82M, $76.57M and $90.56M. The team ledger therefore passes even though the summary bonus wraps. Validate lower demand bonus anchors against a matched sim before widening. If lower anchors cannot keep new bonuses representable, do not ship them. Existing-stock term replacement is tracked separately.

## Lower QB bonus retest (BonusY2)

DemandBonus2 differs from DemandPilot only in upper QB SADP.SBID: tier 7 $5M to $4M, tier 8 $8M to $5M, and tier 9 $12M to $7M. At rollover the reduced anchors are present in the save. BonusY2 SHA-256 92f03b6926df0ca331c7d67ae0ad90dbf2808b82c6dd4200af274da1bc5a2e73. Green Bay signed the same Jordan Love deal with identical PTSA, PVSB, wrapped PSBO, and annual slots. Across the active league, all current salary slots reconcile, all teams are under cap, and no additional new total-bonus wrap was found. There were 528 veteran contracts with all years remaining. Lowering these anchors alone is not a fix.

The earlier DemandFA capture (stock market bands, $30M opening offer ceiling grown to $32.40M) shows the same player already re-signed for four years and $129.60M with $51.84M in both PVSB and PSBO. This supports a separate test of CPU tenure, contract value and global offer ceiling; it does not isolate any of them because both bands and ceiling differ. Do not widen the pilot or change the live game until the CPU bonus calculation and native save-field handling are understood.

## Isolated offer ceiling test

DemandCeil45 is a verified copy of DemandBonus2 with only SLRI.SMAD reduced from $65M to $45M (SHA-256 74e64f0b8516c1e0decf8432a9ca50ac880b216d99805285d744ca65193d8100). No contract, demand band or cap is changed. Compare the Year 2 preseason save Ceil45Y2 with BonusY2.

Working fit for one unchanged-term CPU renewal path: roughly 115% of prior total salary, limited by global offer ceiling times years; roughly 110% of prior per-year signing bonus times new term, limited to 40% of total. Across the chosen same-club unchanged-term examples (Love, Higgins, Lamb, Terrell, St. Brown, Brown, Williams and Barmore), the bonus fit is exact where the CPU used this near-115% path. Total fit is within per-year/ceiling rounding. Other renegotiation paths exist; this is not a universal formula. Love's original $220M total and $18.75M/year bonus produce the observed $253M total and $82.52M new bonus at the higher ceiling. At the $32.40M Year 2 ceiling in DemandFA, he hit $129.60M total and $51.84M bonus (40%). The controlled $45M opening ceiling predicts a Year 2 four-year deal around $194.40M and bonus around $77.76M. A shorter test at one season cannot establish long-run storage safety, since the ceiling grows 8%.

### Ceiling-only result (Ceil45Y2)

The Year 2 save (SHA-256 c37fe723f3b74739097e8f691cd61ad58e5e51c962b650dce51ea0d0504ac6f3) produced the exact forecast for Love: four years, $194.40M total and $77.76M new signing bonus in both PSBO and PVSB. The annual bonus slots carry the $37.50M remaining old bonus separately in the combined schedule. No matching narrow-field wraps among 535 new veteran deals, and all 32 payrolls reconcile to current player charges plus current penalties under $325.30M; lowest headroom was Buffalo at $7.17M. This is a valid diagnostic and a short-term workaround, not a shipping rule. The offer ceiling cut $58.60M from this one deal and will itself grow at rollover. Prefer a separately tested permanent storage/accounting fix, with signing, reload, rollover, cut and trade cases. Do not widen a field or change the live build based only on this test.

For the field-width and raw layout experiments, see [Signing bonus binary research](../../../Franchise/Budgets/Binary%20Research/README.md).
