Fullback Removal
================

Start here for the project-wide FB changes. This folder is an index;
the existing systems still own their code, settings and tests. Paths
below start at Madden Mods. There is no separate Fullback Removal DLL.

Opening roster
--------------
Playbooks/Technical Guide.md, Opening roster position reassignment.
The desktop test roster moves the previous fullbacks to TE, RB or RG
using size and attributes, then recalculates their position-dependent
ratings. No natural FB remains in that opening roster.
Playbooks/Tools/reassign_opening_fullbacks.py is the test import.
Existing franchises are not migrated.

Menus and roster rules
----------------------
Playbooks/Technical Guide.md, UI position selector trial.
The desktop test runtime removes FB from position lists and the Roster
Breakdown display. Formation Subs retains the alignment as LEAD.
The internal position ID stays reserved; the roster minimum is zero.
Playbooks/Source/FullbackUiTrial.cpp owns the selector changes.
Team Management reopened in-game after the menu crash fix. Additional
screens still need normal in-game checks.

Played formations and kickoff
-----------------------------
Playbooks/Technical Guide.md describes the personnel and test cases.
The desktop test uses the native kickoff personnel trial. It chooses
the top eligible returner by kick return rating and uses reserve
blockers. The desktop test also uses the revised playbook archive; the three
kickoff layouts keep internal compatibility slots for the resolver.
Do not remove the physical alignment from formations that need it.

Quick Sim
---------
Franchise/Sim Stats/Technical Guide.md, Fullback-free Quick Sim trial.
The desktop test keeps the same play calls and redirects old FB
carries to RBs and targets to RBs or TEs. Its code lives in
Franchise/Sim Stats/Source/AllocationTrial.cpp. Verify live by simming
a week and checking the carry and target entries in MaddenMods.log.
Build and startup passed; full-season statistical acceptance is open.

Draft
-----
Database/Research/Draft Class/Stock.md, Fullback removal and draft supply.
The desktop test reallocates roughly 4 CB, 3 TE, 2 WR and 2 DT prospects
instead of about 11 FB prospects in a 257-player class. Total class
size and rating recipes are unchanged. The table removes the nominal
FB quota and the runtime fallback skips FB if selected. Native
fresh classes only; existing or imported prospects are not rewritten.
Source/NoFullbackDraft.cpp and Tests/NoFullbackDraftTests.cpp own this
guard and its standalone test.

Fantasy Draft
-------------
The native fantasy pool imports the opening club and free-agent population.
Stock FDPL capacity is 2,200; the modern roster needs 2,381 slots. Native
capacity is raised to 4,096 by Database/Tools/template_capacity.py. No
new runtime logic is needed. The full 49-round test reached training camp
and preseason week 1: all 32 clubs had 49 players, all grouped roster
minima met, one K and one P per club, no fullbacks, and every club under cap.
The position filter skips FB and still selects QB, HB, WR and TE correctly.
No change to the stock number of Fantasy Draft rounds. Do not confuse this
with generated rookie draft classes. Further full-season validation is separate.

15-season validation
--------------------
The desktop now pairs this draft with the progression-balance tables
and the revised playbook archive. Full build and startup passed; live
multi-year progression, draft outcomes and played formations are not
yet validated. Start a fresh franchise, save in a new Training Camp
slot and run Franchise/Simulator/Run Franchise Sim.cmd option 5.
The lean mode captures signed rookies at Camp, not the full pre-pick
pool. Use a scouting checkpoint when all 257 generated rows need to
be verified. MaddenMods.log records draft module activation and the
first four times the leftover draw replaces an FB.

The matching development artifacts are:
- Gameplay/Build Output/FullbackDraftTrial/MaddenMods.dll
- Database/Research/Progression/Evidence Data/FullbackFreeBalanceTrial.db
- Playbooks/Test Builds/NoFB Played/GAMEDATA.dat

The database starts from ModernProgressionBalanceTrial.db. Reproduce
with Franchise/Player Progression/Tools/calibrate_modern.py
using --fullback-draft and a new --output path in Evidence Data.
The runtime command adds -FullbackDraftTrial to the existing
-Release -KickoffPersonnelTrial -FullbackUiTrial -FullbackSimTrial
profile in Gameplay/Build-Test.ps1. The desktop rollback files sit in
Gameplay/Build Output/FullbackDraftTrial/Before Combined Install.

Release status
--------------
Desktop trial only. Not staged for the installer. No existing saves
were changed. No editable setting or build step is owned by this
folder other than the fallback source and tests; use the owning guides above.
