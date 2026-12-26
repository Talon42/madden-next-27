Playbook personnel technical guide
==================================

The builder takes the team's original Patch 6 GAMEDATA.dat from
Borderless Window/Game/data0. It uses Python 3, the repository DB8
reader and table codec, and the existing isolated native decoder in
Database/Research/Progression/inspect_coach_rules.py (Capstone and the
local Unicorn and hash-pinned Patch 6 captures documented there).
No game process is opened. Shared decoder inputs are not duplicated.

SETP.EPos is the natural depth position and DPos is the one-based
rank. SPKG overrides these fields for packages linked by SPKF. SETP.poso
is the play's slot. Example in I Form Normal: SETL 3, poso 2 changes
EPos 2 / DPos 1 (FB1). TE2 works in an offline personnel-only example,
but the current policy picks an HB because FB Dive uses that same slot. Geometry,
play art and play instructions are untouched. A shared fallback must
be valid across the base set and every package using it. The builder
checks this before creating a file; it does not silently introduce a
duplicate position/rank in the same lineup.

The tool joins PLRD and PLYL to find designed rushes and PLPD to find
positive-weight receiving options. A designed rush, or a receiving
option in a set already deploying two TEs, requires a spare HB. HB2
is preferred, with another unused HB when HB2 already has a job.
Other cases use PREFERENCE (TE2, TE1, then spare HB). Change that
list and preview to compare assignment counts. A set or package shares
personnel across plays: FB Dive and PA FB Flat cannot pick different
players through these two tables alone. Selecting the best run blocker
from the bench on a proven block-only play needs play-aware runtime
selection and a separate test. This pass never assigns an OL or TE3.
An unsatisfiable set aborts the build.

From Madden Mods, create an offline candidate:

    python -B "Playbooks/Tools/build_no_fullback.py" --output "Playbooks/Test Builds/Context Personnel/GAMEDATA.dat"

Use a new output folder name for each distinct candidate. The builder
will not overwrite an archive. It stores changed playbook members
using the existing raw member format and copies untouched members
byte for byte. That output is larger than stock because it does not
recompress the changed members. The builder checks the new TERF
directory, offsets, length, every edited database, DB checksums, and
the base/package assignments. No roster files or saves are written.

Test installation requires a closed game and a verified backup of
data0/GAMEDATA.dat. Before staging, verify native load, play art,
Formation Subs and reset, base I Form, Jumbo, goal line, special
teams, shortage after injury, and existing manual formation overrides.
Restore the original GAMEDATA.dat to roll back. Uniqueness of symbolic
depth assignments is not proof that the engine will never choose the
same player twice when a depth rank is vacant. Migration of existing
PLSU overrides, menu filtering, player conversion, draft generation
and sim touch allocation are separate work.

Draft and runtime evidence: Database/Research/Draft Class/Stock.md.

Offline coverage
----------------
The builder checked 67 bundled playbook members, 1,471 base sets and
4,426 package contexts. It removes all native FB assignments from
those tables (780 base and 743 package rows, across 66 members).
The trial archive is 5,327,488 bytes. SHA256:
5acd2dd5df93b2a067c55e749fd7835f5e8d390fc721f73a06c978304232a42a

For depth audit, join each (position, one-based rank) to DCHT using
ddep = rank - 1. In the 2026 and 2040 Week 1 checkpoints from
Run-20261220-142010-26918, all newly assigned player slots resolved
in 79,040 affected club/set/package combinations per snapshot.
The 2026 snapshot had 112 additional duplicate-player combinations:
seven clubs had a backup HB assigned at both the converted role and
KR. The 2040 snapshot had none. Avoiding every HB at once is not
generally satisfiable in the shared package tables; forcing HB1
instead made the 2026 result worse. This static archive is research
only: live assignment needs a distinct-player fallback that consults
the actual lineup. Do not stage or install until that guard is tested.

Special teams personnel rule
----------------------------
Select the available kickoff returner by highest raw PKRT without
filtering on natural position. Tie-break equal ratings by player ID.
Do not rotate KR2 into the primary return job. The current test
runtime still has a 30% quick-sim KR2 override; that must be retired
when the position-agnostic ranking is wired in. Just removing the
rotation does not ensure KR1 is the club's highest-rated returner.

For a former FB blocking slot, use the deepest available natural TE
or HB who is not already assigned. Exclude both position starters,
including a starter cross-listed as a reserve. Break equal ranks by
run block rating, then TE, then player ID. Keep punt returner
selection separate. If no eligible reserve is free, leave the trial
unresolved rather than using HB1 or duplicating the returner.

