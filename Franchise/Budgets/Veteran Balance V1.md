# Veteran Balance V1 (test only)

This is a reversible salary experiment, not an installer payload. The baseline is the wide-finance desktop install and the audited ReSign2026 checkpoint (first offseason, using the 2027 cap). [Negotiation research](../../Database/Research/Budgets/Negotiations.md) explains the inputs and open questions.

## Run and rollback

With Madden closed, run Python with -B and the script at Database/Research/Budgets/stage_veteran_balance_v1.py, followed by Tuned, Control, or Original. The script checks tracked game processes, executable and DLL hashes, the saved template hash, and the installed template hash before replacing only data0/DB_TEMPLATES.dat. Original restores the exact pre-test archive. No installer CSVs, manifests, runtime code, or existing saves are modified.

The prepare command is one-shot on verified original inputs and refuses existing output folders or save names. Local/VeteranBalanceV1 holds both generated templates, the original template, RunReceipt.json, all 170 opening and seed row receipts, and a 2026–2055 modeled storage horizon. All created files stay under the Madden root. Do not add this Local output or the test saves to Git or an installer.

## Original V1 preflight (historical)

- 20_VetProbeC and 21_VetProbeT: Texans Re-Sign Players, synthetic 98 OVR Davis Mills, 83 OVR Tommy Togiai, and 67 OVR M.J. Stewart Jr. Record Expects, Wanted, default offer, term, and bonus before submitting. If the elite QB quote misses the target materially, test tiers 7–9 independently before running three seasons. For one accepted representable deal, save to a new slot and verify annual amounts after reload.
- 18_VetControl and 19_VetTune: matching 2027 market from ReSign2026. One common ceiling of $97.20M at this checkpoint ($90M at 2026 scale); no cap change. Match Control/Tuned archive to the corresponding save before opening a multi-season session. Use the same CPU settings and no manual signings, cuts or trades.
- Compare the same rookie draft/signing state before calling the change veteran-only. Keep pre-re-sign, UFA open before bids, Depth Charts after UFA, and regular-season Week 1 for each market. Verify saved phases, not just filenames. A day-five capture is optional and only useful when the end state raises a specific bidding question.
- Judge matched and full-market signed APY/cap, term, bonus share, first-year charges, 85–89/90+ non-specialist unsigned and late discounts, and all 32 payroll/roster reconciliations. Do not rely on a single premium contract or one small pool. The proposed gate is closer supported cohort medians, no systemic top-end liquidity decline, and no new integrity/compliance errors; thin cohorts stay descriptive.

## Design boundaries

75 changed rows per template: tiers 5–9 for 15 groups. K/P and lower tiers are unchanged. Reference usage is a provisional rating proxy. FB uses mid-tier TE; DE uses EDGE; OLB blends EDGE/off-ball; OT uses pooled first same-club premium; sparse premium cohorts blend toward original values. SIDO subtracts the existing annualized SBID, with minimum and monotonic continuity guards; SMAD is raised only as needed. Bonus inputs, negotiation logic, roster, cap, rookie rules and annual payment schedule are unchanged in the data edits.

Late-career safety is explicitly unresolved. At the audited 2055 cap an approximately $583M/year premium QB over five years is ~$2.91B, over the $2.62143B packed total. Four years can cross signed-dollar arithmetic and a year can exceed an annual slot, especially with carryover. Do not lower the benchmark to hide an overflow; reproduce the exact boundary separately before the 30-season rollout.

## Career growth setting

Use Original6, Control6, or Tuned6 to activate the corresponding template with 6% cap and salary growth. The four prepared negotiation saves and the original projection receipt still use 8%; keep those for quote comparisons and create a fresh franchise for a 6% career test. Release staging includes the growth change only, not experimental veteran bands or the $90M offer ceiling. At 6%, 2055 projects to a $1.632B cap and a $1.695B benchmark five-year elite QB deal. This is a projection, not proof of annual, bonus, or dead-cap storage safety.

Historical manual re-sign preflight: [results and next gate](../../Database/Research/Budgets/Negotiations.md). Depth, bonuses and terms held; premium QB still under target. Do not start the three-season comparison until the upper QB demand path is understood.

## Refined QB pilot result

Branch 44 lowered the top QB ask to $67M at a $338.43M cap (~19.8%) without changing negotiation behavior. Jackson renewed at $67M/year, Williams at $73.70M/year, and Maye signed in UFA at $54.71M/year. No team exceeded cap at Week 1; all seven 90+ free agents in the measured cohort signed. This is a QB-only checkpoint test, not proof for other positions, rookie contracts, full roster counts or late-career limits. See the negotiation research for comparisons and checkpoints. Test-only; not staged.

## Matched QB curve result

The starting fixtures `1_VetAll` and `2_VetCurve` were byte-identical. The regular-season checkpoints have the same $338.428256M cap and match in schedule state. The trial log confirmed the runtime path at 11 QB ratings. These are signed deals read from the save, not offer screenshots. AAV is PTSA × $10,000 divided by **original contract length (PCON)**, not years remaining (PCYL). Renewals are identified against the opening fixture. For example, Herbert retained his existing five-year deal in the curve save, with two years remaining; his $262.5M stored total is **not** a new $131.25M/year contract.

| QB | OVR | VetAll AAV | Curve AAV |
| --- | ---: | ---: | ---: |
| Caleb Williams | 99 | $73.70M | $73.70M |
| Lamar Jackson | 99 | $67.00M | $67.00M |
| Drake Maye | 97 | $54.71M | $58.66M |
| Bryce Young | 95 | $46.50M | $52.00M |
| Dak Prescott | 93 | $38.30M | $49.04M |
| Bo Nix | 90 | $26.01M | $45.00M |
| C.J. Stroud | 89 | $26.26M | $46.47M |
| Jalen Hurts | 88 | $21.72M | $38.41M |
| Jayden Daniels | 85 | $15.89M | $26.00M |
| Michael Penix Jr. | 84 | $13.13M | $20.94M |
| Mac Jones | 83 | $10.99M | $16.85M |
| J.J. McCarthy | 82 | $8.84M | $12.75M |
| Wayne Dwight | 78 | $6.66M | $6.66M |

Sam Darnold is not a same-rating comparison: 89 OVR/$23.87M in control and 91/$42.24M in the curve run. No matched signing at 86 or 87 OVR brackets the observed 85-to-88 rise.

Nix–Young's gap narrowed from $20.49M to $7.00M without lifting the two 99 OVR deals. Stroud still earned more than Nix: the curve sets a base ask, not a forced final salary. Some teams and terms changed. All 32 team payrolls reconcile against physical player rows plus current penalties and all 32 are under cap in both runs. Median room fell from $22.50M to $16.86M. One 88 OVR non-specialist remained in the free-agent pool in the control and none rated 88+ in the curve save. Teams under 53 fell from 15 to 12; that count by itself does not establish lineup legality or injury coverage.

Checkpoint SHA-256: VetAll regular `977e79694fb2aa221802f6f9095399ded107c9f922e1187ec0f6f8d2290799fd`; curve regular `1bc2efe868599dd1d2728c7c0728a189f45d0cda988a8c7b21c7a081bb5d0e67`. No new screenshot or manual quote round is needed. Next: replace the fixed-season amounts with cap-relative targets, preserve the native premium/bonus/term variation, then run a matched multi-season comparison. One offseason does not establish 30-year safety or labor-market balance. Do not release this fixture-specific DLL.
