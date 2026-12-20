Field dictionary
================

All monetary columns ending in USD contain numeric dollars, including historical amounts converted from source millions. Every pct column is on the 0-100 percentage scale (20 means 20%). Blank signifies unavailable, inapplicable or suppressed coverage. A measured zero is retained when available.

ContractObservations.csv
------------------------

| Field | Definition |
|---|---|
| player, otc_id | Name and unique database person identifier |
| position, madden_mapping | OTC position group and proposed game mapping; ED is edge, IDL interior DL |
| team | Ledger team at event, after assignment filtering |
| signed_year, signed_date | Source league year and separately verified exact date |
| event_type, event_status | OTC history class and retrospective status |
| market_class | Raw class or inferred same/new-team veteran using previous-year event team |
| role, independent_usage_role | Primary benchmark bucket and separately derived prior-season role |
| draft_year, draft_round, draft_overall | Entry draft attributes; blank when none or unknown |
| term, value_usd, apy_usd | Recorded new term and value for extensions; original deal otherwise; APY identity screened |
| cap_usd, apy_cap_pct | Unadjusted NFL league cap at signing and APY divided by that cap |
| prior_usage_pct, prior_games | Sum of prior regular-season weekly unit share divided by 17; game count is number of source rows, specialist usage is unique weeks /17 |
| actual_signing_bonus_usd | Signing bonus verified from contract notes |
| reconstructed_rookie_signing_bonus_usd | Four equal annual prorated rookie signing charges, summed; require complete matching schedule and no option bonus |
| bonus_share_pct, bonus_cap_pct | Actual or labeled reconstructed bonus divided by contract value or signing cap |
| source_guarantees_usd | Historical database guarantee field; guarantee category can vary |
| fully_guaranteed_at_signing_usd, total_guarantees_usd | Separately supported full/total guarantee amounts; rookie full value uses database guarantee convention |
| rookie_first_cap_hit_usd, rookie_first_cap_year, rookie_first_cash_usd | Retrospective same-year, same-team drafted-rookie ledger cap and cash, potentially updated |
| flags | Verified clauses or unknown detail annotation; no comprehensive clause coverage |
| source_url, verification_url, confidence | Player profile, direct supplementary verification and evidence quality |

VeteranBands.csv and RookieBands.csv
------------------------------------

| Field | Definition |
|---|---|
| position, role | Source group and role; ALL pools drafted positions by slot |
| n, year_mix, market_mix | Count and distribution of retained events |
| apy_median_usd | Median nominal APY across years, unadjusted |
| target_apy_cap_pct | Median signing-year APY share, suppressed below 3 observations |
| p25_cap_pct, p75_cap_pct | Central 50% empirical APY-share interval, n>=8 |
| p10_cap_pct, p90_cap_pct | Empirical tails, n>=20 |
| observed_min_cap_pct, observed_max_cap_pct | Observed sample extrema, descriptive |
| lower_delta_pct, upper_delta_pct | Relative deviation of quartiles from median |
| median_term | Median contract years; fractional median indicates adjacent terms |
| bonus_n, bonus_coverage_pct | Count and share of verified or reconstructed bonus observations |
| median_bonus_usd, median_bonus_share_pct, bonus_target_cap_pct | Median nominal bonus, bonus/total and bonus/signing cap; coverage rules apply |
| latest_n, latest_median_cap_pct | 2026-only sample and median |
| confidence | Data count based confidence; structural limitations still apply |
| median_total_usd, median_first_cap_hit_usd, median_first_cap_hit_cap_pct, median_guarantees_usd | Medians of available total, rookie first cap charge, charge share and source-reported guarantee |

MaddenTargets2026-2055.csv
--------------------------

| Field | Definition |
|---|---|
| year, cap_usd | Audited Madden season and cap |
| position, role, n | Source group, role, evidence count |
| apy_target_usd, apy_low_usd, apy_high_usd | Signing-date median and quartile dollar translations |
| observed_min_apy_usd, observed_max_apy_usd | Translated observed extrema |
| lower_delta_pct, upper_delta_pct | Relative acceptance range deviation |
| typical_term, illustrative_total_usd | Median term and target APY times median term; illustrative only |
| signing_bonus_target_usd | Median normalized verified/reconstructed signing bonus translated at signing cap |
| rookie_first_cap_hit_usd | Projected median rookie first-year cap charge |
| wide_total_limit_exceeded, wide_bonus_limit_exceeded, wide_flat_charge_limit_exceeded | Boolean comparison against audited wide packed limits for these three quantities |
| confidence | Band confidence |

Other CSVs
----------

CapProjection.csv: year, audited cap, rounded compound formula, audited minus formula. AuditedCapInput.csv: source wide run regular opening cap, stage and year. PositionCrosswalk.csv: source group and proposed Madden mapping. Exclusions.csv: reason and excluded row count. TeamCapBenchmark.csv: checkpoint coverage statement and blank unavailable real distribution. RosterIllustration.csv: scenario group, headcount, assumed charge shares per player and aggregate shares. Sources.csv: source identifier, direct reference URL, retrieval date and scope.

See Benchmark.md for interpretation, limitations, source rules and rerun command.
