# Kickoff tee

Normal kickoffs start at the 35 instead of the stock 30. Safety kicks and touchback placement are unchanged. The shared MaddenMods.dll updates the running Patch 6 game; there are no roster or disk EXE changes.

The modern rule is compiled into the runtime. Change Runtime/Configuration.cpp and rebuild for a controlled test; no installed gameplay INI is required.

KickoffTee.cpp owns the guarded routine at RVA 0x433C0. It checks the normal and safety signatures before replacing one byte in the -20.0/-15.0 placement float. Research Captures contains the two hash-pinned private snapshots still read by database research. See the [shared runtime guide](../TECHNICAL.md) for the exact rebuild and source-edit example.
