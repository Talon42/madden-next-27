# Kickoff touchbacks

A regular kickoff touchback puts the receiving team at the 35 instead of the stock 20. Punt touchbacks, returns and unrelated dead-ball spots are unchanged.

The modern rule is compiled into the runtime. Change Runtime/Configuration.cpp and rebuild for a controlled test; no installed gameplay INI is required.

KickoffTouchback.cpp hooks the guarded US Patch 6 down resolution routine. TouchbackRule.h selects qualifying plays and changes only the resulting spot. See [native details](TECHNICAL.md) and the [shared runtime build](../TECHNICAL.md).
