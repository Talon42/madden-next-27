Madden NEXT 27 mod guide
========================

Start here to find a feature's settings, source code and research. All paths below are relative to Madden Mods.

Common tasks
------------

Double-click Mod Menu.cmd in Madden Mods.

1 - Open this guide.
2 - Validate the currently staged installer catalog without installing.
3 - Build the launcher, developer tools and unnumbered setup from staged mods.
4 - Build and test the complete shared MaddenMods.dll without starting Madden.
5 - Compare the runtime build and release fingerprints.
6 - Open the installer build output folder.
7 - Open the numbered installer releases folder.
8 - Package the next numbered installer (set Installer_Source/InstallerReleaseVersion.txt first).
9 - Stage database changes for the next installer.
0 - Import database changes into a closed test game.
Q - Quit.

Use 0 for a local CSV test; use 9 to stage confirmed data changes, then 2 to validate and 8 when a new numbered installer is needed. For native code edits follow the owning feature's guide, use 4 to build the entire runtime, and only promote verified outputs. A build by itself does not change the installed game. All manual testing, release and rollback procedures are explained by the owning feature.

Feature guides
--------------

Display and resolution: Borderless Window/README.md
Xbox controls and menu icons: Controller Config/README.md
Artwork: Artwork/README.md
Gameplay rules: Gameplay/README.md
  Kickoff: Gameplay/Kickoff/README.md
  Touchbacks: Gameplay/Touchbacks/README.md
  Overtime: Gameplay/Overtime/README.md
Startup videos: Startup Videos/README.md
Modern player roster: Rosters/README.md
  Import and rerate a new roster: Rosters/RERATE.md
Playbooks and formation personnel: Playbooks/README.md
Fullback removal across systems: Fullback Removal/README.md
Raw game tables and imports: Database/README.md
Franchise overview: Franchise/README.md
  Budgets and salaries: Franchise/Budgets/README.md
  Player progression: Franchise/Player Progression/README.md
  Depth charts: Franchise/Depth Chart/README.md
  Edit Player: Franchise/Edit Player/README.md
  Historical records: Franchise/History/README.md
  Owner Mode: Franchise/Owner Mode/README.md
  Schedule: Franchise/Schedule/README.md
  Sim stats: Franchise/Sim Stats/README.md
  Simulator: Franchise/Simulator/README.md
Draft classes: Database/Research/Draft Class/TECHNICAL.md
Progression: Franchise/Player Progression/Native Research/README.md
Installer build: Installer_Source/README.md
Mod manifests: MOD-MANIFEST.md
Project development rules: AGENTS.md

How to read a game change
--------------------------

- Archive / member: data0/DB_TEMPLATES.dat is a container; member 5 is one database inside it.
- Table / field: STAD.SCAP is the stadium capacity field. Edit the authoritative CSV or source, not an arbitrary installed archive.
- Byte offset / RVA: a file offset starts at the beginning of a file; an RVA is relative to the loaded program in memory. They are different.
- SHA-256: a file fingerprint that verifies an expected input or output. Never blindly change a recorded hash to bypass a check.
- Build Inputs: verified assets and source files needed to build. Do not delete them just because they are excluded from Git.
- Build Outputs: generated files; retain only what is required for the supported workflow.

The installer guide explains the authoritative staged catalog and how to build and verify it. The feature guides explain editable values and code changes. Research documents cover findings, not a second installation or editing workflow.
