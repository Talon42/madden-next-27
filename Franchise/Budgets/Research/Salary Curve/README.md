Salary curve experiments
========================

What we investigated and found
------------------------------

The veteran pilot tested whether realistic cap-normalized demands and position tiers could improve accepted salaries without changing bonuses or terms. Match the same rating and phase, and compute annual value as signed PTSA * $10,000 divided by original term PCON, not remaining PCYL. The experiment used two byte-identical opening fixtures, the same $338.428256M cap and regular-season schedule state, and runtime verification of the experimental QB curve on 11 ratings.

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

Nix-to-Young dropped from a $20.49M AAV gap to $7.00M without lifting either 99 OVR deal. Stroud still earned more than Nix: a base demand is not a forced equal final salary. Darnold changed from 89 to 91 OVR and is not a matched salary comparison; no matched 86-87 signing pinpoints the increase between 85 and 88. Both branches finished under cap with all 32 payrolls reconciled. Median room fell $22.50M to $16.86M, and the 88+ non-specialist free-agent count went from one to zero. Below-53 roster counts fell 15 to 12, but this is not roster-compliance proof without injury and positional minimum data.

Why it matters now
------------------

Importance, age, role and cap limits can affect transactions without necessarily setting a player's base ask. Compare matched cohorts and asks/offers/accepted contracts separately. Don't tune payloads until ratings and roster scarcity are understood. The verified native negotiation mechanics and test results (Database/Research/Budgets/Negotiations.md) are the source for current SADP, accepted deals and experimental caveats. The old V1 local activation/rollback procedure was retired; this is not a release path.

Evidence and reproduction
-------------------------

The above table is the matched signed-deal result. Regular save SHA-256s: control 977e79694fb2aa221802f6f9095399ded107c9f922e1187ec0f6f8d2290799fd and curve 1bc2efe868599dd1d2728c7c0728a189f45d0cda988a8c7b21c7a081bb5d0e67. CoachMarkets (CoachMarkets.csv), PlayerBands (PlayerBands.csv), and SalarySignals (SalarySignals.csv) are smaller earlier historical aggregates, not the current SADP grid or coefficients. The fixed snapshot exporter and its missing dependency were removed. Gameplay's test builder (Gameplay/Build-Test.ps1) still consumes the optional QB/VetAll curve source and offline C++ regressions here; the current installer profile excludes them. For a new apples-to-apples market comparison use matched disposable saves and the read-only market and cap tools (Franchise/Budgets/Tools/README.md).

Still unknown
-------------

One offseason does not establish a league-wide or 30-season market balance, rookie deal economics, or bounded storage across all transaction paths. Match roster ratings, cap and phase, then repeat with new deal routes before interpreting change as systemic.
