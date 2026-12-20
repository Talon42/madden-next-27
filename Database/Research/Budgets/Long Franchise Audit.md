# Finance storage, transactions and compatibility

## Scope and present relevance
We isolated packed storage, cap arithmetic, owner posting, contract queues, signed schedules and the DB8 active/free row chain. Early 8% runs and synthetic high-cap/high-offer tests establish specific boundaries, not 30 years of financial safety at current settings. Use the budget technical guide for release process; owner accounting and the historical career comparison are separate. Exact historical trial archives, traces and diagnostic saves were removed; numbers below are the retained captures.

## Stock and widened fields
Field | Unit | Stock -> tested/release-style width | Unsigned capacity
--- | --- | --- | ---
SLRI.SCAD | dollars | 32 bits | $4,294,967,295 raw; signed consumers fail above $2,147,483,647
PTSA, prior PVTS, accepted transaction totals | $10,000 | 16 -> 18 | $655.35M -> $2,621.43M
PSBO and accepted transaction bonuses | $10,000 | 13 -> 17 | $81.91M -> $1,310.71M
PLAY.PVSB (prior bonus) | $10,000 | 14 -> 17 | $163.83M -> $1,310.71M
PLAY.PCSA | $10,000 | 14 -> 17 | $163.83M -> $1,310.71M
PLAY.PSA0-6 | $10,000 | 14 -> 16 | $163.83M -> $655.35M each
PLAY.PSB0-6 | $10,000 | 13 -> 15 | $81.91M -> $327.67M each
TEAM.TMSA/TCP0/TCP1 | $10,000 | 19 bits | $5,242.87M each
OWMI.OWRI, OTIS.OWIS/OWES | $50,000 | 15 -> 17 | $1,638.35M -> $6,553.55M each

Do not treat any raw maximum as a safe maximum offer. Separate UI ceiling, arithmetic, queue storage, acceptance, actual annual schedules, team charges and reload. Distinguish DROS (rookies), PLRS (re-sign), FAPL/SIOF/PSTA (UFA), RFPL/RFST (RFA). FAPL.PESA/PEBO are expected figures, distinct from actual PTSA/PSBO. PLRS remains 12 bytes in the widening example; RFPL/RFST/DROS remained 32/12/12. Trial layout comparisons are not authoritative for every archive member.

Readback of the current canonical stage vs. stock Patch 6: member 3 PLAY is 144 bytes vs. stock 136; member 6 remains 136, and member 5 is a different 108-byte roster schema. Never derive a saved-franchise money width from either mirror or roster member. Member 3 FAPL is 32 bytes vs. stock 28; RFPL 32; PSTA/PLRS/RFST/DROS/SIOF and OWMI/OTIS are 12 each. In staged PLAY, bit offsets PTSA=0, PVTS=34, PCSA=503, PVSB=528, PSBO=788, PSA0=264, PSB0=280. FAPL PTSA/PSBO/PESA/PEBO offsets 18/181/0/164; RFPL 18/193/0/176. OWMI.OWRI is bit 64. See the DB8 descriptors for all annual slot offsets.

## Cap and owner boundaries
- Bare league cap rolled from $2.000B to $2,159,999,744 under 8%; float rounding accounts for $256. Negotiation views showed positive values around $2.14748B/$2.14749B and blocked a $4.91M first-year charge with $1.69M room, but screenshots alone did not prove a permissive signing.
- Widening OWMI.OWRI fixed $13.95M wrap to $1,652.35M at $1.6524B cap, but a $2.16B cap still posted zero until signed arithmetic was fixed; intended 43,199 units/$2,159.95M. The Patch 6 reader/writer uses RVA 0x316757 and 0x3167A5; the signed-divide/negative-clamp conversion is RVA 0x316794. This is separate from SCAD storage and rollover arithmetic.
- OTIS widened example: OWIS at offset 52 and OWES at 30, 17 bits each, 12-byte row; seven fan-support bits moved 45 to 69. Baltimore posted 45,904 income units ($2,295.20M) rather than 13,136 ($656.80M), and retained 32,812 expense units ($1,640.60M) rather than the 15-bit wrap to 44 ($2.20M). Year-end expense routine VA 0x715334 adds OTIW.OWEA at 0x7153B4 before writing OTIS.OWES.
- Patch 6 owner cash VA 0x716360 uses 32-bit dollar multiplication/subtraction at 0x7163F4..0x716409, reached via 0x67CE42 and decision callers. $2,222.10M net could become about -$2,072.85M. Formatter 0x67CD00 separately calls 0x715AD0/0x715AF0 to multiply units into 32-bit dollars; $6.5366B could print $2.241B. Preserve signed net and separate income/expense units using wide math; formatting is not itself a storage fix.