Tools/special_teams.py is the offline policy, Tools/audit_special_teams.py
tests it on the 2026 and 2040 Week 1 depth charts, and
Tests/test_special_teams.py runs deterministic policy regressions.
From Madden Mods, run both with Python -B. The audit pins the
existing sim run described above and reuses the same playbook decoder
as the archive builder. These tools do not change saved or live
depth charts.

The native KR1 had the best available rating on 23/32 clubs in 2026
and 27/32 in 2040. The reserve-only blocker fit 1,440/1,536 kickoff
return lineups in 2026 and 1,472/1,536 in 2040, plus 3,136/3,136
coverage/other lineups each year. The remaining 96 and 64 kickoff
lineups need reallocation of already-assigned personnel. Even with a
free blocker, the newly chosen returner can occupy some other native
slot; reserve the returner first and resolve the full lineup by
player ID. The audit excludes ball-handling contexts and did not
identify a punt-return lineup with an FB blocking slot in this
subset. No live changes or installer staging.

Retire FB: scope and first UI trace
----------------------------------
The release requirement is no FB entry in current game screens or a
newly created player, not a blank name or a global rename to TE.
Keep the numeric enum value reserved at the storage boundary so the
other positions and legacy save layouts do not move. The opening-roster test now goes first. Full retirement still
requires menu and game-role changes before draft exclusion.

A read-only scan of installed UIS_GRP_ALL, UIS_GRP_POPUPS and the
front-end/common/in-game/game-model UI libraries found an explicit
FB label in UIS_GRP_ALL member 3/30. That scene has a Fantasy Draft
position chooser: string 273=QB, 274=HB, 275=FB, 276=WR, 277=TE,
followed by the grouped position list. It is not a generic static
text replacement. Scene SHA256:
1a0f67b1a9a03ea2ee741b7e2adfcbd1d51397ee111d41df6b05d20c58a7c88a.
The string's literal has four scene references, including the
sequence of grouped position labels at 0xC9968. The selection route
must skip the original FB entry and preserve WR/TE filter routing;
simply deleting that string or shifting every index is unsafe.
The scan did not prove that the other screens are clean: some render
the position returned by native code rather than a local FB label.

Step 1 coverage must include roster and depth chart lists, player
information and career stats, Edit/Create Player pickers, formation
subs and personnel packages, transactions/free agency, scouting and
both native and fantasy drafts, and the played/quick-sim selectors.
For each list verify no selectable FB row, exact HB/WR/TE routing,
and normal back/cancel behavior. For lineups verify 11 distinct
eligible IDs with injuries and manual PLSU overrides. A UI-only
change does not satisfy the game-role portion of this step.

The special-teams selector is still an offline prototype. A test
matching the full unit while preserving native role eligibility,
protecting HB1/TE1 and reserving the top KR resolved 1,328 of 1,536
kick-return contexts in each of the 2026 and 2040 snapshots; the
other 416 combined could not produce an all-distinct unit via that
conservative matching. Do not deploy a callback that fills those
by putting starters into the former FB blocking slot. The independent
offline archive remains uninstalled.

Before retiring the draft position, close both the nominal quota
and random leftover-generation paths. The older quota probe
predates the decision to leave replacement allocation open.

Kickoff-specific reserve fallback
---------------------------------
For kickoffs only, try backup TE, then backup RB, LB, OL. Prefer the
deepest available rank within each group; use run blocking to break
equal-depth ties. Protect listed natural starters, including MLB2 in
two-inside-linebacker fronts. Reserve the best available KR first.
Do not use this blocking rule on fake punts or other ball-handling
slots. Punt-return selection and the non-kickoff blocker policy are
unchanged.

The full-unit offline audit on the same 3,072 kickoff cases improves
from 2,656 complete lineups with TE/RB only to 2,688 with the expanded
order. All 32 newly resolved cases used a backup linebacker; no backup
OL was needed in these snapshots. The other 384 still fail the full
lineup check. For 352 of those, every slot had at least one candidate
but the slots competed for the same IDs. The remaining 32 had an
ordinary native MLB or HB slot with no available candidate after
reserving the returner. Wider blocker eligibility alone does not
fix that. The complete-match check is still offline.

Complete kickoff unit assignment
--------------------------------
The joint resolver keeps a valid ordinary lineup where possible.
Otherwise it reserves the top available kickoff returners, orders the
former FB blocker candidates TE/RB/LB/OL, and reassigns competing
ordinary blocking slots together. It prefers each ordinary slot's
native assignment before same-position and cross-position reserves.
It can use a healthy natural reserve absent from its regular depth
list as a final fallback. A cross-listed former FB1 is not treated as
a starter unless that player also starts at a real position. No
starter becomes the former FB blocker. Kicking and non-kickoff roles
are not broadened by this fallback.

