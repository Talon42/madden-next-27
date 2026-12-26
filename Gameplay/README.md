# Gameplay rules and shared runtime

The standard rules move the kickoff tee and kickoff touchbacks to the 35, give both teams a first overtime possession, use sudden death if the reply ties, and cap the overtime clock at ten minutes. The overtime CPU recognizes tying/winning field goals and goes for it when trailing four to eight. Punt touchbacks stay at the 20. Display, franchise and game rules share MaddenMods.dll; there is no extra gameplay DLL.

[Kickoff tee](Kickoff/README.md) | [Kickoff touchbacks](Touchbacks/README.md) | [Overtime](Overtime/README.md) | [Native builds and editing](TECHNICAL.md)

## Compiled settings

Approved kickoff and touchback rules, overtime and modern AI are enabled by default. No MaddenMods.ini is installed or required; developer tracing and live reload are disabled. Display settings remain separate. To alter these rules, edit Runtime/Configuration.cpp and rebuild the complete runtime.

## Folder guide

Runtime contains the rule registry, startup bridge, default and example settings, diagnostics and shared tests. Kickoff, Touchbacks and Overtime contain each feature's code and evidence. Build-Test.ps1 generates binaries and runs synthetic checks in Build Output. Build Inputs/Legacy Catalog contains the pinned input files for the non-production root manifest. Research Inputs/Salary Curve and Kickoff/Research Captures are private pinned data for dependent roster and progression research. Current runtime diagnostics are in MaddenMods.log.
