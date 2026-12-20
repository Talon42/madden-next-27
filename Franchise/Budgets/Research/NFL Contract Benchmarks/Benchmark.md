NFL contract benchmark for Madden NEXT 27
=========================================

Historical cap context: the dollar projections use the observed 8% career; they are neither current 6% figures nor active tuning targets. Reuse the cap shares with the actual season cap.

Executive result - 2040 premium quarterback
-------------------------------------------

Use $183,760,188 APY, with a central market interval of $166,339,394-$190,514,804 (-9.48%, +3.68%), a typical four new years, and a provisional $199,174,568 total signing bonus. At the audited 2040 cap of $884,681,472, these correspond to 20.77%, 18.80-21.53% and 22.51% of cap respectively. This is a premium market-pay tier, suitable for a proposed elite Madden target. Eight extensions underpin the APY, six verified signing bonuses underpin the bonus, and the market tier is pay-ranked. Confidence is limited. The observed APY extrema translate to $161.55M-$207.83M. The six bonus observations have a median actual bonus of $57.5M and median share of new money of 26.55%. The separately normalized bonus target is 27.1% of the illustrative four-year total.

| Player | Signed year | New years | Base new money | APY | Actual signing bonus |
|---|---:|---:|---:|---:|---:|
| Dak Prescott | 2024 | 4 | $240M | $60M | $80M |
| Jordan Love | 2024 | 4 | $220M | $55M | $75M |
| Trevor Lawrence | 2024 | 5 | $275M | $55M | $37.5M |
| Tua Tagovailoa | 2024 | 4 | $212.4M | $53.1M | $42M |
| Jared Goff | 2024 | 4 | $212M | $53M | $73M |
| Brock Purdy | 2025 | 5 | $265M | $53M | $40M |
| Matt Stafford | 2026 | 1 | $55M | $55M | |
| Baker Mayfield | 2026 | 3 | $165M | $55M | |

Sources.csv records the sources and independent confirmation references. Lawrence's five new seasons begin in 2026. Goff's and Purdy's signing-year cap charges include old contract years. Stafford's option bonuses and Mayfield's roster bonuses are excluded from the signing-bonus sample. Josh Allen's replacement agreement has ambiguous incremental new money in the history extract and is retained as an unresolved observation outside the premium group. Patrick Mahomes' 2026 reworking also needs a contract-specific incremental-money review. Tua's later termination is retained because actual contracts at signing are the unit of observation.

| Madden year | Audited cap | Target APY | Central low | Central high | Signing bonus |
|---|---:|---:|---:|---:|---:|
| 2026 | $301.20M | $62.56M | $56.63M | $64.86M | $67.81M |
| 2030 | $409.78M | $85.12M | $77.05M | $88.26M | $92.26M |
| 2040 | $884.68M | $183.76M | $166.34M | $190.51M | $199.17M |
| 2050 | $1.910B | $396.72M | $359.11M | $411.31M | $430.00M |
| 2055 | $2.806B | $582.92M | $527.66M | $604.34M | $631.81M |

Latest-only premium QB APY is 18.26% of cap (n=2), or $161.55M in 2040, 12.1% below pooled. Use the pooled target for testing, with the latest-only result as a sensitivity given its tiny sample.

Data and methodology
--------------------

Collection cutoff December 18, 2026. nflverse/OTC release metadata 2026-12-18 02:01:40 EST. NFL signing caps are $255.4M (2024), $279.2M (2025), $301.2M (2026). The historical contract ledger contains active and inactive deals. The extract uses unique player OTC ID and history rows for 2024-2026. 7,572 retained events: 264 extensions, 1,218 unrestricted free agents, 3,796 street free agents, 769 drafted rookies, 1,525 UDFAs. Practice, tag, restricted and exclusive-rights tender, other, invalid APY identity records and duplicates are excluded. Draft rights and transferred contract assignments are screened, with one original draft slot per year verified. Some ambiguous repeated equal-value street signings are collapsed, and unidentified carryovers may remain. Exact dates, bonus structures and guarantees are incomplete in the source. No exhaustive player-by-player confirmation was possible. These are provisional market benchmarks. Original identifiable date and flags appear for verified notes only. OTC's historical guarantee field is the source's recorded guarantee, frequently the fully guaranteed value, with some inconsistent conventions. Full and total guarantee columns are filled separately only when supported. Rookie first-year cap and cash are retrospective ledger values and may reflect corrections or changes. Veteran cap charges remain blank because extension start year and subsequent restructures cannot generally be verified. Signing bonus is separately verified or, for drafted rookies, reconstructed from equal four-year signing proration with no option bonus; the reconstruction may still reflect subsequent corrections. It is explicitly labeled.

