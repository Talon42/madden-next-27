# Player Progression

Controls how franchise players improve or decline over their careers. The goal is to sustain the approved roster rating distribution across all 30 seasons while allowing performance, age and experience to create realistic individual careers.

## What is in the game now?

The last sealed local installer stage uses the original NPRT003 replacement engine. The currently installed development build uses Trial85 with NPRT010 companions; SIM077 completed a native 30-season structural benchmark. Subsequent IR, injury availability, and footer changes are test-only and await native acceptance. Use the exact candidate-local strict parser, runner, paired runtime and receipt for NPRT010; the canonical reader supports NPRT001–003 archives. See Franchise Experiment History and the current development source overlay under Depth Chart/Research for the precise status. The replacement engine bypasses native automatic PP awards and annual physical regression. Development uses individual learning, experience, workload, performance and age. The corrected annual technical aging and seasonal KPW writeback have passed live save-level parity against the compiled model. Installer staging is a separate state.

- Performance points come from game statistics, position and opponent/team context.
- At scheduled progression checkpoints, the game compares those points with thresholds and applies a fixed attribute gain or loss package.
- Annual physical decline is a separate calculation based on age, experience, position and current overall.
- Training Camp has its own manual development rules.
- Rookie entry quality is controlled by the draft generator, not the veteran progression rules.

These historical native controls can be studied separately. The current replacement engine instead uses compiled controls and the native OVR calculation. There is no separate Player Progression DLL; its runtime is MaddenMods.dll.

## Saved progression and display state

The staged NPRT003 successor retains the 808-byte mechanical header and
216-byte per-player model state, adding a separate checksum-bound
NPDISP02 season-opening display section. The new live companion is
Saves/Progression/<slot>.progression. Legacy NPRT001/002 archives remain
readable under their old .fra.progression names. The display-only tape does
not enter the offline progression model or alter development/aging. The
shared strict reader is Franchise/Simulator/Tools/progression_wire.py.
Compiled storage and archived mechanical parity have passed; native complete
save/load lifecycle testing remains pending.

## Where the native controls live (historical reference)

- PTQB and other PT position scoring tables in StreamedData.db: turn game stats into development points.
- PLLO in StreamedData.db: point thresholds for an award.
- PWRA in StreamedData.db: signed attribute gains and losses for the selected award.
- PYRA in StreamedData.db: annual physical-rating multipliers.
- PRCP and SCWE in DB_TEMPLATES.dat: career stages and scheduled award checkpoints. SCWE is editable in Database/TEMPLATES.SCWE.csv.
- SPAD in StreamedData.db: draft entry ratings. See Database/Research/Draft Class/TECHNICAL.md.

Historical native draft/progression trials and their outcomes are recorded in Franchise/Player Progression/Native Research/README.md and Franchise/Franchise Experiment History.md. The replacement engine bypasses the original automatic progression awards and annual physical decline in its active test profile. Its draft data remains separate.

The central scoring, threshold and package grids are not yet exposed as editable project CSVs. The research CSVs are inspection copies, not build inputs. Do not change these copies expecting a game change.

## Example of how the native system works

An early-career QB rated 70-75 earns the highest award if his counted-game progression score reaches 10. At that checkpoint, the stock PWRA package awards +7 awareness, +2 throw accuracy and +1 stamina. If the score reaches 6 but not 10, his award is +4 awareness and +2 throw accuracy. The game recalculates overall after an award and uses the new rating tier for later awards.

Changing the threshold affects how often players earn a package; changing the package affects how much they improve. Both need to be calibrated against the current league, not just against one player's starting or ending overall.

## More information

- Technical Guide.md: formula/units, calendar verification and controlled validation.
- Tools/README.md: inspect progression flags and compare saved checkpoints without changing game data.
- Franchise/Player Progression/Native Research/README.md: evidence from two historical 30-season runs.
- Franchise/Player Progression/Native Research/Native.md: verified native equations and table mapping.
- Franchise/Player Progression/Native Research/native_levers.csv: indexed control fields and limits.

