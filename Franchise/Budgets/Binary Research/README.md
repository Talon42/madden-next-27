# Signing bonus binary research

These experiments change packed field layouts, not CSV values. They are not production inputs.

## Wider bonus schema: native round-trip rejected

Do not continue gameplay from WideBonusStart, WideBonusLove or WideReload. The staged 14-bit schema in [stage_wide_bonus.py](stage_wide_bonus.py) passed exact offline round-trip. Native Madden used a different convention: load and immediate resave of WideBonusLove produced WideReload (SHA-256 3920dc9cb1e56936f97f9845baf56c8077886f9323c760de25a739bfa841e998). PLAY reverted from PSBO offset 746 width 14 / PVCO offset 1080 width 4 to stock offsets 746 width 13 / 759 width 4. Love's PSBO became 60 again, while PVSB stayed 8252 and the full annual schedule and team cap fields remained unchanged. Across 2,638 matching player IDs there was one PSBO delta and 2,188 PVCO deltas. Love's PVCO changed 4 to 1, consistent with his widened PSBO high bit being interpreted as the original PVCO field. This is evidence that changing the save's field declaration alone cannot migrate the live layout, not proof that every template-level or native-reader strategy fails. Core files, original saves and installer are untouched.

Next gate: determine where the stock live layout is instantiated before changing any main-install file. If native storage stays unchanged, first verify whether a narrowly scoped large-bonus read can safely recognize a genuine current PVSB amount; legacy PVSB is not universally the signed PSBO mirror. Validate with normal and wrapped deals, contract view, save/reload, renewal, cut/trade penalties, and rollover before calling it a correction. Do not ship a save-only migration or globally replace raw PSBO with unverified PVSB.

## Wider template: native signing still wraps before storage

The archive used for the test was member 3 only: ROM install metadata changed from hash 2f58dcbbd1654020e97b1afffd485f187aad7d5e3e1ad7a16b4fef8d5e7da4f6 to d877f82c8dc9d7dc84010bc42ff4ee249dc268896f7ff92939b73c839681e5a9; backup and receipt are in Local/WideBonusTemplate-2026. WideNew inherited the 14-bit field and matched all checked contract fields for 2,381 players. WideLoveOK retained $82.52M and all checked fields for 2,638 players on native load/resave with the matching template, with team ledgers unchanged. WideY2 had 14-bit storage throughout the offseason, all 32 teams under cap and all payrolls reconciling; Love got a different, below-threshold $15.24M new bonus in that run.

The deterministic user signing in WideSign (SHA-256 dd19595bfddff95add4c0fd94e434ec2a4f62189ca5e7e2629db2b55e87ff99b) did not pass. The user set Lamar's bonus to the slider maximum around $86M. PLAY retained the widened layout and signed four years / $215.64M, but PSBO was $4.32M, consistent with $86.24M reduced modulo $81.92M. The four annual PSB slots held $8.33M each, totaling $33.32M, exactly $4.32M new plus $29M carried from his prior contract. This isolates the loss before the signed annual schedule is calculated, not merely in display or save. PVSB was $63.80M in this record, so it cannot be assumed to be the actual accepted bonus for this UI path. Baltimore also released five players; aggregate payroll is not a clean Lamar-only effect in this branch.

Do not package the wider template or continue from these fixtures as regular saves. Restore and verify the original archive when Madden closes. Next investigation must locate where human and CPU transaction paths diverge and preserve the full offered value before money allocation; validate contract view, signing, reload, cut/trade penalties and a later rollover before enabling this for players.

## Manual re-sign staging and release verified

[stage_wide_resign.py](stage_wide_resign.py) adds a 14-bit PSBO to empty PLRS (manual player re-sign staging), relocating PSIS to unused bits without changing record size. This composes with the earlier PLAY change in empty franchise template member 3. No other offer tables are widened. WideOffer is a deterministic test branch with Lamar's original contract restored and enough Baltimore cap room; its SHA-256 is f4b9f847ad0c44de0b21dabd301b9f2126232886c6e7fa121ea08b2579a4c243. The matching template hash is 32d07f7e12a517d0f01e67f5477fea9792ed8854db8864445fe4968aa80eff44. Keep original saves closed with this test archive installed.

- WideOfferOK (SHA-256 587e311173d571ec0323cef989c806692b1b9fa7dce074a38ad064552e6ae11d) stores Lamar's new $86.24M in PSBO, preserving his $29.00M old balance as well. The four PSB values are $28.81M each. The $215.64M signed headline and retained bonus produce $244.64M of total annual charges; current cap charge $49.72M. Contrast WideSign with the same transaction using stock-width PLRS: new bonus $4.32M and four $8.33M slots.
- WideCut (SHA-256 cf4c94e9a0fc5651cb613b075b1c68705359f65fa69f114eb8cbbb11f24f8c94) touched only Lamar's player contract and moved him to free agency. Baltimore's next-year penalty rose from $88.50M to $203.74M (+$115.24M, exact unamortized bonus); its current booked payroll fell by $49.72M. Current penalty remained zero. This verifies release accounting in the tested path.
- Still not cleared for packaging: manual free agency and playoff/offseason offer tables retain 13-bit bonus fields, above-limit CPU deal creation on a deterministic fixture, trade accounting, and old-save compatibility require independent verification. Roll back the test archive after Madden closes; never distribute these temporary test saves with the installer.

