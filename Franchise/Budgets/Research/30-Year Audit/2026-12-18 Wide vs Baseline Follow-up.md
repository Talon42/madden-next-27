December 18, 2026: What the two 30-season runs can still tell us
================================================================

Scope and sources
-----------------

Wide candidate: Run-20261218-104021-9377 (155 saves). Historical narrow baseline: Run-20261217-223302-30707 (159 saves). Detailed audit thread: codex://threads/01a28a2a-d54a-7870-842c-209004e5b5ee. These are diverged careers, not identical-seed A/B runs. Both started with a $301.20M cap, a $14M annual offer ceiling and equivalent saved monetary demand bands. The separate $55M demand candidate was not installed for either run.

The wide candidate passes the observed cap trajectory ($301.20M to $2.806B), the known owner income/shared-revenue wrap and zero-clipping regressions, and all 928 observed team penalty rollovers. The same eight first-year payroll cache residuals occur in both runs and clear in 2027. The natural runs never exposed signed bonuses beyond the old $81.91M limit. Full transaction boundary testing on this exact combined build, owner expenses/cash/assets reconciliation, and the Cincinnati Post2049 to Camp2050 +$32.60M income-component gap remain open. Cap room is distinct from Owner Mode cash; payroll can still affect expenses, and the shared-revenue formula uses the cap.

First-pass contract comparison
------------------------------

The comparison used the historical contract export, opening roster rows at Reg checkpoints only, with the actual cap charge in PLAY.PCSA divided by the same-save cap. Experienced means 4+ years pro; 0-3 is an experience group, not a count of players confirmed on rookie deals. Sum as a percentage of cap per team by dividing league totals by 32. These shares are player charges only, excluding penalties.

| Run | Season | Avg. player charges, % cap | 0-3 years pro | 4+ years pro | Median individual cap hit, 80+ OVR and 4+ years |
|---|---:|---:|---:|---:|---:|
| Narrow | 2026 | 87.23% | 19.03% | 68.20% | 2.776% |
| Narrow | 2028 | 59.41% | 13.76% | 45.65% | 1.204% |
| Narrow | 2035 | 37.84% | 7.24% | 30.60% | 1.001% |
| Narrow | 2055 | 30.54% | 8.13% | 22.41% | 0.831% |
| Wide | 2026 | 87.23% | 19.03% | 68.20% | 2.795% |
| Wide | 2028 | 59.84% | 13.81% | 46.03% | 1.186% |
| Wide | 2035 | 38.72% | 7.35% | 31.37% | 1.067% |
| Wide | 2055 | 30.11% | 7.48% | 22.63% | 0.804% |

The 4+ group accounts for about 80% of the observed decline in payroll share in each run: (68.20-22.63)/(87.23-30.11) = 79.78% wide; 80.77% narrow. This is an accounting split, not an estimate of how much a specific price change would recover. It rules out describing the gap as confined to players currently early in their careers. Cheap first deals might still anchor subsequent renewals, which the grouping cannot prove. A substantial drop is already present by 2028, before late-career wraps.

Additional cross-check: among inferred 80+ OVR re-signing observations (not necessarily unique players across seasons), median signed contract APY divided by cap fell from 1.423% to 1.005% in the wide career (892 early vs. 743 late observations), and 1.408% to 0.996% in the baseline (863 vs. 769). For each run and labeled season through 2028 or from 2051 on, de-duplicate within transaction category by player ID, original ID, contract total, term, and APY/cap. The inferred 80+ UFA samples are smaller and mixed: wide 0.891% to 0.791%; baseline 0.854% to 0.903%. Do not treat the mix shift as a causal result. FAPL.PESA observed before UFA is expected total, not APY; its positive-record median in the wide run rose $5.48M to $40.52M from the 2026 to 2054 offseasons. This is a changing pool; it establishes nominal growth in observations, not that the same player would ask for less or that the CPU met those asks.

Expense trend and constraints
-----------------------------

The expense comparison used Camp checkpoints joined on owner_closed_season; do not treat final Post2055 as a closed annual expense. Wide median booked expense rose from $345.32M (2026) to $342.52M (2035), $562.27M (2045), and $1,174.80M (2054). With 8% yearly cap growth as a comparison scale, 2054 equals $136.18M in opening-cap-scale dollars; this is not inflation-adjusted purchasing power. The 2054 wide run has two teams above the old $1.6384B expense boundary. Total postings do not confirm every expense category or purchase price. Use the wide ledger for accounting; use the baseline only where the specific field is known to be intact and sessions comparable, not as expense ground truth after its revenue failures.

Highest-value follow-ups before another full run
------------------------------------------------

1. Track generated players within each career from draft through first full veteran deal. Verify IDs across years by draft information and identity before linking; slot IDs can recycle. Group by draft round/pick band, position, and rating; compare term, APY, first-year charge and bonus as cap shares. Use verified transactions where available; tag gaps and uncertain attributions separately.
2. Compare re-signing and UFA expected amounts with actual accepted terms at matched offseason stages. Preserve whether a number is an expected total, an offer ceiling, a signed total or an annual charge. Test whether prior rookie pay anchors renewals, versus demand bands or CPU acceptance. Do not infer demand causality from nominal inflation or implement modern rookie rules yet.
3. Close the correctness gates separately from balance: native accepted deals beyond old storage limits, save/reload, release/trade and rollover; trace the Cincinnati residual; reconcile direct cash, assets and itemized spending. For expense scaling, separate roster/cap effects, quantities, and posted prices; only use direct game checks for fields the saves don't expose.
4. To reproduce the historical comparison, hold its 8% cap growth and owner settings fixed. For a new experiment, use the current documented release rates instead, record the full build and phase, and isolate veteran-only or rookie-only changes before combining them. A matched opening plus selected rollover snapshots is more targeted than an untargeted third full career.

Evidence and reproduction
-------------------------

The two named run folders are source evidence where available, not installer content. Compare matched Reg checkpoints using the maintained cap and market tools (Franchise/Budgets/Tools/README.md); compare closed owner seasons rather than the last advancing checkpoint. The tables above retain a compact sample and the benchmark audited cap input (Franchise/Budgets/Research/NFL Contract Benchmarks/AuditedCapInput.csv) preserves the cap trajectory. The full custom audit outputs are not retained here and a fresh run is not a proof that the diverged old careers reproduce seed-for-seed.

Documentation only. No saves, mod code, staging, or installation changed.