# CITY population and relocation fields

Edit the native TEMPLATES.CITY.csv in Database. It maps to CITY in member 5 of data0/DB_TEMPLATES.dat. There are 102 rows; this audit used the original CITY groupings, not modern federal region boundaries.

## Population (CPOP)

See [the row-by-row sources](city-population-audit.csv). The previously refreshed 31 active venue records (32 teams) keep their existing 2025 market populations. The other 68 verified rows were updated. U.S. relocation entries use 2025 Census city counts, following the original city-level scope; Canadian entries retain the metro scope using 2025 Statistics Canada census metropolitan area estimates. Honolulu uses the urban CDP, Manhattan uses New York County, San Juan uses its municipio, and the Mexico City 2025 estimate covers residents in private dwellings. European entries use local jurisdiction counts. Dodge City (Texas), Giza, and Shadow Gate retain their special-venue values; don't substitute a different city, a whole governorate, or a fictional population.

Use city_population.py with the Census sub-est2025.csv and Statistics Canada table 17-10-0148 CSV ZIP. Run without --apply first; --apply creates a CSV backup and changes only CPOP.

## Region (CREG)

| Code | Rows | Observed native grouping |
| --- | ---: | --- |
| 0 | 8 | Overseas/special; Europe, Giza, Shadow Gate |
| 1 | 19 | Southwest, Southern California, Hawaii, Mexico City |
| 2 | 25 | South/Southeast, Maryland/D.C., Puerto Rico |
| 3 | 19 | Northeast and eastern Canada |
| 4 | 15 | Northwest/western, Northern California, Alaska, western Canada, Dakotas, Wyoming |
| 5 | 16 | Midwest, including Colorado |

Grouping names are descriptive except for the confirmed Midwest UI wording. No obvious bad assignment against native examples. Southern and Northern California take different native codes. Don't use U.S. Census regions to reassign these. No CREG cells changed.

## Time zone (CTIZ)

North American codes: 0 Pacific, 1 Mountain, 2 Central, 3 Eastern. The schedule reads the stored value from TEAM.SGID to STAD.CYID to CITY.CTIZ; it does not compute a time zone from coordinates in that lookup. El Paso (CYID 126) is the one clear continental mismatch: stored 2, geographically Mountain 1. Glendale is Mountain standard; the code alone does not prove daylight-saving behavior. Honolulu and Anchorage use 0, San Juan uses 3; these are stock fallbacks, not literal local times. Six European cities use 2. The special Giza and Shadow Gate rows use 3, not 2. No CTIZ cells changed in this audit.

## Demand, Owner Mode, and TV

- CTMD: strong evidence this is relocation demand, not a percentage of residents. Earlier offers matched the StreamedData ORPI demand bands CTDI–CTDX and the active CITY.OWRC/OWRY pair. EndSeason has no offers, despite scores of 99 for Houston and Los Angeles, so high demand alone can't trigger one. The UI shows a Desire for an NFL Team bar; its numeric scaling isn't verified.
- CYOM: leave the 11 zeroes in place (five special venues and six European cities). This fits an Owner Mode gate, but the actual gate has not been isolated.
- CYTV: not the saved payout. Pittsburgh CITY.CYTV stays 19 across both saves, while only EndSeason2 has the Pittsburgh signed-TV record, OWTI.OWIV=150 / OWTY=3. Compare the displayed amount and whether it is annual or total to infer OWIV's scale. CYTV still needs its own controlled comparison; do not apply the payroll multiplier. All CITY rows were identical between the two saves.

## Team renames and relocation links

Compared the pre-modernization backup with the main test build. All 32 clubs retain their original TEAM.CYID and TEAM.SGID to STAD.CYID references. Raiders: TGID 23, SGID 22, CYID 21 (Oakland became Paradise, Nevada). Rams: TGID 24, SGID 23, CYID 22 (St. Louis became Inglewood, California). CITY/OWCI links resolve, the ordered 102 CITY IDs are identical, and the CITY CTMD, CYOM, OWRC, OWRY, and OROT fields and StreamedData ORPI table are unchanged. This was not just display text: we changed the geography and demographics on the same rows. Legacy target rows 86 (Las Vegas, demand 89) and 58 (Los Angeles, demand 99) remain separate from home rows 21 and 22. Whether the game filters those nearby target rows through city ID, name, or location is a separate Owner Mode gameplay test; the file comparison does not confirm that filter.


### Steelers local TV payout

