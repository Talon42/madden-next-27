# Owner cash, income, prices and costs

## What was investigated
Matched 2026/2027 Baltimore post-Pro Bowl saves measured cash, annual and weekly receipts, shared revenue and TV. This is a separate ledger from cap room; extra ticket sales do not create cap space. Player payroll can feed expense accounting, so the ledgers are related but not interchangeable.

## Baltimore reconciliation
|Line|2026 units|2027 units|2026 dollars|2027 dollars|
|---|---:|---:|---:|---:|
|Tickets|732|953|$36.60M|$47.65M|
|Concessions|101|135|$5.05M|$6.75M|
|Parking|95|127|$4.75M|$6.35M|
|Merchandise|79|106|$3.95M|$5.30M|
|NFL shared|1610|1899|$80.50M|$94.95M|
|Local TV|0|84|$0|$4.20M|
|Total|2617|3304|$130.85M|$165.20M|

Owner units were $50,000 here. OTIW covers eight vs nine paid home dates; OWTI.OWEM stayed 620 ($31M maintenance). OWTI.OWIV 84 and OWTY 3 match $4.20M/year local TV for three years; a separate save had 104 units, not a correction to this pair. Five parking prices match the Year 2 screen directly in dollars. Zero ad spend does not prove ad conversion.

OWMI.OWRI follows the outgoing season cap rounded down to $50K units (e.g. $94,989,992 -> $94.95M); SLRI.SCAD already holds the following cap at these checkpoints. Consequently never multiply the following cap into the prior year's shared-income reconciliation. OWII.OINM/OEXM were 50,000. OWLI/OWOI approximately 0.01/1.01 in the second save are leads, not a proven independent inflation policy.

Cash: displayed Year 1 expenses $114.45M, net $16.40M. The completed Year 1 OTIS row later recorded income 2,617 ($130.85M), expense 2,373 ($118.65M), net $12.20M. Add current $25.30M net to get $37.50M cash. The intervening expense cause is unknown. Year 2 player expense $103.35M matches truncating (TMSA 9296 + TCP0 1041) / 5 in owner units even though TMSA already includes TCP0. This is a possible double-count in that path, not proven universal; isolate a second penalized club.

## Owner data keys and price policy
- OWGP defines 22 categories; OTGO 704 prices keyed by team/category; OTAD has 128 team ads and OADI four definitions. OTIW weekly OWIT/OWIC/OWIM/OWIP are ticket/concession/merchandise/parking receipts, OWFA/OWFS attendance/support, OWEA weekly expenses. OTIS records annual history; OWTI team financials and OWTS sponsorships are distinct.
- StreamedData.db OWSP.OWGA matches seating by stadium and item. OWCP.OWGA matches city and item on other prices. OSUI.STUC/STUM give upgrade price and signed maintenance change. Check TGID/venue/city before joining; not all owner menu values use owner-ledger or player-money units.
- Selected fixed prices were modernized once, not indexed to recurring cap/demand growth. Historical CPI-U values 197.6 (Nov 2005) and 336.040 (Nov 2026), ratio 1.700607 (about +70.06%). Examples at $50K/unit: 84 -> 143 units ($4.20M -> $7.15M), and 620 -> 1054 ($31M -> $52.70M) when this factor is applied. Medical Facility changed $8M -> $13.6M and its upkeep $2M -> $3.4M. Check canonical editable tables for exact implemented rows; do not replay the old 8% financial generator.
- Do not infer every expense or price scaled correctly from the 30-year ledger totals alone. Full ad/upgrade affordability, expense components, annual staff totals and the unexplained historical history adjustment are still open. Long Franchise Audit.md covers the independent width, signed-division and formatter changes.

## Evidence and repeatability
Field inventory and source checks: Franchise/Budgets/Research/Field Inventory. The matched values here remain as evidence; exact old saves were not kept as project dependencies. Recreate by inspecting actual save checkpoints with current read-only finance tools: compare the same club before and after Pro Bowl and first preseason/TV posting; verify each native field and liability separately. A one-click controlled price change helps determine menu units. Use owner cash and cap space as two separate metrics.
