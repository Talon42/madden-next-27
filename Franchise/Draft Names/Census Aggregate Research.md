# Census aggregate name pool research (not adopted)

Question: Can official aggregate names support a varied fictional-background naming model while preserving all NCAA name frequencies? This is independent research. The approved ordered draft-name candidate remains untouched. No complexion or individual race inference, no portrait association, no runtime change.

## Coverage

The 2020 Census name release dated April 14, 2026 contains publicly tabulated aggregate names, not individual records. Data are from the 2020 population, not a 2026 draft-age cohort. It includes 53,615 first names and 156,621 surnames in the official nonnegative adjusted tables.

| NCAA pool | Source slots | Distinct foundations | Exact uppercase coverage | Census-normalized coverage | Unknown slots |
|---|---:|---:|---:|---:|---:|
| First | 41,537 | 4,428 | 37,891 (91.22%) | 38,106 (91.74%) | 3,431 (8.26%) |
| Last | 40,156 | 7,026 | 37,369 (93.06%) | 37,486 (93.35%) | 2,670 (6.65%) |

After the Census-compatible normalization (uppercase A-Z only, recognized family suffix removed for surname matching), first distinct coverage is 3,112/4,428 and surname 5,880/7,026. Original displayed spelling is never modified by this matching. Surname family frequencies are exactly unchanged by the approved suffix candidate; this coverage therefore applies to its underlying foundations. The additional matches from punctuation/space normalization are explicitly distinguished from exact matches. Unknown means no published match, not a demographic group.

The Census methodology removes punctuation/spaces/suffixes, introduces small count noise for privacy, and its published names had at least 100 occurrences in both 2010 and 2020 before noise. This explains missing names, especially rare or newer first names. Race/Hispanic origin self-identification is not skin tone, ancestry, or genetic identity. The names are tabulated separately; no first-surname joint data, age-specific first-name breakdown, or NFL-specific race/origin distribution is supplied. It would be inappropriate to infer anyone's race or determine their names from complexion. Do not build that linkage.

## Hypothetical neutral-overlap design

The existing NCAA occurrence weights p(name) are authoritative and remain unchanged. If independently defined fictional family-background context is ever wanted, use aggregate name-count distributions only, never assign background from a character's appearance or predict individual demographic identity. Every possible name remains shared across every pool, not a hard category label.

For a known aggregate name count vector C and chosen positive synthetic pool shares pi, apply a shrinkage prior q=(C+500*pi)/(sum(C)+500). Start with 65% common/neutral pi and 35% q. Iteratively scale the joint weights so each name row sums to the original p(name), and each fictional column sums to selected pi. Unknown names remain exactly common/neutral throughout; fit known rows to their proportion of the column target. Finally blend at least 50% unconditioned NCAA pool into every fictional pool. This ensures shared support and preserves the total NCAA name marginals mathematically. Use separate first and surname matrices, not inferred individual identities; suffix rates remain governed by existing source weights, not group membership.

A reproducible aggregate-only numerical stress test uses six equal *synthetic* pool weights (not real population percentages). It converged in 9 first-name and 7 surname iterations. Max name marginal error <2e-18, pool marginal error <8e-15. Every name has at least 64% of its neutral draw probability in each pool; max ratio 2.04. Largest distribution total variation from common pool: first6.69%, last4.95%. Unknown names maintain unchanged neutral odds. This is a demonstration of the math, not a recommendation to adopt six identity groups or a claim that the arbitrary smoothing strength is calibrated for football.

## Source provenance

Official Census landing page: https://www.census.gov/topics/population/genealogy/data/2020_names.html
Methodology first names: https://www2.census.gov/library/publications/decennial/2020/c2020br-13.pdf
Methodology last names: https://www2.census.gov/library/publications/decennial/2020/c2020br-14.pdf

Full public nonnegative aggregate tables, downloaded into ignored Build Output/Census Research:
- https://www2.census.gov/topics/genealogy/2020surnames/Names2020_FirstNames_RaceHispanic.xlsx
  SHA256 881e092953c2eac345c4d4adea8df14fab2c892c1046231e2d9be3cd23850033
- https://www2.census.gov/topics/genealogy/2020surnames/Names2020_LastNames_RaceHispanic.xlsx
  SHA256 2e773c7edd934bb340b09be46e5d991b74a65cd63f547c94f80b6e233db462b3

Reproduce with Python standard library only:
python -B audit_census_name_coverage.py

The script validates workbook SHA256, parses all official rows and checks each category sum, computes exact and normalized weighted coverage, and produces aggregate-only diagnostics. It does not output individual or name-level demographic labels, modify DBs, or read any player's skin tone. No runtime adoption.

## Research disposition (held)

An offline six-profile sampler tested three bounded strengths with fixed-point integer constraints: every name slot retains the exact original probability averaged across profiles; all unknown spellings remain common and neutral; all profiles overlap. The 0.65 tilt/50% common candidate has theoretical full first/surname joint TV change bounded below 0.651%, exact affinity 1.000312 vs independent 1.0. It is too weak to justify another runtime seam and 3 MB immutable package. The stronger 0.90 case is still bounded by 1.255% TV. Do not integrate.

Direct historical *fictional* draft-only name/appearance audit (24 banks, 6,168 generated prospects, hold both native A/B classes together in 12 validation folds) also provides no support for appearance conditioning. All 12 held-out groups lost log-likelihood for both fields at every shrinkage. Most conservative shrinkage yielded first -0.00415 nats (95% cluster bootstrap -0.00516 to -0.00311), surname -0.00694 (-0.00838 to -0.00522). No actual modern real players or headshot classification was used. Name/appearance assignment therefore remains independent.

Reproduce:
python -B fictional_profile_candidate.py
python -B audit_fictional_name_appearance.py

Offline Proof.json SHA256 dfef58f90b285680c947339000946a821057fbb536f7e3bee568647d8b6c79d0, candidate pack SHA256 81fbc060c959f93d2c2a067cc1a5fbf7d510eaad6204968f54faa8b329fe9aa0 (research only, not deployed). Historical aggregate audit SHA256 9277b5dad29173781f1b536eae720b7320d1e7f5f7026201ef3c981853f38663. No name labels or per-person demographic prediction exported.

Positional appearance rates were investigated separately using only existing game-coded appearance and positions, not names; see Position Appearance Research.md. It uses a native SPAD SPAI2 data recipe and preserves the independent expanded name tables.