EndSeason2 stores OWTI.OWIV=150 and OWTI.OWTY=3. The [owner accounting comparison](../Budgets/OwnerAccounting.md) matched Baltimore's 84 units to a $4.20M annual award, i.e. $50,000 per unit. The same scale implies $7.50M annually for three years in Pittsburgh ($22.50M if flat), inferred from the ledger rather than independently read from Pittsburgh's screen. CITY.CYTV stayed 19 before and after signing; its units and role are not established by this award.

## Native time zone, relocation, and TV checks

**Time zones.** Glendale (CYID 6), the only Arizona row, already used Mountain (CTIZ 1). Corrected El Paso (CYID 126) from 2 to 1 in the canonical CITY CSV and main test install; no other fields changed. Existing saves retain their stored value. See the [U.S. time-zone boundary](https://www.govinfo.gov/content/pkg/CFR-2024-title49-vol1/xhtml/CFR-2024-title49-vol1-part71.html). CTIZ does not itself encode daylight-saving rules.

**CYTV is temperature variability in the traced engine path.** At RVA 0x340E0 the CITY lookup reads CYAS, CYAJ and CYTV. It calculates half = floor(CYTV/2), subtracts half from the season-interpolated anchor, then adds two integer RNG draws of 0 through half before later adjustments. This produces a symmetric spread around the anchor; Pittsburgh's 19 gives half 9. Other located CYTV references copy/update CITY values, not offers. This does not prove the absence of other uses.

**TV offers are separate.** At 0x316AA1-0x316BB6 the offseason TV code reads TEAM.TPSW (previous-season wins), selects the highest OTVI.OTVM threshold at or below it, filters by a minimum offer and picks a catalog row. It reads the catalog term and offer and writes OWTI.OWIV and OWTI.OWTY for the team. The $50,000-per-owner-ledger-unit decode applies there. No CITY or CYTV lookup occurs in this offer generation path.

**Relocation demand ranks eligible destinations, not chances.** Native 0x31B440 copies CITY rows with CYOM=1 into a candidate table, joins TEAM.SGID -> STAD.CYID, and removes matching occupied CITY IDs, with additional relocation filters. Native 0x31B6A3 sorts by CTMD descending; 0x31B0E4 and 0x31B323 use CTMD bands in ORCA/ORPI. EndSeason showed home rows 21 and 22 occupied; destination rows 86 Las Vegas (89 demand) and 58 Los Angeles (99 demand) have no team using those exact IDs. They can pass the occupied-city filter despite sharing the markets. Other offer checks remain; no live offer was observed. No relocation or TV values changed.

## Where population affects franchise play

Static comparison of the local Patch 6 executable's embedded database queries and the existing decoded code snapshot. This was read-only with respect to game tables, saves, and installer.

- **Signing interest:** At RVA 0x33563C the CITY.CPOP result is stored in the per-team cache at offset +4. Callback 0x336480 reads it; its dispatch table is used by the PSFA/SIFA signing-interest path at 0x337421 and 0x33766A. The raw market factor is 60 through 500,000, 80 above 500,000 and below 3,000,000, and 100 at 3,000,000 or more. This is one weighted input, not an acceptance probability or a payout. Both Inglewood home rows (12,844,441) score 100; Green Bay (336,756, versus disc stock 102,313) remains 60. Disc stock Chicago 2,896,016 moves from 80 to 100 with the metro value. A separate player-icon/stat-selection path also turns population into a flag at 500,000 (0x36628A–0x3662DE), not a cash amount.
- **Ads:** The traced weekly advertising ledger writer (0x314E2B–0x314ED2) reads the four team advertising allocations from OTAD.OWAP keyed by OWAT and sums them into OTIW.OWEA. No CPOP read in this debit. This is not a test of ad effectiveness or fan response.
- **Attendance:** The traced OTIW.OWFA writer at 0x30E9D7–0x30EA06 works from attendance/support calculations, including team fan inputs and stadium rating on the surrounding path (0x30E85F–0x30E9B8). No direct CPOP calculation was found in that path. The identified CITY queries for CPOP are the Owner UI fetches and the two cached uses above; the query sweep does not rule out indirect inputs or a different path. Local TV's OTVI thresholds were already traced to previous-season wins and not CPOP.
- **Suggested validation before release:** Clone a Week 1 finance test save twice and vary only the same LA team's CPOP (3,000,000 versus 12,844,441). Keep stadium, prices, advertising, schedule, and team inputs fixed. Compare home dates, attendance, ticket/parking/concessions/merchandise, ad spend, fan support, and total owner revenue. If the results differ, repeat with 500,000 to distinguish a threshold from a scaling effect. The current trace gives no basis for a blanket population cap.
