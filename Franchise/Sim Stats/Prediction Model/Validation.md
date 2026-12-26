Sim-stat prediction validation
==============================

Audit standard: v2.8.1. Trial45-53 mature quick-sim profile only.
150 verified archive seasons extracted; 120 same-profile seasons fit.
Outer full-run holdout: 120 seasons; 20/5/3 (better/tie/worse).
Outer chronological holdout: 75 seasons; 19/6/3 (better/tie/worse).
Independent Trial54 Retry: 15 seasons (2026-2040); 17/7/4 (better/tie/worse).
Tie = MAE difference <= .01 native units. MAE is out-of-sample absolute error,
not deviation from NFL target; pp for rates, native units for yards, plays, counts.
Trial54 OK/X only marks audit-range status of the period mean shown,
not the official per-period audit verdict. No target for TE share.

Metric            Audit goal        Chrono model/base    Skill   Retry actual   Retry forecast 
----------------------------------------------------------------------------------------------------
plays             60.51-64.25         0.177 /   0.188    better  62.626 OK      62.698 OK      
pass_plays        34.33-36.45         0.225 /   0.293    better  35.031 OK      35.118 OK      
rush              26.17-27.79         0.196 /   0.241    better  27.595 OK      27.580 OK      
pass_share        54.73-58.73         0.310 /   0.403    better  55.937 OK      56.011 OK      
cmp               62.58-66.58         0.461 /   0.804    better  64.680 OK      65.030 OK      
ypa               6.84-7.26           0.087 /   0.133    better  6.974 OK       7.057 OK       
ypc               4.23-4.49           0.045 /   0.150    better  4.097 X        4.098 X        
ppg               21.27-23.51         0.439 /   0.584    better  21.451 OK      21.955 OK      
int               2.03-2.48           0.108 /   0.176    better  2.200 OK       2.145 OK       
sack              6.56-7.25           0.224 /   0.239    better  6.545 X        6.596 OK       
third             37.33-41.33         0.594 /   0.838    better  39.773 OK      39.680 OK      
fourth            50.62-56.62         1.475 /   1.465    tie     54.562 OK      54.753 OK      
fourth_try        1.32-1.62           0.054 /   0.067    better  1.473 OK       1.480 OK       
fg                82.15-88.15         0.710 /   0.856    better  85.432 OK      85.498 OK      
puntgross         44.93-49.65         0.170 /   0.169    tie     46.704 OK      46.715 OK      
puntnet           39.57-43.73         0.245 /   0.245    tie     40.351 OK      40.439 OK      
te_share          Monitor             0.846 /   1.515    better  18.499         19.693         
qb4k              5.81-9.69           1.634 /   1.797    better  3.933 X        5.308 X        
qb30              2.75-5.75           1.304 /   1.304    tie     1.800 X        2.950 OK       
rb1k              11.25-18.75         2.291 /   2.213    worse   17.600 OK      16.972 OK      
wr100             5.81-9.69           1.822 /   2.899    better  10.000 X       8.885 OK       
wr1k              16.5-27.5           3.104 /   4.099    better  25.667 OK      25.925 OK      
wr1500            1-4                 1.318 /   1.671    better  4.067 X        4.203 X        
te1k              0-3                 1.098 /   1.098    tie     1.000 OK       2.267 OK       
tackles100        31.5-52.5           3.601 /   3.728    better  29.933 X       29.719 X       
sack10            14.44-24.06         3.425 /   3.425    tie     19.000 OK      18.142 OK      
int5              6-10                2.603 /   2.464    worse   9.533 OK       9.155 OK       
pd15              7.31-12.19          2.927 /   2.751    worse   10.600 OK      9.528 OK       

Strongest chronological gains: rush yards/attempt, completions, INT rate,
WR catch/yard milestones, TE catch share and scoring. Rare threshold counts,
QB touchdowns, 4th-down conversion and punt efficiency remain noisy;
prefer historical baseline or wider uncertainty where skill is absent.
The prospective check freezes all same-profile historical training data before
decoding Retry Post stats; it does not predict future-year rosters or actual
game event sequences, and no game settings were changed. Full errors and
season records are retained in Build Output/PredictionModel/Backtests.json
and Trial54-Retry-Validation-through-2040.json.

The first independent Retry forecast used opening Reg saves only. It is
prospective with respect to fitting and outcome decoding, not a proof of
a 15-year free-running projection. Re-run report.py with --through after
a new verified validation result. All audit limits unchanged.
