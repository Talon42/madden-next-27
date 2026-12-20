# Kickoff touchbacks

A regular kickoff touchback puts the receiving team at the 35 instead of the stock 20. Punt touchbacks, returns and unrelated dead-ball spots are unchanged.

Set installed MaddenMods.ini [Kickoff] TouchbackYardLine=20 and restart. Verify a regular kickoff touchback spots the ball at the 20 and the kickoff tee stays at 35. Restore 35 and restart to undo. No new franchise or source rebuild is needed.

KickoffTouchback.cpp hooks the guarded US Patch 6 down resolution routine. TouchbackRule.h selects qualifying plays and changes only the resulting spot. See [native details](TECHNICAL.md) and the [shared runtime build](../TECHNICAL.md).