All 3,072 reference units (48 contexts by 32 clubs by two saved
seasons) resolved to 11 distinct available players. This is up from
2,688; the 384 rescued units include Safety Kick Return for a club
whose listed reserves reused the same player at several OL ranks.
The covered contexts are Kick Return Normal, Kick Return Onside
Return and Safety Kick Return Normal. The audit reads actual lineup
IDs and verifies top available KR, distinctness and protected
starters. It does not validate native application to a live game.
Neither the test build nor draft data was edited.

Played kickoff test runtime
---------------------------
Source/KickoffPersonnel.h is the native implementation of the
offline unit solver. The test fixture replays the three distinct
role layouts against each club in both saves (192 exact outcomes,
covering the 3,072 repeated playbook contexts). The live trial is an
opt-in build of the existing MaddenMods.dll; the normal release build
does not include the trial. No archive or save editor is involved.

From Madden Mods, build the test version:

    PowerShell -File Gameplay/Build-Test.ps1 -Release -KickoffPersonnelTrial

Set TEMP and TMP to an existing work directory under F:/Madden 05
before starting the toolchain. The build writes to
Gameplay/Build Output/KickoffPersonnelTrial. For native policy replay,
run the following fixture utility, compile Tests/KickoffPersonnelTests.cpp
as x86 C++17 with /EHsc, then pass the resulting fixture to the test EXE:

    python -B Playbooks/Tests/kickoff_replay_fixture.py "Playbooks/Test Builds/Native Kickoff/fixture.txt"

The native working lineup source is the played formation call at
RVA 12E0F5. The trial matches only the three verified position/rank
layouts before considering replacements. It reads game-active players,
their roster ratings, depth, and the native availability callbacks.
A mismatched unit, any uncertain input, or no complete solution keeps
the stock lineup. It writes player IDs only in the 11-slot game
scratch list; it does not write player, depth-chart, or save tables.
MaddenMods.log reports the selected KR1 and number of changed IDs or
the first guard that kept the stock unit.

The desktop trial has the existing DLL replaced in place with the
matching local installation receipt. Restore both files together from
Playbooks/Test Builds/Native Kickoff/Before Kickoff Trial with Madden
closed to roll back. The broader static archive is not installed,
nor is the retired-position UI or draft change. Quick Sim is
unchanged. The compiled policy passed all 192 replays and the full
runtime regression suite. In-game confirmation is still required:
receive a kickoff in a played franchise game using Kick Return Normal,
then verify the game log and the personnel on the field. Separately
check onside and safety kick returns before considering any release.

Opening roster position conversion
----------------------------------
The desktop trial now contains no natural FBs in the 32 current
clubs or free agency. Historic clubs and existing saves are excluded.
Tools/reassign_opening_fullbacks.py is a narrowly scoped test import.
It reads both live roster mirrors and previews without writing.
From Madden Mods, with Madden closed, the command with --apply backs
up and updates only DB_TEMPLATES.dat and DB_TEAMS.dat. It does not
regenerate the installer stage. The test is against the existing
desktop opening roster and refuses unexpected counts or mirror drift.

Height is in inches; weight is the stored PWGT plus 160 lb.
Over 275 lb and either SPD <=65 or CTH <=50 goes to right guard.
Otherwise, 72 inches or taller goes to TE and shorter goes to RB.
Only Patrick Ricard qualifies for OL (305 lb, SPD 63, RG 71 OVR).
British Brooks (71 in, 225 lb) is the only RB (64 OVR); 17 go to TE.
For example, Robbie Ouzts at 274 lb remains a TE, and Kyle Juszczyk
recalculates from 92 FB to 85 TE. The rule is for this test roster,
not a new rule for the roster converter or draft.

The test recalculates position-derived Overall and tendency, updates
club importance where the room changes, and refreshes 17 existing
destination depth slots. Legacy FB depth keys remain populated as
compatibility roles for stock formations and Quick Sim. Neither the
menus nor draft generator are changed by this trial. Start a fresh
franchise to see the new positions. Use the import's printed backup
receipt to restore both archives with Madden closed.


UI position selector trial
--------------------------
Source/FullbackUiTrial.cpp removes FB from the visible position
selectors in Depth Chart, Create/Edit Player, Player Management,
the roster and injury screens, Player Progression, retired players,
coach position preferences, rookie scouting and Combine, restricted
and unrestricted free agency, Draft Preview, NFL Draft, Fantasy Draft,
Sign Draft Picks, Trade Player and Trade Block. Each verified screen
receives the correct shorter list and maps visible ordinals back to
stock IDs. Native HB/WR/TE, ALL, TARGETS, DRAFTED and other sentinels
keep their meaning. No game-wide renumbering. Pure stat-category
menus (Passing, Rushing, etc.) have no FB filter to change.