Role usage uses prior regular season weekly PFR snap data, exact normalized name with one PFR identity and sum of offensive or defensive game snap shares divided by 17. Specialists use games listed divided by 17. Established usage >=60%, rotation 25-<60%, depth <25%; unknown remains separate. Injuries and missed games reduce these measures. 2,063 events have unknown or excluded usage; name matches and role labels need review. The premium extension group is separately pay-ranked (top third of position extension APY share, QB specifically >=18% of cap with Allen excluded). The independent usage role is retained. No independent elite-performance validation or proven OVR mapping is asserted. Inferred same-team re-sign versus new-team veteran uses prior contract team, so same-year moves and ties may be misclassified. SFA contracts can include short roster stints; usage bands reflect that market mix. Consider testing extensions separately from UFA asks in Madden.

Crosswalk in PositionCrosswalk.csv. HB maps to NFL RB; FB separate; LT, RT, LG, RG, C separately; ED maps to rush LE/RE or rush LOLB/ROLB; IDL maps to DT and interior 3-4 DE; LB maps to off-ball MLB/LOLB/ROLB; CB separate; S pooled FS/SS; K and P separate. LS is a separate specialist proxy where the game uses another roster position. These scheme-dependent mappings avoid counting the same edge rusher twice. Sparse FB and specialist bands are retained. A Madden OVR mapping would require independent roster data and has not been calibrated.

For each observed contract, APY share = nominal APY / unadjusted league cap at signing x 100. Dollar amounts are numeric dollars throughout. Quantiles use linear empirical interpolation. Median is a provisional target with n>=3; central p25-p75 uses n>=8; p10-p90 requires n>=20. n<8 has no hard range; observed extrema are displayed for context. All percent differences are relative to median. Latest-only median is included with its n, so a single deal is visibly weak. Bonus targets require five observations and at least half coverage, with a special three-class #1 pick descriptive exception. Unknown bonus values remain blank. Market percentile tiers are descriptive; use central bands to test group medians and distribution, rather than every individual.

Drafted and undrafted rookie benchmark
--------------------------------------

CBA Article 7 governs the rookie scale, drafted initial term is four years, UDFAs generally three. First-round fifth-year club options and performance escalators are conditional and excluded from the initial scale. The combined sample of 769 unique year/pick slots includes compensatory selections using actual overall pick and reported round. An in-sample one-way group-mean comparison of normalized APY gives R2=0.9747 for pick buckets and 0.0613 for position, supporting a pick-first scale. This is descriptive, with draft year and position confounding possible. See RookieBands.csv for total, APY, source guarantees, first cap charge, bonus, coverage and tiers. Overall #1 has three observations, 4.373% of signing cap APY, 11.519% of cap signing bonus, and 3.180% median first cap charge. Its observed APY range is 3.865-4.754%, with no percentile band. In 2040 that is approximately $38.69M APY, $101.90M bonus and $28.14M first cap charge. Second-round median is 0.812% and third round 0.571%. UDFA median 0.355% and bonus unsupported. NFL rules are a data target; current Madden 05 support for options/escalators and slot-specific wage scale needs separate testing.

Projection and a signed-deal illustration
-----------------------------------------

CapProjection.csv reconciles the formula $301.2M x 1.08^(year-2026) to the audited wide run, exactly 30 years. Maximum absolute difference $8,767, consistent with floating-point game rounding described in the audit. The audited cap is used for targets. In the illustrative 2040 QB deal, fixed four-year total $735,040,752 comprises $199,174,568 signing bonus paid at signing and $535,866,184 base money. Equal base and proration produce $133,966,546 base plus $49,793,642 bonus charge each season, or $183,760,188 annual charge. Actual NFL deal schedules use uneven salary, roster/option payments, void years, guarantees and possible accelerations. Madden's simplified bonus approximation uses up-front cash and equal amortization, subject to testing native accounting. With the same fixed charge, cap shares are 20.77%, 19.23%, 17.81%, and 16.49% from 2040 to 2043. A release may accelerate remaining bonus. Newly signed future contracts use their own signing-year cap.

Storage and arithmetic
----------------------

