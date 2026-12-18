# Opening player demand calibration trial

> **December 18 status:** The separate NFL benchmark and wide-vs-baseline audit are complete. This remains a historical trial, not approval to edit SADP or raise the ceiling. See [current demand evidence and pre-tuning checks](Negotiations.md#december-18-benchmark-targets-and-pre-tuning-decision).

## Current test

This trial changes player negotiation inputs, not existing contracts. In data0/DB_TEMPLATES.dat members 3 and 6, 63 of 170 SADP rows change SIDO (starting amount), SBID (bonus input), or SMAD (position/tier maximum). SLRI.SMAD changes from $14M to a $55M annual offer ceiling. The cap stays $301.2M; all 30 member 9 SAYR SCIP and SLIP values stay at 8. No low-tier rows, fullback/kicker/punter bands, minimum inputs, tenders, tag values, or Owner Mode changes are included. Verified archive members and unrelated table bytes match the normal baseline. These are calibration inputs, not a promise of generated offers or an assertion about exact OVR breakpoints.

Salary1 is the untouched control; DemandCalY1 is the same franchise with only those inputs changed. Both are Week 1 regular season. Start a fresh test franchise only if verifying template intake; existing saves retain their own settings. Compare one QB, one DE, and an inexpensive depth free agent without signing. Record Expects, Wanted, term, bonus, and selectable maximum separately. A cap or roster rejection is not evidence of a bad ask. Test demand levels before simming; the test still has normal contract widths.

Roster reference: about $47.2M QB and $22.3M DE median signed annual pay for 95–99 OVR, eight players in each group. Use benchmarks, not one-player outliers or a flat salary multiplier. The opening QB tier 9 starting amount is $39M and the DE tier 9 starting amount is $20M; neither is an in-game quote. The $55M ceiling is not a demand and is not approved for production.

## Cap and budget sign-off

Independent tests verified rollover to a $2.16B cap, $2,159.95M in shared revenue after the unsigned conversion and field-width fixes, $2,295.20M annual income and $1,640.60M annual expense in widened history, and $6.536B in Year 4 cash/assets with Year 3 unchanged. The $2.274B UFA test exercised the acceptance of a pre-queued deal, not the native submission of that extreme bid. See [Long Franchise Audit](Long%20Franchise%20Audit.md) for fixtures, exact evidence, and outstanding cases.

At 8% for 29 rollovers, a $55M opening ceiling permits about $3.59B nominally for seven years, above the $2.62143B expanded total trial field. Term-aware bounds or a wider validated path are required before that ceiling is allowed to reach late years. The accepted opening market must then run together with the cap, owner and contract fixes through 30 native seasons, with annual ledgers and targeted late-year transaction checks. Not staged for release.

## Reproduce

Run stage_opening_demand_calibration.py with the pinned normal archive, Salary1.fra and a fresh output directory. Local/DemandCalibration-20261217 under Franchise/Budgets contains the receipt, exact field diff, roster benchmarks and local copies. The trial archive is generated, not a second production source of truth.


## Matched Lamar Jackson quote check

In Year 1, 98 OVR Lamar showed $10.45M/year and $11.76M bonus under Expects in Salary1; DemandCalY1 showed $12.84M/year and the same $11.76M. Both quoted four years. Total Wanted moved from $56.00M to $215.64M ($14.00M to $53.91M annualized), and Bonus Wanted went from $22.40M to $70.20M. The old amount hits $14M times four; both SADP and the global offer ceiling changed, so this does not isolate the cause. The annual preview includes $29M prior bonus carry ($99.20M across four slots in the trial), distinct from the new bonus. Screens show the default four-year offer, not a one-year slider maximum, acceptance, or a signed deal. Next use ceiling-only and bands-only controls before changing top-end asks again.

## Isolated quote results

| Year 1 save | Expects salary/year | Expects bonus | Total Wanted | Bonus Wanted |
|---|---:|---:|---:|---:|
| Salary1 (control) | $10.45M | $11.76M | $56.00M | $22.40M |
| DemandCeilingOnly | $10.45M | $11.76M | $215.64M | $70.20M |
| DemandBandsOnly | $12.84M | $11.76M | $56.00M | $22.40M |
| DemandCalY1 (both) | $12.84M | $11.76M | $215.64M | $70.20M |

Four years and identical displayed interest across all four. For this extension the ceiling alone explains the higher prefilled Wanted, while the bands alone explain the higher Expects. Neither establishes the price Lamar accepts, CPU bidding, or an offseason free agent's response. Do not infer that the high ceiling fixes the economy or is safe through Year 30. Test a below-market, four-year offer on DemandCalY1 without overwriting the input save. A cap or roster rejection does not establish a negotiation floor.

## $55M ceiling: long-run bounds check

At 8% annual growth a $55M opening annual maximum is about $512.45M in Year 30 (29 rollovers). Seven years implies $3,587.15M total; a 40% bonus would be $1,434.86M. Both exceed the widened contract trial fields ($2,621.43M total; $1,310.71M new bonus). The seven-year total first exceeds the trial limit in Year 26, six years in Year 28. These are mathematical worst cases, not evidence that an AI team makes such offers.

An earlier independent limit is the $655.35M base-salary slot. Under the 30%-backloaded schedule observed in the controlled deals, a maximum seven-year deal with no new bonus would cross that slot in Year 25. At Year 30 it could put about $984.74M in its final base installment. This assumes the relevant offer path allows the ceiling, zero bonus, and that schedule shape; check with the native allocation path rather than assuming every deal backloads this way.

Do not try to protect the economy by lowering Year 1 asks across the board. Keep market tuning separate and add a term-aware limit based on the narrowest field along offer, queue, and save paths, validating actual annual slots with carried bonus and cap enforcement before committing. The expanded UFA fixture alone does not cover renewals, RFA, rookies, or all cap/owner arithmetic. No live edits in this check.

## Signed low-offer check

Native LamarLowOffer.fra (SHA-256 cdd5d95ec1fe7fb2a1e0ff2509345038beac0f839f2612d583825ce2e5cfaf79) stored Lamar's four-year $60M deal with $12M new bonus. He had two years remaining; the extension replaced the term with four, not six. It carried $29M old bonus ($41M total in the new bonus schedule) and kept the new bonus distinct in PSBO. Year 1 charge fell from $48.67M to $18.01M, a $30.66M difference. Baltimore's payroll fell from $297.20M to $245.33M: $30.66M from Lamar and $21.21M from releasing Nnamdi Madubuike. That release separately added $11.94M next-year dead money. The $720K opening cache-versus-active-payroll gap did not change. This verifies lowball acceptance and exact accounting for this deal, not the minimum accepted amount, CPU market, or 30-year safety. Raising Wanted alone does not prevent below-market human extensions. Compare actual accepted contracts in early CPU renewals and UFA before treating either displayed amount as an effective market floor.

## Matched CPU market test

MarketControlY1 and MarketTunedY1 have identical starting saves apart from 63 SADP rows. Both use the same $55M ceiling, $301.2M cap, 8% growth, rosters, and widened PLAY/FAPL/PSTA/SIOF layouts. Neither includes the low Lamar offer, synthetic late-year bids or Owner Mode trials. The control uses old bands under the same raised ceiling, not the original $14M ceiling. Advance both without user signings, cuts or trades. Capture start of unrestricted bidding and Year 2 preseason. Compare matched asks, same-club renewals, new-club deals, unsigned veterans, and cap/payroll reconciliation. A preseason snapshot alone cannot identify every transaction path. This is an offseason trial, not 30-year sign-off.

## Matched offseason results (Dec 17)

Sources: ControlFA and TunedFA at opening unrestricted bidding (all offers unset), and ControlFAY2 and TunedFAY2 at Year 2 preseason. Both have the same $325,295,968 cap and $59,399,996 offer ceiling after native rollover. All 32 clubs in each Year 2 save match the sum of current player cap charges plus TEAM.TCP0 and are below cap. Minimum headroom was Buffalo at $1.10M in control and Denver at $20.23M in tuned. League payroll rose from $7,603.50M to $7,983.63M between branches, a difference that includes roster composition; not an isolated demand effect. Current player slots all match PCSA where a valid active term/remaining-year pair is present.

Free agency has a practical link between Expects and actual pay. Match opening FA players by PGID, verified name/position, rating, experience, and requested term. All 509 matched sub-70 asks stayed identical; 28 of 31 matched 80–89 asks rose, median increase $0.59M/year (including unchanged claims). PSRR can differ after different season simulations; requiring it to match leaves ten 80–89 players, seven higher, median increase $0.12M/year. There were no matched 90+ quotes under these filters. Among veterans confirmed free at opening bidding and rostered with a fresh contract in preseason, 171 control and 164 tuned players kept the expected term; 87 and 122 respectively also signed for the exact expected total, not always the expected bonus. The median signed-minus-expected annual difference was zero in both. Among 120 signers present in both branches, 78 earned more, 22 same, and 20 less, median +$0.10M/year; club, rating or term can differ. Judon (85, same term) signed for $3.42M/year vs $4.22M. Taylor Decker (81, three years) went $1.90M to $4.57M/year with different clubs. No wholesale rewrite of CPU unrestricted bidding is warranted by this evidence.

Same-club renewals that took place before opening bidding are less predictable. Among 119 matched same-club/OVR/term new deals with no FA row, 76 went up, 34 stayed unchanged, and 9 went down; median +$0.17M/year, with large two-way differences. St. Brown (94, four years) went $138.00M to $34.85M total; Tee Higgins (92, four years) $132.24M to $30.76M. Love (94 control/93 tuned) went $37.22M to $237.60M, the tuned total exactly $59.40M/year times four. His tuned $82.52M new bonus survived rollover and save; $120.02M in bonus slots includes prior bonus. These are different simulations before re-signing, not proof the demand bands caused individual CPU renewal swings. Isolate the same pre-re-sign checkpoint and compare the engine's retention paths before tuning or adding a floor. Keep release staging on hold.

Readback hashes: ControlFA 0fc7000677a735f172d074bb6ad438d181a1fe9ba241e368661cb10464aa3af3; TunedFA c30417eb0e2b3c81a30a632a81a66f0c6d33d63ea9086261a5c10c9fc0a0ed85; ControlFAY2 db4c8c8e15044738d07462c3a6b21226cdc9069f01300cb4372337c8fdff55fe; TunedFAY2 473c7235d07adf67e5ef86c131dfbe9b81ec04308ce8d504460ab70619dca27b.

## Same-checkpoint CPU renewal results (Dec 17)

RenewalBase was saved before any of the observed CPU renewals. We compared a byte-exact control clone with a clone changing only the same 63 SADP rows (inflated values from the verified tuned UFA snapshot; SFAT, league cap, offer ceiling and all roster/ledger rows untouched). Both were advanced once to opening free agency, before bids. Final SHA-256: RenewCtrlFA 213da676c9fa5e6de19655b3052795466e46291bd8ee4384f7a55c223703b7f0; RenewTuneFA 3b49d3e939a858210107f8d9b9929f8f5ab08e31cf04b56f44bb9c04ae264dbd. Both cap values are $325,295,968.

361 matched players signed fresh deals with the same club, rating and term in both runs. 239 annualized offers rose, 122 did not change, none fell; median increase $200K/year. Among 266 with no years left entering the stage, 209 rose and the median increase was $347K/year. Among 61 with two or more years remaining, 25 rose, and the median change was zero. Love ($237.60M total/$82.52M new bonus), St. Brown ($138.00M total) and Tee Higgins ($132.24M total) were identical. Examples of the responsive branch: Trey McBride $4.65M to $8.17M/year, Josh Allen $13.97M to $17.06M/year. Roughly 60 shared cases in each run fit an opening total based on 115% of prior annualized pay capped at the global offer limit (within $80K across the whole term). Treat that as an observed fit for one branch, not a universal formula. Do not attribute the earlier independent-sim swings for Love, St. Brown and Higgins to the band edit.

All 32 teams' cached charges equal current player cap charges plus current dead money in both runs. Lowest cap room: $10.53M control, $6.75M tuned. Wide Love bonus remains exactly $82.52M. Recommendation: keep the tuned opening bands as the candidate, leave CPU renewal and UFA code alone for now, and track user lowball acceptance and premature replacement of live contract years separately. Next combine the owner accounting and contract work and qualify late-year representability before a native multiseason audit. This test is not release staging or a 30-year sign-off.
