# Gameplay rules and shared runtime

The standard rules move the kickoff tee and kickoff touchbacks to the 35, give both teams a first overtime possession, use sudden death if the reply ties, and cap the overtime clock at ten minutes. The overtime CPU recognizes tying/winning field goals and goes for it when trailing four to eight. Punt touchbacks stay at the 20. Display, franchise and game rules share MaddenMods.dll; there is no extra gameplay DLL.

[Kickoff tee](Kickoff/README.md) | [Kickoff touchbacks](Touchbacks/README.md) | [Overtime](Overtime/README.md) | [Native builds and editing](TECHNICAL.md)

## Customize

In the installed MaddenMods.ini, change a key and restart. The repository reference defaults are in [Runtime/Gameplay.release.ini](Runtime/Gameplay.release.ini).

| Section / key | Default | Choices |
|---|---:|---|
| Kickoff / YardLine | 35 | 30 stock; 35 modern |
| Kickoff / TouchbackYardLine | 35 | 20 stock; 35 modern kickoff only |
| Overtime / Enabled | 1 | 0 stock; 1 modern |
| Overtime / ModernAI | 1 | 0 stock AI; 1 modern AI with modern overtime |
| Overtime / Trace | 0 | Development-only; release has no trace facility |
| Development / LiveReload | 0 | Development-only; restart normal builds |

Example: change TouchbackYardLine=35 to 20 and restart. An untouched kickoff downed in the end zone should spot the ball at the 20. The tee should still be at 35. Restore 35 and restart to undo. No franchise restart or DLL build is needed.

## Folder guide

Runtime contains the rule registry, startup bridge, default and example settings, diagnostics and shared tests. Kickoff, Touchbacks and Overtime contain each feature's code and evidence. Build-Test.ps1 generates binaries and runs synthetic checks in Build Output. Build Inputs/Legacy Catalog contains the pinned input files for the non-production root manifest. Research Inputs/Salary Curve and Kickoff/Research Captures are private pinned data for dependent roster and progression research. Current runtime diagnostics are in MaddenMods.log.