Normal archive restored after both live template tests. Readback SHA-256 2f58dcbbd1654020e97b1afffd485f187aad7d5e3e1ad7a16b4fef8d5e7da4f6; both installed roster archives match the editable Current reference. Wide test saves remain local and are not compatible with the restored normal layout.


## Matched CPU and trade checks (2026-12-17)

- CPU control: LoveCPUActive starts in Week 22 with Green Bay CPU-controlled and Love on his original four-year, $220M contract ($75M bonus; three years remaining before rollover). The separate LoveCPUProbe expiring-contract control produced a new $10.52M bonus and is not suitable for overflow validation.
- Narrow result LoveActiveResult: CPU renewal was four years, $253M. PSBO wrapped to $0.60M while PVSB carried $82.52M. Annual bonus slots held $120.02M including $37.50M carried in, with charges of $57.55M, $65.82M, $76.57M and $90.56M.
- LoveCPUWide uses the matched 14-bit PLAY definition in both the pre-rollover save and the empty template member 3. LoveWideResult and LoveWideReload preserve the full $82.52M PSBO; Love’s salary and bonus schedule exactly matches the narrow control. The two wide saves have identical decoded PLAY and TEAM records. Free-agent offer staging was not widened in this test.
- Trade fixture LoveTradeSetup comes from LoveWideReload, with Green Bay as the sole user team and Cleveland CPU-controlled. Only control settings changed. Cleveland has $175.46M cap room; Green Bay's existing next-year penalties are $22.64M. Prefer a picks-only trade. Expect Green Bay to absorb the $120.02M unpaid bonus under native trade accounting (next-year penalty $142.66M if applied entirely to that year) and Cleveland to take only Love's remaining base schedule. The native trade passed in LoveWideTrade (SHA-256 1e5ba0ec8a1e65fc73ea5f2833910ea512bff7719a27d29672f6569183fcdc52). Cleveland acquired Love for base salary only ($27.55M current); Green Bay's TCP1 rose from $22.64M to $142.66M, exactly $120.02M once. Watson went to Green Bay with $4.91M current base; Cleveland's TCP1 rose by his $3.30M unpaid bonus. Both TMSA totals reconcile exactly with the player charges after the two-way trade. Post-trade rollover has not been run.
- Offseason free agency remains open; identify the active offer table(s), widen only the needed field(s), and verify a signing above $81.91M through acceptance, allocation and reload. Do not change offer tuning for release. Separately audit 30-year arithmetic and storage bounds before picking production field widths.
- This is not an installer payload. Use only matched test saves while the temporary template is installed. Rollback archive and SHA-256 receipt: Franchise/Budgets/Local/LoveCPUWide-20261217.


### Offseason offer test

WideFASetup keeps Cleveland user-controlled with the test cap and offer ceiling. Only Daniel Jones's overall was raised in the saved roster as a high-end free-agent test input. The matched member 3 and starting save widen PSBO in FAPL, RFPL and SIOF to 14 bits, relocating the adjacent fields into unused bits without growing any row. Expected-bonus fields and manual re-sign staging were not changed. The schema readback and unchanged cap, team and player-contract checks passed offline. Next capture a submitted offer above $81.91M before advancing, then verify acceptance and signed annual charges separately. Local candidate, prior CPU-trade template, fixture and checksum receipt are in Franchise/Budgets/Local/LoveFAWide-20261217. Restore the normal 13-bit template from the earlier LoveCPUWide-20261217 rollback folder after the experimental phase, not the intermediate CPU-trade template.


WideFAOffer (SHA-256 a1039f790ffa01ab7d43ad60fc2201da45db896f9bb2fcff2f7d7f504c02170c) saved $90M in both FAPL.PSBO and SIOF.PSBO for Daniel Jones's three-year, $233.24M offer. After acceptance, WideFASigned (7aeb674f7abe47c102a2e29080750106a156e3faea5e9003cefec88ed3f80ffb) retained $90M in FAPL but wrote $8.08M in the 14-bit PLAY field and allocated $2.69M/year across the signed bonus schedule. Cleveland's ledger agrees with the wrong schedule ($73.97M current player charge), so the offer-to-contract conversion loses the upper bit before installment allocation. The next isolated comparison widens PLRS in a copy of the same pending offer and matching installed test template; PLRS involvement in offseason acceptance is not yet established.


Widening PLRS alone did not change offseason acceptance: WideFACommitSigned repeated the $8.08M summary and $2.69M/year installments. The pending save already has the exact overflow in PSTA.PSBO (13 bits, offset 49): $8.08M for Jones/PGID 1774 while FAPL and SIOF hold $90M. The queue test widens PSTA.PSBO to 14 bits and moves PSIS to offset 67. Its pending-offer copy reconstructs only Jones's queue bonus from the two agreeing offer records, with identical offer, player and ledger values. This isolates the acceptance test. A fresh native submission and acceptance must subsequently prove that the wider queue also receives the correct value without offline repair.