Source for the verified packed unsigned storage widths in $10,000 units: Database/Research/Budgets/Long Franchise Audit.md. This is a historical width check. PLAY.PTSA total old 16-bit $655.35M, wide 18-bit $2,621.43M; PSBO signing bonus old 13-bit $81.91M, wide 17-bit $1,310.71M; PCSA annual charge old 14-bit $163.83M, wide 17-bit $1,310.71M. PSA0 base schedule old 14-bit $163.83M, wide 16-bit $655.35M; PSB0 bonus schedule old 13-bit $81.91M, wide 15-bit $327.67M. TEAM.TMSA and TCP0/1 19-bit $5,242.87M. Check each slot's actual width individually from the audit before accepting a schedule. The 2040 QB case crosses the three old fields. 2055 central QB total $2.332B approaches the wide limit and five years at the same APY would cost $2.915B, exceeding it. A four-year illustrative 2055 flat charge $582.92M and bonus $631.81M imply $424.96M base plus $157.95M prorated bonus, within wide slot-0 maxima. Backloaded base or shorter bonus amortization may exceed slot limits. Cap crosses signed 32-bit dollar boundary in 2052. Large totals also cross it; verify signed consumers and UI. Test synthetic above-old-limit accepted deals across CPU/user re-sign, FA, draft, offer staging, reload, trade, release and next-year charges. Guardrail each field and arithmetic intermediate, preserving the economic target in the exported file. No game changes performed.

Team cap benchmark and 53-man affordability
-------------------------------------------

Comparable real NFL Week 1 historical checkpoint data with 32 teams, adjusted caps, roster payroll, dead money and usable room was not established. Current cap-room pages are dynamic and do not establish a historical Week 1 snapshot. CBA Article 13 top-51 rule applies during offseason; adjusted cap includes rollover and reconciliation, while regular-season charges cover more than active roster. TeamCapBenchmark.csv records this coverage gap and the illustrative budget is provided in RosterIllustration.csv. The illustrative 53-man mix uses 1 QB, 4 premium vets, 8 established vets, 12 mid-tier starters/rotators, 14 rookies and 14 depth vets. Assumed average cap charges respectively 20.771%, 4.5%, 2.5%, 1.4%, 0.65%, 0.4% of cap. These are varied illustrative cap charges for staggered contract ages, not estimates of actual team cap distributions. Players cost 90.27%; with assumed 3% dead money, remaining cap is 6.73%. Rookie QB alternative at 4.373% APY produces 73.87% player payroll and 23.13% remaining after dead money. Actual first-year rookie cap hit can be lower. These contrasts indicate affordability alongside the audited Madden 2055 median remaining cap of 69.10% (baseline) and 69.70% (wide), a gap for controlled investigation.

Release-test scorecard
----------------------

1. Group new elite and starter contracts by role and position, record asks, CPU offers, accepted signings separately and distinguish extension, re-sign and external FA. Compare APY/cap medians and central interval, then upper-tail p90 where n>=20. Record term and signing-bonus coverage. Use median accepted deal and repeated runs as the primary statistic; individual tails are normal.
2. Draft first deals by overall pick and round, compare APY/cap, four-year totals, first charge and reconstructed bonus bands separately. First veteran deal is a separate event and should move toward comparable veteran usage group. Check zero/low bonus values and actual option or escalator support.
3. Regular opening roster payroll and dead money accounting, 32-team median/dispersion and rookie-QB/veteran-QB sensitivity. Match checkpoints, roster counts and cap denominator. Investigate 70% room remaining alongside asks, accepted deals and storage/offer ceiling behavior; causality remains open.

Sparse premium rows, FB usage, P rotational usage and LS rows are descriptive only. Bonusing for virtually all veteran tiers outside QB, R7 and UDFA is unsupported. Early-round pick #1 has three years and uses observed extrema. Latest-only small-n values are sensitivities. Next phase requires wider bonus sourcing and independently confirmed elite role and extension new-money definitions, especially active reworks, and comparable historical NFL team-cap checkpoints.

Reproduce or inspect
--------------------

The December 18 raw snapshot and generated charts are not retained. The frozen evidence here includes AuditedCapInput.csv, CapProjection.csv, VeteranBands.csv, RookieBands.csv, and MaddenTargets2026-2055.csv. Do not replace them with a rolling-source refresh and label it as the same snapshot.

For a new research run, use Python 3.12 with pyarrow, numpy and matplotlib. From the repository root:

    & "Franchise/Budgets/Research/NFL Contract Benchmarks/Rerun.ps1" -Work "F:/Madden 05/BenchmarkRefresh"

The target must not exist. The launcher downloads public contracts and 2023-25 snap counts into Inputs and generates reports into Benchmark under that target. Use -Python to select an interpreter with the dependencies installed. To rerun from already downloaded data, use benchmark_analysis.py --data <source folder> --audit <AuditedCapInput.csv> --out <new project-local folder>. Both routes are research-only. Current public downloads can differ from the original. Do not recalibrate the frozen Madden bands from this evidence alone.

The retained tables are compact by cohort, direct rookie pick, and year/position projections. Field Dictionary (FieldDictionary.md) explains each file; Veteran Follow-up (Veteran Follow-up/FollowUp.md) applies reviewed term and storage context.