## Patch 6 trace map
VAs assume image base 0x400000. These are code paths identified in the PC snapshot, not proof of every native market outcome.
- **Unrestricted offseason:** FAPL offer update at VA 0x729F76/0x72BE06; SIOF offer insert at 0x73845D; PSTA enqueue at 0x729D1D/0x72BBA5. PSTA read at 0x72CCF8 is followed by call 0x72C170 at 0x72CD21. That function invokes base and bonus allocation at call sites 0x72C294/0x72C2A0 and updates PLAY at 0x72C32A. This corroborates the earlier native $90M test. UI/reference values PESA/PEBO are separate from signed PTSA/PSBO.
- **Manual re-sign:** PLRS stages PTSA/PSBO at 0x733DE3. At 0x73541D the game reads the full staged offer and calls 0x733E50 at 0x735463; PLAY summary, base schedule, bonus schedule and annual charge are written in the 0x7340CE query. The shared-looking position/count helpers that return a word were not taken as proof of a 16-bit money intermediate.
- **Other paths:** Draft staging DROS writes/reads PTSA and PSBO at 0x72FB1B/0x72FB79. Restricted offer RFPL writes and reads actual amounts and current charge at 0x74DDD9/0x74F0D9; restricted acceptance calls the shared 0x72C170 function at 0x74E06A. These establish code paths and candidate test scope, not native late-year passes. PLAY prior-contract PVTS/PVSB/PVCO are separate from accepted contract fields and read together at 0x705730. Rollover/repair reads stored schedule values and updates PCSA plus PSA/PSB at 0x705953/0x705AA7.
- **Arithmetic vs display:** In the traced unrestricted allocator, base/bonus inputs and all seven temporary installments are dwords. Base routine 0x704D30 works in native units and has an unsigned-to-float conversion path; bonus routine 0x704E60 divides full input in units and writes each installment as a dword. Do not infer that $2.147B in displayed dollars caps these allocators. Salary formatting is separate: 0x67B4D0 calls the SAMU dollar conversion at 0x713C30, which multiplies into a dword, then formats with unsigned comparisons/division. SAMU is 10,000 in both verified saves. $2.274B is within that unsigned display path; totals beyond $4.295B can lose high bits there. A different consumer at 0x6FDD3A explicitly compensates for the signed sign bit when converting to float. Test native offer eligibility, allocation, display and ledger separately; do not patch signed tests blindly.

Offer ceiling helper VA 0x713DB0 reads SLRI.SMAD and SAMU. Call sites 0x5634BD/0x63C0F1 multiply native units by years. Bonus helper 0x704C90 appears to constrain around 40% and annual increments; do not assume every negotiation uses that rule.

## Native outcome examples
Route | Verified test | Important limit
--- | --- | ---
UFA Daniel Jones | 3 years/$2,270.00M/$776.01M bonus stored in FAPL/PSTA/SIOF; accepted PLAY charges $633.10M/$745.43M/$891.47M, Cleveland payroll $236.61M -> $869.71M | Artificial $2.806B cap and $760M annual test ceiling, not production bounds or proof that year-three charge rolls over.
Extension Lamar Jackson | 4 years/$1,350M/$350M new bonus; old $29M carried, $94.75M bonus each year; $256.38M first charge, payroll $297.20M -> $504.91M | Confirms PLRS path and old-bonus carry, not every term.
RFA Myles Price | Minnesota tender $4.13M; Baltimore outside bid 3 years/$1,350M/$300.03M bonus, signed with $363.16M first charge and payroll $131.66M -> $494.82M | No compensation in this case; tender/match/compensation details not fully tested.
Rookie Freddie Allen (23) | 4 years/$2,213.81M/$885.52M bonus accepted immediately, $436.07M current charge | Artificial offer ceiling and cap; modern rookie wage rules intentionally deferred.
Rookie Julius Fryar (215) | Default 1 year/$1.21M accepted immediately | Native sign-or-reject Submit is not a queued UFA bid.

Separate seeded UFA control: $2,273.67M total, $776.44M bonus. Equal bonus installments left one $10,000 unit outside the installment total; headline survived. Do not automatically treat every one-unit remainder as overflow. Seven-year configured ceilings can exceed the 18-bit total envelope even when 3-4 year observed contracts fit.

## Offseason freeze and safe schema conversion
- The freeze between Re-Sign Players and Rookie Scouting was not resolved by lowering the cap. In the failing experiment, the live generator produced 257 prospects but only 212 were saved, and five payroll caches disagreed. Adding 45 test prospect rows let the transition pass but did not fix its cause.
- Test stride migrations moved a native row's final-bit active/deleted marker and mishandled the free-list links. A bad free chain (229 declared, only 31 linked in one capture) let insertions overwrite/reuse active slots. MCSA 13 writes at Patch 6 RVA 0x3793B0, draft call at 0x3793D3, and all-club payroll rebuild at 0x379482 -> 0x300E60 -> 0x300CE0. Separate computation of player charges plus TCP0 is required; finding a bad cached payroll alone does not establish the cause of the scouting freeze.
- Corrected native replays preserved 257 prospects, complete status markers/free chains and all 32 reconciled payrolls, including two offseason handoffs and the originally freezing route. The stock/base catalog historically retained a 136-byte PLAY template; the current canonical stage widens member 3 to 144 bytes. The discarded 140/144-byte diagnostic conversions are not drop-in saves. Do not copy across widths.
- Stock member 3 PLAY uses 1,078/1,088 bits; 41 additional bits in the explored full-width layout did not fit without redesign. FAPL started at 219/224 bits, also too tight for broad widening. DB8 writers now reject cyclic or overlapping free-list status and invalid CRCs; CSV edits exclude deleted slots. Inspect payload width, record stride, final-bit status and links, not just the row count.
- Layout guard hashes ten protected member 3 table bodies rather than the full archive; it excludes the preceding table's CRC and includes its own CRC. Pinned digest f02c3d2d5330ef14e2e6b0dfc3e3b78ed904e2144bc32e14c74d254e268349e2. Guard tests rejected altered/missing/duplicate tables and narrow or malformed archives; unrelated roster bytes did not disable the finance runtime.

## Evidence limits and reproducibility
Paired career findings remain summarized in Franchise/Budgets/Research/30-Year Audit. They establish which observed paths were sound in older builds, not the current economy's contract or owner-affordability limits. Keep native wide manual/CPU re-sign, RFA compensation, release/trade bonus carry, highest legal term, largest year charge, all-owner expense categories and final career transition open until independently checked on the current build. Read live schemas using the project's supported read-only tools; exact old fixtures were retired, but the documented input contrasts can be recreated on disposable saves with current schema validation. No historical trial scripts are needed by the current installer.