Keep the established overall formulas and salary tables separate from progression tuning.

## Replacement development engine (test candidate)

Replacement Tuning Guide.md lists the active values, formulas, positional
scales, regression slopes and exactly where to tune them. It is a reference
to the compiled source, not an independently editable game configuration.

The replacement engine is maintained in this feature folder.
Native Research contains historical native tables, formulas, scripts and the
ignored supporting evidence. Replacement Engine contains the alternative
architecture, offline models, decision notes and integration dry run; its
Evidence Data and generated CSVs are excluded from Git. Source contains the
runtime and regression formulas; Tests contains model invariants. Tools/export_replacement_fit.py
reproduces the pinned fit used by Source/ReplacementFit.inc.

Test-only build: Gameplay/Build-Test.ps1 -Release -KickoffPersonnelTrial
-FullbackUiTrial -FullbackSimTrial -FullbackDraftTrial -MarketDeadlineTrial
-ReplacementProgressionTrial. Output: Franchise/Player Progression/Build Output/ReplacementProgressionTrial.
It replaces the existing shared DLL only and uses one generated progression
companion per fresh franchise in MaddenNext27/Saves/Progression. A native
`TestSim.fra` in Saves/Saved is paired with `TestSim.progression`; the existing
companion also contains the cumulative Training Camp display baseline. There
is no additional display sidecar. Renames, overwrites, Save As and recovery
preserve the whole verified pair; directory reconciliation removes only owned
orphan files and leaves predecessor long-name companions alone. See
[Embedded Ledger Format.md](Embedded%20Ledger%20Format.md) for the wire format,
validation and filename rules. Keep the predecessor DLL and receipt for rollback.
Start with a fresh replacement-enabled franchise. Native legacy franchises are not compatible with this test build. Save/load, checkpoint archiving and rename/overwrite behavior have been tested; Trial65 (SIM-034) completed 15 seasons with all 30 archived save/ledger pairs and 971,698 trait cells verified. It remains a provisional comparison parent, not release-approved. Consult the experiment history before promoting any test build.

Offline injury model: the feedback model samples observed in-season PINJ loss
with the corresponding archived workload. This improves modeled durability
without changing Madden's injury settings. See Replacement Engine/Technical
Reference.md and the franchise experiment history for backtest evidence.

Controlled prospective research: see Replacement Engine/Prospective Validation.md
for the candidate and historical protocols. For the current Trial71 offline
forecast, use Tools/forecast.py as described in Tools/README.md. It uses
QB room workload draws by default and exposes Complete as a paired comparator.
See Replacement Engine/Technical Reference.md
for career-flow and leverage entrypoints. See Franchise Audit Technical Guide
for how to select and test a candidate.


## Current approved stage

The historical Trial71 notes above describe the previously validated model. The next installer stage retains the SIM048/Trial76 core and calibration83, with the user-approved pre-elite accrued-practice soft knee and Moderate Career Curve A. These preserve the frozen CDF, physical aging approach, existing attribute allocation and NPRT003 companion format; no global salary or cap reserve and no new athletic-rating outlier screen is enabled. The refined practice pathway uses observed regular-season positional use and recognizes exceptional performance, transferring some extraordinary early learning into earned service-year 3–6 development. See ReplacementModel.h, ReplacementProgression.cpp and the directly matched OfflineModel.cpp bridge. Staging approval does not imply fresh 30-year native validation; require paired annual rollover and long-run audit before reporting that validation.

## Experimental retirement longevity

The approved release applies bounded experimental longevity in Source/RetirementLongevity.h. Stable player/seed selection is confined to the verified native retirement-age/score path, preserving unhealthy and out-of-scope players without modifying ratings, roster or game RNG. Long-run NFL career distribution remains unvalidated. Tools/OfflineModel.cpp shares this model.
