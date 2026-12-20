# Player Progression

Controls how franchise players improve or decline over their careers. The goal is to sustain the approved roster rating distribution across all 30 seasons while allowing performance, age and experience to create realistic individual careers.

## What is in the game now?

The original Madden scoring and development system is active. The NEXT calendar correction is configured in the editable database and applies to new franchises. It awards after preseason Week 3, regular Weeks 5/11/18, and the aligned playoff boundaries; scoring and development tuning are separate.

- Performance points come from game statistics, position and opponent/team context.
- At scheduled progression checkpoints, the game compares those points with thresholds and applies a fixed attribute gain or loss package.
- Annual physical decline is a separate calculation based on age, experience, position and current overall.
- Training Camp has its own manual development rules.
- Rookie entry quality is controlled by the draft generator, not the veteran progression rules.

These systems interact but can be tuned separately using native database tables. There is no independent Player Progression DLL or installed file.

## Where the controls live

- PTQB and other PT position scoring tables in StreamedData.db: turn game stats into development points.
- PLLO in StreamedData.db: point thresholds for an award.
- PWRA in StreamedData.db: signed attribute gains and losses for the selected award.
- PYRA in StreamedData.db: annual physical-rating multipliers.
- PRCP and SCWE in DB_TEMPLATES.dat: career stages and scheduled award checkpoints. SCWE is editable in Database/TEMPLATES.SCWE.csv.
- SPAD in StreamedData.db: draft entry ratings. See Database/Research/Draft Class/TECHNICAL.md.

The first joint draft/progression test candidate is installed in the desktop test build only. It changes SPAD bounds, PLLO positive thresholds and PWRA positive awareness gains using Tools/calibrate_candidate.py. The first 30-season test is complete. Rookie entry quality and offensive-line ratings improved, but QB and other positional development are not ready for release. Native quick-sim statistical output is a confounding input to progression; see the research audit before further calibration. The installer stage still contains the verified calendar correction and stock scoring/development data.

The central scoring, threshold and package grids are not yet exposed as editable project CSVs. The research CSVs are inspection copies, not build inputs. Do not change these copies expecting a game change.

## Example of how the native system works

An early-career QB rated 70-75 earns the highest award if his counted-game progression score reaches 10. At that checkpoint, the stock PWRA package awards +7 awareness, +2 throw accuracy and +1 stamina. If the score reaches 6 but not 10, his award is +4 awareness and +2 throw accuracy. The game recalculates overall after an award and uses the new rating tier for later awards.

Changing the threshold affects how often players earn a package; changing the package affects how much they improve. Both need to be calibrated against the current league, not just against one player's starting or ending overall.

## More information

- Technical Guide.md: formula/units, calendar verification and controlled validation.
- Tools/README.md: inspect progression flags and compare saved checkpoints without changing game data.
- Database/Research/Progression/README.md: evidence from two historical 30-season runs.
- Database/Research/Progression/Native.md: verified native equations and table mapping.
- Database/Research/Progression/native_levers.csv: indexed control fields and limits.

Keep the established overall formulas and salary tables separate from progression tuning.
