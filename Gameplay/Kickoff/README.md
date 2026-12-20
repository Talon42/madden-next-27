# Kickoff tee

Normal kickoffs start at the 35 instead of the stock 30. Safety kicks and touchback placement are unchanged. The shared MaddenMods.dll updates the running Patch 6 game; there are no roster or disk EXE changes.

Set installed MaddenMods.ini [Kickoff] YardLine=30, restart and verify a normal kickoff lines up at the 30. Restore 35 and restart to undo. No new franchise or DLL rebuild is required.

KickoffTee.cpp owns the guarded routine at RVA 0x433C0. It checks the normal and safety signatures before replacing one byte in the -20.0/-15.0 placement float. Research Captures contains the two hash-pinned private snapshots still read by database research. See the [shared runtime guide](../TECHNICAL.md) for the exact rebuild and source-edit example.
