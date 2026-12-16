# Touchbacks

This module changes eligible regular kickoff touchbacks from the receiving team's 20 to its 35 when [Kickoff] TouchbackYardLine=35. It does not move the tee, change punt touchbacks, or implement modern kickoff alignment. The tested punt touchback remained at the 20. Out-of-range or absent settings retain the stock 20.

The module owns its supported-build check, placement filter, guarded resolver hook, and startup result. It refuses to install beyond the startup window; if a requested hook cannot be verified and installed, Gameplay.log reports failure separately from the kickoff tee. See ../Kickoff/README.md for the original research and ../README.md for building and validation.
