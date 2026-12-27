Sim Stats
=========

Modernizes quick-sim pace, passing, rushing, scoring, kicking and player workload distribution.
Played games retain their original logic; coach philosophies may independently
affect played games. No new loose installed files are needed. The approved
implementation is part of MaddenMods.dll and the canonical coach database.

What changes
------------
- Clock event durations: approximately one second longer on average, without
  increasing quarter length or changing overtime rules.
- Completion, turnover and pressure probabilities; passing and rushing gains
  respond to native ratings and field/down context.
- Fourth-down decisions respond to head-coach offensive aggression; field
  goal distance and punt decisions reflect modern NFL tendencies.
- Player opportunities use position and ratings: more realistic QB/FB rushing,
  WR/TE/HB target shares, reserve RB/TE receiving and secondary kickoff returns.
  Positive simulated QB rushing and HB/TE receiving gains are adjusted before
  ordinary native scoring and stat accounting.
- Opening coaches have individual run/pass, offensive aggression and lead
  running-back carry preferences. Newly generated coaches receive individual
  philosophies; defensive aggression stays at 50. Injury mechanics unchanged.

Customize
---------
Edit Database/TEMPLATES.COCH.csv and matching coach copies as documented
in Database/Research/Coaches/TECHNICAL.md. The native fields are COTR (pass
percentage), COTA (offensive aggression), CDTA (defensive aggression) and
CRBT (lead running-back carry preference, 0-100 stored value).
For example, changing COTR from 55 to 60 increases the coach's pass
preference by five points; it does not force exactly 60% passes.
Use Database/_Test Import.cmd to test. Database/_Stage Installer.cmd stages
the reviewed table values.

The quick-sim active-QB injury exception retains an already selected QB for
native temporary codes 10?22 only (out-for-game and longer remain native).
Release installs five policy/reset hooks, without observation-only hooks or
per-event trace logging. `MADDEN_QB_OBSERVATION_TRACE` is an explicit developer
compile-only opt-in for the bounded 64-game/4,096-event trace; the standard
Release build never defines it. Both variants run the same role-policy tests.

Sim engine changes are source-code settings, not INI switches. See Technical
Guide.md for actual parameters, exact native signatures, test results and
worked examples. Build the complete runtime with Gameplay/Build-Test.ps1
-Release before testing or promoting a changed DLL; do not patch mainapp.exe
or existing franchise saves as a substitute.

Folders
-------
Source: guarded native patches and their parameters.
Tests: deterministic arithmetic and native signature checks.
Technical Guide.md: findings, validation and remaining limitations.

The current profile is validated in matched full regular-season simulations.
Long-run record frequency, starter availability/injuries, and generation of
new coach RB preferences across rollover require additional validation.
Experimental draft and progression settings are separate and not included.

Offline season forecasting: Prediction Model/README.md describes the validated
roster-conditioned model and separate native lever screening. It does not
modify the installed runtime or replace in-game validation.

## Defensive philosophy and reciprocal focus

The opening coach data and generated profiles use the bounded defensive focus distribution. High Pass Focus trades run-continuation resistance for fewer clean early pass completions; low focus does the reverse. Neutral 50 preserves native decisions exactly. The balanced policy changes only the first ordinary continuation and bounded completion gate, retaining injuries, play calls, CDTA and existing efficiency tuning. DefensivePolicy.h contains the exact arithmetic and CoachPhilosophyDisplay.h the independent display labels. This user-approved experimental dose has localized branch replay evidence, not proof of long-franchise distribution or strategy dominance. Run Gameplay/Build-Test.ps1 -Release for the x86 mechanics and label fixtures.
