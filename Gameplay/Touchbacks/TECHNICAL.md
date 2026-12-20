# Kickoff touchback mechanism

Patch 6 entry RVA 0x32D60 and caller window at 0x33457 are signature-checked before installing the resolver detour. After the original resolution, the wrapper calls Touchbacks::TouchbackSpot using the pre-spot, down, flags and longitudinal result. The rule targets only standard kickoff touchbacks resolving to the native 20. Normal returns, punts, penalty-displaced tees and other outcomes are outside the filter. Live checking found a punt touchback still at 20. If the guarded hook cannot install, MaddenMods.log reports the status and stock placement remains.

See the [feature settings](README.md) and the [full runtime rebuild](../TECHNICAL.md).