The router takes VM argument values as its second argument and
call metadata as its third. The adapters only translate the VM
values and preserve metadata untouched. Team Management uses
this convention on opening as well as when changing filters.
verify_ui_routes.py pins the native stack loads for these commands.

Formation Subs displays LEAD on the physical backfield assignment,
not FB as a roster position; all eleven field positions stay usable.
The player info overlay shows the occupant's real natural position,
which is no longer FB on the opening roster. The Fantasy Draft
summary is separate from its chooser. Its patched scene only hides
the retired FB summary's five text pieces and leaves other summaries
untouched. Roster Breakdown has its own fixed eighteen-way
render switch, including TOTAL. For the same fingerprinted scene
in groups 3/18, 4/10 and 7/4, the FB case jumps to the existing
no-row continuation. The renderer moves WR through DE up one display
slot, and blank startup templates prevent the obsolete TOTAL1/00 text
from showing through. The now-unused ninth left row's independent four
white border quads (native translation 197,488) have zero vertex alpha.
Only the sixteen outline color alpha bytes are changed; the black fill,
mesh coordinates, neighboring outlines, right column, live totals and
native counts remain unchanged. The original archive
remains on disk.

Roster validation's exact and grouped FB floors already read zero for
both the roster total and availability in the desktop DB_TEMPLATES.dat
(PLPS and DRPS, PPIR/PPIA). The existing NoFB division guard remains
active. The change did not touch draft generation, game rules,
existing saves, or the installer stage. The existing TestSim save
still contains real FB records; the trial does not falsify them or
silently discard those players. Until draft generation is addressed,
real new FB records can also remain visible on player cards.

From Madden Mods, use the existing regional Patch 6 runtime toolchain:

    PowerShell -File Gameplay/Build-Test.ps1 -Release -KickoffPersonnelTrial -FullbackUiTrial
    python -B Playbooks/Tests/verify_ui_routes.py

The build writes Gameplay/Build Output/FullbackUiTrial/MaddenMods.dll
and runs the native mapping tests, real Fantasy Draft scene test and
baseline regression suite. It is not included in a default release
build. The desktop rollback pair of the prior DLL and local receipt is
in Playbooks/Test Builds/Native Kickoff/Before Fullback UI Expanded Trial.

Verified: the expanded DLL loads through the ordinary desktop launcher
and reports fullback-ui-test ACTIVE in MaddenMods.log. This verifies
startup, exact byte signatures and registration, not navigation.
Live acceptance requires a new franchise and an on-screen pass:
HB -> WR -> TE and reverse, including correct player identities;
Fantasy Draft summary and DRAFTED; late-round selection and sign
picks; a normal season boundary with no FB requirement; induce a
separate legitimate shortage and verify the CPU Sign prompt remains.
Use a copied older save with true FBs as a positive control for legacy
player data; do not alter the original. Older duplicate asset scenes
for View, Release and Sign have no verified callable routes and were
not patched independently.

Played personnel archive trial
------------------------------
Build with --retain-kickoff-roles and a new output path:

    python -B "Playbooks/Tools/build_no_fullback.py" --retain-kickoff-roles --output "Playbooks/Test Builds/NoFB Played/GAMEDATA.dat"

This candidate uses the same Patch 6 GAMEDATA.dat as the desktop test
base. It replaces 716 SETP and 743 SPKG position/rank rows across
50 playbook members. DB table extents and all unrelated table bytes are
preserved. Untouched archive members retain their encoded bytes.
The 4,871,296-byte archive SHA256 is
890817ab6973cb72e987efb7560ee66ebcef986dfc8ea7c7d78213c5064de641.

The entirely static archive is incompatible with the played kickoff
allocator: replacing its three layouts prevents the allocator from
recognizing them. Retain the stock Normal, Onside Return, and Safety
Kick Return layouts across the 16 applicable books. Their 48 contexts
retain 64 internal compatibility slots to preserve the allocator.
No retained slot is shared with another formation or package. All
other FB depth role assignments are removed. Formation Subs displays
LEAD; native player position is not renamed.

In the 2026 and 2040 franchise snapshots, each of 77,504 non-kickoff
edited club/context combinations gained no duplicate player IDs, and
all replacement depth ranks resolved. The reference allocator found
11 distinct players for all 1,536 kickoff cases in each snapshot.
This verifies saved depth assignments, not live injury fallback.
Franchise team IDs in those snapshots were 0..31; the separate
Exhibition/template TGID 32 is outside the existing kickoff runtime
guard and needs its own test.
