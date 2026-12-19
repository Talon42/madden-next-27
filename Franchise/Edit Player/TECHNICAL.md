# Franchise Edit Player

> Development chronology; old pending tests and trial instructions are preserved as evidence, not release steps. See the [feature guide](README.md) for current status.

Start with [current status and finish criteria](INSTALLER-HANDOFF.md). The
chronological notes below retain earlier experiments, including failed ones;
they are not instructions for the current preview.

Goal: add the built-in PC player editor to Franchise Player Management and
remove the inactive bottom Edit entry from the main-menu roster popup, without
changing the working upper Edit entry. Start with equipment and appearance,
then verify native bio, position, and ratings behavior separately. No direct
save-file editing, no scratch installation, and no installer changes until a
live test succeeds in the main MaddenNext27 test build.

## Starting evidence

- Jacob's PC Player Management screenshot shows an Edit shortcut on the tab bar
  and two popup entries labelled Edit. The upper popup entry opens the editor;
  the bottom entry does nothing in his test. Equal labels do not prove equal
  native actions. Identify their command IDs before removing either row.
- The native editor exists in non-Franchise Roster Management. Do not assume
  passing its visibility condition makes Franchise writes safe: the editor
  must open the live Franchise player ID and table, not the front-end roster.
- A [contemporaneous PC review](https://www.tweaktown.com/gaming/2130/madden_nfl_2005_pc_review/index.html)
  reports Franchise editing absent. The [Madden Amp source](https://github.com/keylimesoda/MaddenAmp)
  supports many 2005 roster and franchise fields; it is a field reference, not
  proof of the native editor route. See [PC equipment notes](../../Database/Research/Rosters/Appearance.md).

## Acceptance

One functional Edit entry in each intended popup. Open the correct player from
Franchise, cancel without changes, then make a single gear change and verify it
survives the game's normal save and reload. Verify the standalone roster stays
unchanged and no unrelated player, contract, or roster slot was touched. Verify
the regular Roster Management editor still opens. Do not alter the user's
working franchise file for validation.

## Shared Player/Team Management scene

Both requested Franchise entry points are required: one Edit command in the
right-click player popup and a separate Edit button in the top Team Management
action row. Both must open the same selected-player editor. Keep the existing
active actions. The Franchise top row already extends almost to the right
edge at the tested resolution, so sizing and hit boxes must be verified as
well as adding the action. The standalone Roster Management popup should keep
the upper working Edit and lose only the dead bottom duplicate.

Read-only scan of the installed UITERF archives found all candidate screens in
data0/UIS_GRP_ALL.dat (zero-based group/member):
- 7/14 is shared Team/Player Management. String IDs 217–227 and 228–238
  repeat the full Franchise action set without Edit; IDs 262–272 are the
  corresponding uppercase Franchise labels. Standalone roster Edit labels
  already exist as IDs 245 and 279. Only one title-case Edit string exists
  in that action group, so the dead visual duplicate may be a repeated
  menu item or dispatcher entry rather than a second text asset.
- 7/17 is Create-Edit Player with an Equipment tab.
- 7/10 is a separate Edit Equipment scene. It is not known whether the inert
  popup action was meant to open it; do not remove this entire editor.
- 4/6, 4/9 and 4/25 also name Edit Player; 4/25 explicitly refers to rookies.
  Do not repurpose the rookie path as the general Franchise editor.

The label sets are identified, but the exact menu action IDs, eligibility
checks, and live Franchise write destination have not yet been confirmed.
The live game and any saved franchises remain unmodified.

## Route verification before changing the menus

Group 4/member 9 contains a separate View Roster / Edit Player screen with
Franchise-related labels (cap room, cap penalties, holdout, and Pro Bowl).
Both labels are referenced by scene objects, not just present in the string
pool. That is a candidate route, not evidence that it is reachable or saves
to the active franchise. The scene help describes information, appearance,
build, equipment, and attributes. Group 7/member 17 contains the matching
five editor tabs, including a Ratings tab, but also contains create-player
prompts and roster/cap checks; routing to the editor must preserve edit mode.

The repeated action-label references in group 7/member 14 lead to scene
objects with transforms and typography. Those offsets are not command IDs.
Changing an Edit label alone would not add the action or remove only the
inert popup row.

Read-only baseline first: in the main test install, open standalone Player
Management with a selected player. Compare the upper working Edit, the
bottom inert Edit, and the top Edit; after each editor opens, cancel without
saving. Record whether the selected row and route agree. Then use a new
disposable franchise save in that same install to compare identity and
database context before wiring or enabling writes. Start with equipment;
validate normal save/reload separately. No scratch installation is needed.

Baseline confirmed in game: the top-row Edit opens the standalone Player
Management editor. The upper right-click Edit also works; the bottom
right-click entry is inert. No changes were saved during this comparison.

Read-only inspection of the running Patch 6 build confirmed that the UI sends
actions through native selector tables. The known Depth Chart action handler
at VA 0x658090 is called by several screen-level wrappers, including the
selector at 0x651620 (selector 19) and wrappers at 0x6425AB, 0x64A360, and
0x67348B. That shared dispatch explains why a scene-only label patch is not
enough. These are diagnostic anchors, not Edit command addresses. Verify the
Edit selector/action and active roster destination before enabling either
Franchise button or removing the standalone duplicate.

## Automatic Standalone Trace

The original selector at 0x651620 did not observe standalone Edit. The
Rosters dispatcher at 0x64A1A0 did: its selector 14 reaches 0x62AB70
(Player Management), and selector 17 reaches 0x64A110 (Create-Edit Player).
The top-row Edit and the upper right-click Edit both transition from selector
14 to selector 17, with handled initialization 0x80000001. Cancel returns
through editor command 0x80000002; no changes were saved. 0x66 also occurs
during menu initialization and is unhandled by this native dispatcher, so do
not treat it as a unique edit action. The actual click routing is above that
dispatcher. The trace runs automatically (no hotkey), is development-only,
and is capped. It reports only selector, command, result, and timestamp.

## Franchise route and editor transaction

The final standalone right-click row produced no editor initialization.
The shared Team Management asset is byte-identical in Rosters 7/14 and
Franchise 16/7 (SHA-256 0B02DDAABAAA6D827195B5959BBFD16CA3F5CF2A3C99A6792456FB0031A3D455).
Franchise 16/7 has a separate root dispatcher (VA 0x673340, selector 7)
that reaches the same native screen handler at 0x62AB70. This explains the
lack of new Rosters dispatcher events while the Franchise popup was open.
The full editor asset is not in archive group 16. Group 16/member 17 is
not the same UI. Do not redirect to it merely because Rosters uses slot 17.

The native editor controller (VA 0x64A110) passes a byte argument to
initializer 0x64C490. A zero argument follows the create setup; a nonzero
argument follows the existing-player copy path at 0x64B1B0. The latter
reads the selected player using 0x570A10. The close routine at 0x64CE10
only calls into the commit path at 0x64C5D0 when its staged-save flag is
set. That commit routine also asks 0x570A10 for the active selection.
Opening in edit mode is not enough: verify that the selected player ID
and active league database are stable across the full screen round-trip.
Implement a cancel-only bridge first and keep Done disabled until the
scope of the native write and normal franchise persistence are verified.

## Exact shared-script routing

The bytecode already includes explicit cross-group transitions. The
Create route at 0xAD4B2 passes mode 0 to Rosters group 7 scene 17; the
Edit route at 0xAD506 passes mode 1 to that same scene. Both sequences
contain the explicit packed 7/17 target twice. The earlier observation
that Franchise group 16 does not contain this scene does not require
cloning or aliasing a group-16 asset; reuse the existing cross-group route.

Two 11-row Franchise top action initialization blocks start at 0xAD661
and 0xAD79B. The seven-row standalone block starts 0xAD924 and has one
explicitly initialized Edit row (position 7); the dead eighth visual row
does not have a second entry here. The 11 uppercase popup labels are in
the separate block 0xAE0D6 through 0xAE194. Do not replace existing actions,
insert bytes into the packed asset without verified relocation, or remove
the working row to hide the duplicate.

Local/verify-menu-routes.py validates the installed archive hash,
byte-identical shared assets, exact create/edit transition bytes,
row counts, and label locations. It passed against the main test build
without writes. Native list insertion and click dispatch still need a
verified adapter; neither menu nor any save is currently patched.

### Relative branch verification

Decode each case entry as a 13-byte instruction sequence. Its target is
the address immediately after the case opcode plus the signed displacement
embedded at byte 8. This verified the standalone list case 7 at 0xAD39F
branches to the edit-mode prelude at 0xAD4D3; case 8 at 0xAD3AC branches
to a separate block at 0xAD527. Franchise uses a different eleven-case
dispatcher starting at 0xAC946, with case 11 (Progression) at 0xACC53.
The Franchise frame is not the same as the standalone frame: the comparable
prelude uses different temporary indices. Do not jump from the Franchise
case directly into the standalone prelude. New case 12 needs a compatible
local-frame adapter, correct branch relocation, and successful Cancel/return
before a native save can ever be enabled.

## Preview packaging regression

The first right-click canary crashed when opening Team Management, before
an Edit click. The exception at RVA 0x2E0715 tried to dereference
0x44444446; the scene pointer fields contained 0x44444444. Those bytes
match the beginning of the literal-only packed stream. It was 728,411 bytes
for a 719,360-byte scene. The loader apparently treated it as raw because
the encoded payload was larger than the decoded size.

The second preview uses backreferences and verifies exact decompression:
161,584 packed bytes for the same 719,360 decoded bytes. Only Franchise
group 16/member 7 differs after archive readback. The test archive SHA-256
is 4304CB56DAAABA5252CD8D57E5D3FB710EC49F151C89820D1FF977CB79FB82B5.
The combined guard/capture DLL SHA-256 is
C0DB8559359C059F43E5AC3FDC7458FCE7325A1741B61F0042E9A2E44A1441A9.
Both were installed in MaddenNext27 for manual verification. Stock UI/DLL
backups remain in Local/BeforePopupPreview. The salary roster was checked
unchanged. No installer work or existing save edits. No hotkeys.

Second in-game test: both archive methods crashed at VA 0x6E0715 before
menu entry, reading 0x44444446. The backreference-encoded file was smaller
than its decoded output, so the oversized-payload hypothesis is ruled out.
Both previews began with a different type-5 block header from stock.
That difference is a lead, not a diagnosis. Rolled back UI and Gameplay.dll;
both now match the exact pre-preview hashes. Do not reinstall either
candidate. Prefer testing the native archive loader separately, or patch
only an already-decoded scene and retain stock archive bytes.

## Dual-group in-place label diagnostic (Patch 6, development only)

The earlier 16/7 returned-copy test left Breakdown visible. Its loader log
did not establish popup ownership. An [Operation Sports discussion](https://forums.operationsports.com/forums/forum/football/madden-nfl-football/madden-nfl-football-pc/madden-nfl-football-rosters-and-draft-classes/907367-allow-me-to-have-a-creation-fictional-draft-class-player-list-join-in/page7)
also reports missing Franchise editing but supplies no verified PC menu route.

Local/Build-LabelTrace.ps1 builds LabelTrace.cpp with the standalone
MenuTrace observer. With Madden closed, the sole test target is
MaddenNext27/Gameplay.dll. Previous canary SHA-256
5CD8DA19D2427943E637A955289A6497863A669D546602A539D8E35E9C3359A5
was replaced by LabelTraceBuild/Gameplay.dll SHA-256
6464001B4D44671571F0C4ED24D1BF117C948A3831FEE6BDFB7AA68D3DCA8945.
No external scene is read. The loader returns its original pointer and
marks five nine-byte strings only on a writable, hash-matched decoded
buffer. F means loaded through 16/7 and R through 7/14. The number
identifies the pool entry (217, 228, 239, 262 or 273). If the same buffer
is reused, the prefix identifies the first writer. Compare buffer addresses
in Gameplay.log. Cached or unexpected bytes are skipped. Neither a load
nor a marker proves the click destination. Record popup and top separately.

Both groups passed offline string extent and script preservation checks.
Startup logged both modules active. Visible results confirmed below. No row changes
or editor bridge. Local/Build-ContextTrace.ps1 built a separate uninstalled
candidate using the observed Franchise dispatcher signature and the
0x570A10 getter's raw DWORD at 0x912758. Its meaning and stability still
need verification. Do not infer player identity or database from it alone.

Rollback with Madden closed by restoring Local/BeforePopupPreview/Gameplay.dll
(SHA-256 D51EF015191687F6760C20D321A36A56524DF9A601AA99D328828D2C1215A464)
and removing only FranchiseCanary.scene and FranchiseEditPreview.scene
from the test root. Leave archives, rosters, salaries and saves alone.


## Confirmed menu ownership and popup layout trial

Jacob saw F262 in the Franchise popup and F228 on the top row.
Standalone showed R273 in the popup and R239 on top. The log recorded
different buffers for 16/7 and 7/14. This supersedes earlier assignments.
ID 217 remains unobserved. The old build-popup-preview.py prototype
targeted the top row and cannot establish a popup capacity limit.

Popup labels use zero-based switches at 0xAE03B and 0xAE1A3.
Standalone has labels 273 through 280, including EDIT at index 6
and STAT REPORT at 7. At 0xAC497 index 8 is conditionally enabled
despite lacking a label or command 9. The test forces only this flag
false. Verify the upper Edit still opens the selected player and Cancel
returns. Check that all previously working actions remain.

Run Local/build-layout.py with the stock UIS_GRP_ALL.dat path, then
Local/Build-PopupLayout.ps1. The installed test Gameplay.dll SHA-256 is
47F834DCC94B02D800234205AE0975D65A2873EAD29E34BB53C6215FFCCBB518.
It shares the common popup label store to fit fixed-length scene patches.
On 16/7 the normal filter loop exit appends index 11 to the popup list
and the label fallback supplies EDIT. Stock click dispatcher default
should exit without opening anything. No top button or editor route
added yet. ContextTrace logs raw selection values around both dispatchers.
Runtime row count, clipping, click and return behavior need live validation.
Startup confirmed popup-layout active. ContextTrace failed its combined check. A separate uninstalled PopupContextBuild accepts readable image pages for the read-only selection value while retaining the address and code checks.

## Popup result and Cancel-only trial

Jacob confirmed Franchise Edit appeared at the bottom. Standalone now
has exactly one Edit and it works. Keep the standalone index 8 change.
The top row remained unchanged. Position Battles still needs a visual check.

Local/build-cancel.py takes the verified archive path. It generates
Cancel.inc for Local/Build-CancelPreview.ps1. In 16/7 only, the routine
at 0x9CE1D branches to its byte-identical twin at 0x9C8FC. The freed
space holds a case 12 comparison and the mode-1 editor prelude adapted
to the Franchise local frame. Both paths return to 0xACC7E. The normal
eleven case entries and all standalone editor instructions are preserved.
The loader requires the editor close commit guard before activating.
This guard affects standalone editing too. Use Cancel only.

Installed CancelBuild/Gameplay.dll SHA-256
7855E40EAC1BD58B190188DD7F836FB94F2678D110F68595112FEC0BE6474C0A.
Startup passed with cancel-preview and context-trace active. Check the
selected player and Cancel destination in a disposable franchise before
further action testing. No persistence test yet.

Local/verify-top.py checks object 1348 and its 11 buttons 1361..1411
(stride 5). Event 0x17 handlers from 0xAAC5E call 0xAA637 with ordinals
1..11. Position Battles is object 1396, handler 0xAACF1. Label setter
0xAAD53 also has 11 cases. Object order differs from runtime offsets.
The asset coordinates precede dynamic width and positioning logic.
Do not use a twelfth label alone as evidence of an interactive button.

## Guarded right-click result and top-row prototype

Jacob confirmed Franchise right-click Edit works. The trace shows 0x53B
through group 16 selector 7, group 7 selector 17 initialization and close,
then group 16 selector 7 again. Changes did not persist, as expected with
the commit call suppressed. This does not prove which database Done targets.

Local/build-top.py takes the stock archive argument and runs build-cancel.py
before emitting Top.inc. Local/Build-TopPreview.ps1 builds the guarded DLL
in TopBuild. This candidate extends the decoded object table with a separate
five-object button subtree, registers ordinal 12 through the same 0xAA637
handler path, scales the row to 93 percent horizontally and positions Edit
at local x=965. The altered scene is returned from a separate buffer for
16/7. Standalone retains its verified in-place correction. The expanded
object graph, appearance, hit boxes, event propagation and Cancel route
are untested. Confirm right-click remains intact too. Keep the known
CancelBuild available for recovery with Madden closed.

LeagueTrace.cpp attempts read-only season, team, position, visor and eye
paint queries around editor open and close. Compare against the disposable
save. Local/check-gear.py BEFORE.fra AFTER.fra PGID PVIS verifies one
visor change (or specify PEYE) and checks other player fields, depth chart,
team, season and injury data. It passed a synthetic in-memory change and
rejected a second changed player. No actual write or reload test yet.

## Corrected crash history

The TopBuild crash occurred after starting a NEW franchise. EDITTEST
was never loaded in that run. Gameplay.log ends after supplying expanded
16/7. Windows reported mainapp.exe access violation 0xC0000005 at RVA
0x2DC7C7. The last log entry does not identify the faulting operation.
After restoring CancelBuild, loading EDITTEST succeeded. Both the build
and the path changed. Neither the expanded scene nor new franchise creation
is isolated as the cause. Keep these two paths separate in future tests.
EDITTEST is a save in MaddenNext27/Saves/Saved, not another installation.

## Same-save comparison and text relocation

EDITTEST loaded with CancelBuild but crashed with TopCompareBuild.
Both new-franchise and loaded-franchise expanded previews faulted at
RVA 0x2DC7C7 in a byte-string scan. The original 296 text shapes
used relative descriptor addresses into the old table at 0x7DE50.
The expanded scene moved the active string table without updating these
offsets. Local/build-top.py now rebases them and clones two independent
Edit text shapes. All 298 descriptor targets and contents checked against
stock. Generated C++ span replay exactly matched the intended scene.
Local/Build-TextFix.ps1 produced installed guarded test SHA-256
FEE8A091BB034DF85793DD2E2FE093E4E5C8F4BFC224E7A38D28FA6FDBE8D779.
Live Team Management entry and button behavior pending. Do not redeploy
TopBuild or TopCompareBuild. CancelBuild remains the verified fallback.

## Text fix confirmed and dynamic layout trial

EDITTEST reached Team Management with TextFixBuild but Edit was not
visible on top. Local/build-flow.py retains the string fix and places
the new control after Progression using its measured width, moves the
end marker and checks hover for ordinal 12. Local/Build-Flow.ps1 builds
FlowBuild (421E74137151CF56F7CF22A2718F8C75BE84A2335F350672BAE6DAFAE731877E).
Generated bytes and branches verified offline. TopGeometry samples the
supplied buffer, which might differ from the active UI object state.
Button visibility, hit testing, clipping and return are pending.

## Both controls confirmed in game

Jacob verified top Edit opened the correct player, Cancel returned to
Franchise Team Management, and the stock controls including Position
Battles remained visible and clickable. Measured Progression at x=621
with width 78, Edit at x=700 with width 34. Selector 17 opened and closed
with 0x53B (1339) unchanged. FlowBuild remains the confirmed write-disabled
fallback. Its query trace used a template-local flag, so the two handlers
did not share league context. Do not treat that run as a database proof.

Local/Build-Persistence.ps1 builds a separate test DLL retaining Flow.inc.
PersistenceTrace.cpp shares league state. TestGate.h requires a sequential
read of the test file through EOF and checks the canonical path, size and
DB header. The guarded close call checks player 1339 (Ravens QB Lamar
Jackson), visor 1, eye paint 0, team 24, position 0 and the original season
state at editor open and commit. The one-shot gate controls the native
commit, not individual fields or the game's Save As destination. Only
test one visor change on EDITTEST, then save over EDITTEST and reload.
Never use this diagnostic for normal play. It remains unverified.

Compare with python Local/check-gear.py using the unmodified Salary.fra
as the read-only baseline, EDITTEST.fra as the result, 1339 and PVIS.
Both started at SHA-256 6CA9518E713B5C15A1455105BECD741DAEC24CAB2BC37F96CDDC110AE0B732EB.
DB_TEAMS.dat started at 6237FDFF91AEB4AF6F6504201717302EB6619C189687F5367D9BE0CA66CB98FA.

## First native save and protected visor test

Jackson (1339) changed from PVIS 1 to 2 at Done and remained dark
after normal save and reload. Jacob changed only the visor. The native
editor also changed PFGE 20 to 19, PFMK 11 to 13, PMOR 90 to 75 and
PLWR/TLWR/PRWR/TRWR from 2 to 0. No other player, depth chart or
team field changed. Both original saves and DB_TEAMS/DB_TEMPLATES
matched baseline hashes. Do not enable unrestricted commits.
First EDITTEST result B1F2A38CEBF8881AEE74FE970751B25E615AA59AEE3EF32A3779D6E45856240B.
PersistenceBuild/first-delta.json records Jackson's eight changed values.

Local/Build-Visor.ps1 builds the next isolated trial for Ravens HB
Derrick Henry (1326). VisorTrace.cpp checks the seven baseline fields,
allows one native EDITTEST commit, then restores and rereads these fields
in the live league. VisorBuild SHA-256
80F0689528FB4C25F90A6F67E5490675F53102FC02843A14B9F002286D9CD91C.
Visor-only diagnostic. It cannot distinguish deliberate changes to those
seven fields and must not be used as a general editor. Compare against
Salary plus the first delta. No automatic save-file edits.

## Henry test findings

The saved EDITTEST hash is FCC3071BE0E903A8665BA75E64B5BB3CF5E95EE55F319C234EC71CC7576CF483.
Local/compare-henry.py reports only Henry PVIS 1 -> 2 in PLAY. Native
morale dropped to 75 and the protection restored it to 90. The other six
protected values already matched. Ravens DCHT increased from 84 to 88
slots with ten existing assignments changed. TEAM TRLB rose 86 -> 87.
Jacob only edited the visor. No other team's records changed. Both
original saves and roster archive hashes remained unchanged.

The pregame mod hooks matchup preparation and fits proposals to existing
slots. Its live write path cannot explain four added slots by itself.
Local/Build-ChartTrace.ps1 instruments a local copy of that mod and
the native rebuild function plus slot count and rating around Done.
Test only Henry on current EDITTEST (dark to clear) without saving.
A repeated rebuild on the already reordered chart may be idempotent.

## Rebuild suppression result

The native editor called the live Ravens rebuild from return address
0x006EE630 during Done. The pregame matchup trace recorded no calls
during this edit. Suppressing just the rebuild failed. Madden already
cleared the chart and team rating before the rebuild call, leaving
Ravens slot count and TRLB at zero. Do not use ChartPreserveBuild.
Preserve Before.fra and After.fra in its local build directory.
Cancel on Jackson left his record unchanged. Henry visor was the sole
player change. The original saves and standalone roster retained hashes.
The next target is the enclosing clear and rebuild operation in the
editor path, or committing only the desired field from staged editor state.

## Verified equipment persistence

The complete clear-and-rebuild wrapper at VA 0x6EE600 was bypassed
during the single Henry visor commit in EDITTEST. PVIS 1 to 2 survived
normal save and reload. check-gear.py matched all other player fields
and the depth chart, team, season, and injury records to Before.fra.
The pregame depth-chart mod remained installed. Original saves and
DB_TEAMS and DB_TEMPLATES hashes matched. ChartWrapperBuild remains
specific to EDITTEST, player 1326, and one commit. General equipment
editing still needs to distinguish deliberate changes from fields
normalized by the native editor and position changes that need a rebuild.

AppearanceGateBuild unlocked Skin Color, Face and Face Shape in the
live Henry EDITTEST session. The shared Appearance scene is Rosters
7/5. The three activation expressions at 0x5A14F, 0x5A173 and 0x5A1D9
include an extra existing-player check. Bypassing those terms lets the
controls use the same tab activation state as Hair Color. Initialization
flag trials did not unlock them. Save and reload validation is pending.

Henry's appearance persistence trial changed PFEx 246 -> 3, PFGE
0 -> 1, and PSKI 6 -> 2. The logical before/after check found no
other player or tracked league field changes. The editor trace showed
88 Ravens depth chart slots and TRLB 87 before and after Done.
Jacob reported the face looked unchanged. This establishes a saved
face ID change. Rendered face asset selection is still unverified.

## Ratings persistence

Henry's Speed 93 -> 94 was present on disk in EDITTEST. A logical
comparison of every database table found two other field changes.
Henry's Overall rose 90 -> 92 and the Ravens running back unit rating
(TRRB) rose 90 -> 91. No assignments changed. The trace shows a native
Ravens rebuild ran during Done. The original saves and DB_TEAMS.dat
matched their hashes. This trial preserves the native rebuild so it
can update derived ratings. Its repeat behavior on the previously
rebuilt Ravens depth chart does not establish that an unreordered
chart would stay unchanged. RatingBuild is a single-player one-commit
diagnostic. UI reload confirmation is pending.
Jacob confirmed Speed 94 persisted after reloading EDITTEST.

## Duplicate Franchise popup Edit, 19 December 2026

Both visible Edit rows in installer 1.2.6.0 and the later desktop candidate
opened the editor. The separate Team Management toolbar Edit is intentional.
The append-after-filter patch (including the later exact-ordinal label guard)
and the native-filter extension from 11 to 12 both left the underlying VM
arrays at their stock size. Neither approach repaired the duplication.

Read-only live inspection of Patch 6 with the native-filter candidate
`E88C92D4AE1666596ED7F1175F81FA12F969CE0CAB2F94A862573A628AEE0693`
found the actual expanded 16/7 scene at `0x22298020`. Object 0's relocated
property pointer was `0x222BCC04` (scene + `0x24BE4`). Its arrays each
start with a dimension count and an extent, followed by the element data.
Both were `[1,11,...]`. With all eleven native flags true, the action
count at root + `0x1D4` was 12, and the actual eleven stored ordinals at
root + `0x19C` were `0,1,2,3,4,5,6,7,8,9,11`. The popup widget's row count
was also 12. A second cached scene had count 4 and rendered `2,9,10,11`,
consistent with the capacity failure being dependent on the eligible count.

The native executable VM's indexed read (`0x5F`) uses the bounds check at
VA `0x6E5975–0x6E5984` and the indexed write (`0x60`) uses the corresponding
check at VA `0x6E5AD7–0x6E5AE6`. Both were disassembled from the retained
Patch 6 code snapshot and byte-matched against the running executable by
`Implementation/inspect-popup.py`. For every dimension, the VM substitutes
`extent - 1` if the index is negative or at least the extent. The read
loads `[array + 4*(dimensions + linear_index) + 4]` at VA `0x6E59D1`;
the write stores at that address at VA `0x6E5B2A`. Thus the flag write
for index 11 also overwrote the Progression flag (index 10). The list
write for the twelfth eligible action overwrote ordinal 10 with ordinal 11.

The following addresses are decoded scene offsets. The filter at
`0xAC4DD–0xAC57F` writes each eligible ordinal to the dimensioned list at
`0xAC555` and increments the count. The popup initializer at `0xADFF3`
passes that count to the widget. The row-label loop at `0xAE2E8–0xAE3A5`
reads the action with `0x5F` at `0xAE32F` (Franchise) or `0xAE358`
(standalone) and calls the matching label switch. The selection routine
at `0xAE443` reads the same array, adds 1 at `0xAE44F` and invokes
`0xAE475`, which calls Franchise dispatch `0xAC932`/`0xAC946`. The native
clamp means physical rows 10 and 11 both read ordinal 11 and dispatch
command 12. The actual renderer and click paths explain both working Edit
rows and the lost Progression without any second toolbar registration.

The repair retains the native 12-iteration eligibility/filter approach,
but `build-flow.py` allocates both arrays in the expanded Franchise scene
with a one-dimensional extent of 12. It redirects all 50 stock flag
references plus the new eligibility write (51 total), and all five list
references, including the alternate population loop and both display and
selection paths. New root-relative offsets are `0x8AD68` and `0x8ADA0`.
The original root fields remain byte-identical. This stays within the
16/7 returned copy and does not repack the UI archive. The existing
toolbar, standalone 7/14 correction and editor commit guard are untouched.

Reproduce the runtime readback by opening the full Franchise Team
Management right-click popup and running `python -B Implementation/inspect-popup.py PID`
from this feature directory with the running `mainapp` PID, using 64-bit
Windows Python. The script requests read-only process access, pins the live
VM clamp signatures, resolves the actual root and arrays from the relocated
object table and script operands, and reports stored ordinals, count,
rendered ordinals and click commands. Retained raw before-capture evidence
is under `Local/PopupOrdinalCandidate/live-22298020.bin`. The full-menu
expected repaired trace is extent 12, count 12, stored/rendered ordinals
0–11 and commands 1–12. A filtered menu must preserve the original enabled
ordinals, with exactly one Edit at the end and no forced Progression.

The complete Gameplay profile built `5D29D2379DB05AE2F064E905053E84490357F03C5A525B670D5EDF3E9D3693E2`.
Stock route, expanded scene, name lock and editor policy checks passed.
An offline mapping model using the verified clamp behavior passed all
2,048 stock eligibility masks, including Progression disabled, as well as
the eleven stock labels/click cases and new exact ordinal-11 label.
Finance-template guard, owner-cash arithmetic, schedule and broadcast
tests, history math, chart transaction, startup and overtime/rules tests
passed. The existing staged 1.2.6.0 release binary remains pinned at
`E837537C42F839DD41B75872127DBDBF3D9C58140FA72734E3D661055EC0A8FF`.
Previous desktop rollback is `Local/PopupArrayRepair/Before-ArrayRepair-Gameplay.dll`.
The exact complete-profile candidate was installed into the closed desktop test build on December 19. SHA-256 readback matched; 101 protected files (including the newly recalculated roster tendencies, saves, database/UI archives and release stage) were checked before and after and remained identical. Live repaired rendering and click confirmation remain required before release promotion.