**Native end-to-end pass.** WideFANativeOffer (SHA-256 360d45a77d006bca3bff2211bab6bd9a1e2d3b00d76185d5a417d1eba7328f36) was submitted in-game from the empty matched save. FAPL, SIOF and PSTA independently stored $90.00M, 3 years and $263.55M. WideFANativeSigned (c2e089c8e11d908b2d766ddc5cb722417ddd41e0b9664f95886c6be974ae3c01) put Jones on Cleveland with PSBO $90M and annual base/bonus pairs $43.50M/$30M, $56.55M/$30M and $73.50M/$30M. Cleveland's TMSA rose from $237.90M to $311.40M, exactly the $73.50M current charge; penalties were unchanged. PVSB remains the $6.40M demand/reference in this path and must not be read as the signed bonus. This verifies the tested unrestricted offseason signing path, not RFA, late-year storage limits, or migration of regular saves. No installer staging. Restore to the original template once Madden is closed.

### Owner Mode signed-cap diagnostic

OwnerRevenueTrial.cpp is a local trial only. With the 17-bit OWMI.OWRI research template installed, it applies the exact-byte-guarded unsigned calculation at mainapp.exe RVA 0x316794 via the Gameplay runtime. It retains the native OWII.OINM divisor and OWRI setter. It deliberately leaves the neighboring signed weekly accounting paths and OTIS annual fields alone. See Database/Research/Budgets/Long Franchise Audit.md for checkpoints, expected values, and rollback.


### Deleted-slot safety

Use the corrected converters for widened test saves. They reserve the native final flag bit, keep the original next-free links, and reject a mismatched or cyclic chain. A clean CRC or matching schema does not prove the deleted slots are intact. The corrected combined-finance run uses ContractLateFANative-Validated; older converted saves are not valid baseline inputs. The installer still uses the standard layout. These converters and diagnostics are research only.


## Currency presentation at $1 billion (verified and staged, 2026-12-19)

Display only; native salary, cap, owner ledgers, cash arithmetic, contract storage and simulation logic are unchanged by this addition. The existing owner cash arithmetic patch remains intact. `OwnerCashTrial.cpp` / `OwnerCashMath.h` format magnitudes >= $1,000,000,000 as two decimal billions, rounding to the nearest $10M, with the original sign style. For example, $2,132.21M -> $2.13B; $999.99M is still stock. Use 64-bit magnitude before conversion and never choose the suffix using rounded dollars. The previous owner format already selected B for native $1B+ and used a widened three-decimal fallback above UINT32_MAX; the new helper makes it consistent with other screens.

| Verified native Patch 6 path | Input | Scope |
|---|---|---|
| RVA 0x27B4D0 | Signed SLRI.SAMU units; query literal at VA 0x85D8CC | 76 direct callers, including cap, payroll, space, salary and contract lines; widen before multiplying |
| RVA 0x27CD00 | Signed owner income or expense native units (selected by kind) | Finances, historical owner amounts and cash |
| RVA 0x27B5C0 | Nonnegative raw signed dollar amounts | Both direct callers are OWCI.CAVI city asset value |
| RVA 0x327C60 | Unsigned raw dollars | Generic dynamic money text token; append shorter B text, retain return convention |
| RVA 0x2FDF92 and 0x2FE00D | Existing signed/re-signed news call double, already in millions | Display-only prose; preserve original argument/format below threshold |

All native signatures and exact news format strings checked against original decoded retail Patch 6; guarded runtime detours and exact news call-site operands. No shared printf replacement. Native money calculations and widths are not changed. New test DLL SHA-256 `9c30c8c8bddae7b5fa9a2e9ff629f63cff0eb2987bfe4fe14de7a09ca2e30896`; full runtime regressions and $1B rounding/overflow/negative tests passed.

Test copies of TestSim, generated from verified native save records without touching original: `Billions` has Lamar Jackson 3 years/$1.75B, $900M bonus, $950M current cap hit, and two $400M later annual hits. League cap $2.45B, Baltimore payroll $1.19781B, cap room $1.25219B. `BillsOwner` additionally seeds $2.45B shared revenue. Annual coherent cap hit storage max $983.02M (16-bit salary + 15-bit bonus schedule at $10K); do not fabricate a >$1B one-year contract or use these diagnostic saves as normal franchise careers. Expected labels $1.75B, $2.45B, $1.20B, $1.25B; the $900M/$950M rows stay M. Jacob confirmed both diagnostic display tests on 2026-12-19; owner income/expense screen values depend on active year accounting. Exact test receipts are local, not installer inputs.

Runtime log confirmed all modules active. Verified installer stage Gameplay 1.7.6 contains the exact test DLL and leaves all 597 database CSV hashes, three native archive hashes and protected finance table digest unchanged. All four installer plans resolved; Full matches the tested desktop mod outputs except personal display settings. Installer not rebuilt. No additional installed component or MaddenMods.NEXT change.
