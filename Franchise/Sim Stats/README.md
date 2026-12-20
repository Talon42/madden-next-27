Sim Stats
=========

Modernizes quick-sim pace, passing, rushing, scoring and kicking decisions.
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
- Opening coaches have individual run/pass and offensive aggression values.
  Newly generated coaches receive individual philosophies; defensive
  aggression stays at 50.

Customize
---------
Edit Database/TEMPLATES.COCH.csv and matching coach copies as documented
in Database/Research/Coaches/TECHNICAL.md. The native fields are COTR (pass
percentage), COTA (offensive aggression) and CDTA (defensive aggression).
For example, changing COTR from 55 to 60 increases the coach's pass
preference by five points; it does not force exactly 60% passes.
Use Database/_Test Import.cmd to test. Database/_Stage Installer.cmd stages
the reviewed table values.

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

Two full 2026 seasons passed the principal league-level acceptance bands;
retired-player coach creation was verified at the 2027 rollover. Long-run
career stability, fictional coach creation and individual-stat balance remain
separate validation work. Experimental draft and progression settings are
not part of this stage.
