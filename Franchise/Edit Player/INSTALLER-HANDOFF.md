# Franchise Edit Player installer handoff

> Historical desktop dry-run handoff. Edit Player was not in the built 1.2.5.0 Gameplay payload. Do not treat the dry-run DLL as a release binary; see the [feature guide](README.md).

**Production-mode dry run installed in MaddenNext27.** Startup verified
all seven gameplay modules active. The standalone installer was not
changed. The in-game dry-run pass is separate from the earlier fixture
round trips. Use a throwaway franchise; no scratch installation is needed.

From Implementation, run Build-MappedEdit.ps1 -ProductionDryRun with
-StockUiArchive pointing at the stock UIS_GRP_ALL.dat. This verifies
and regenerates the guarded in-memory menu spans, runs the field-policy
tests, and compiles the ordinary Gameplay registry with franchise-edit-player.
Diagnostic switches are rejected. The retail UI archive is not repacked.

Dry-run DLL SHA-256:
F4CC327B59CDD774AEADA4472F0F92F30146268178DB1AA0C16D1DE6D5126CC6.
Cleanup receipt and rollback DLL: Local/ProductionDryRun/MainInstall-Cleanup.
Five editor fixtures, two obsolete preview scenes, and the diagnostic
log were archived outside the game folder. Other files in Saved and the
original EXE, UI archive, display DLL, and Gameplay.ini matched their
pre-cleanup hashes.

## Read-only names in Franchise

The Information tab displays the original First Name and Last Name. Only
Franchise receives the guarded 7/11 scene copy with name input disabled
and both keyboard prompts bypassed. Native inline typing and hit/focus callbacks are removed, and border/fill art is suppressed in the Franchise copy. Standalone Create/Edit uses the stock
scene. No roster fields, saves or installer payloads are changed.
The previous dry-run DLL is saved as Local/ProductionDryRun/BeforeReadOnlyNames-Gameplay.dll.
Build and stock-scene checks passed; verify the fields in-game.

## Ratings preview

The Edit Player calculator at VA 0x64B0A0 reads the staged attribute
values and passes them to the native position-specific calculation at
VA 0x70A750. The recognized Patch 6 call runs with the same capped mode
as the stock editor. The mod validates the live position and starting
OVR before using the calculator and includes the new OVR with the
intentional edits in the single guarded write. It does not call the
bulk editor commit or touch depth charts, morale, or team ratings.

EDITRATE started as a byte-for-byte copy of EDITGEAR. Madden refreshed
its style (PTEN) and OVR previews when Speed changed. The initial guard
rejected that refresh without writing. The corrected build treats those
as derived outputs only when a mapped rating really changed; it does not
persist the automatic style preview. After save and reload the logical
comparison found precisely PLAY player 1326 PSPD 94 -> 84 and POVR
92 -> 88. Morale, gear, PTEN, depth chart assignments, team data, and
contracts matched EDITGEAR.

## Combined face and position preview

Stock preview at VA 0x64B4ED and Done at VA 0x64C663 use the FCSK
cursor ordered by PFEx within LIMD (Light, Medium or Dark). The two
staged controls contain a category and zero-based row, not the PLAY
skin tone or asset ID. The guarded preview captures the initial PLAY
pair and reads the target pair from the stock cursor. Player identity,
model variants and the player-card portrait are not edited. Verify the
3D model as well as the saved IDs: Light row 4 uses PFEx 10, PSKI 0.
Henry's test starts at PFEx 3, PSKI 2. EDITFACE is separate from EDITRATE.

**Face preview workaround:** if a changed face looks unchanged, turn off
Eye Black and the Nasal Strip before selecting a face. Jacob isolated the
preview problem to those accessories. The game requested both selected
head assets, and the saved face and skin values were correct. The mod
does not remove equipment automatically. This workaround does not establish
that the renderer works correctly with those accessories re-enabled.

Position preview checks the selected club, previous position,
and remaining players in the affected position group using the
same floors as the project's roster balancer. It updates primary
position and recalculated player OVR in the guarded write, preserving
the original-position field, contracts, team ratings and DCHT. The
existing pregame module handles CPU reordering separately. EDITPOS
verified Adam Randall retained FB after reload, with OVR 69 to 57.
Those were the only changed fields; no depth chart entries changed.
Tyler Loop K to P was rejected because he was the only kicker.

## Current approach (supersedes earlier commit experiments)

Use one mapping from intentional editor changes to live player fields. No
separate block list. An unchanged Done is a no-op. The two observed Done
flags are bookkeeping, not player attributes. If a batch contains an
unsupported change, reject it before any write; never silently save half a
batch. The preview currently logs that rejection but does not explain it in
the editor, so it is not ready for general use.

Do not re-enable the full native Done write. The stock routine iterates the
existing player field slots on every edit, explicitly resets morale to 75,
and may clear and rebuild the depth chart. The earlier per-player rollback
and single-field experiments are evidence, not alternate release paths.

Implementation/Build-MappedEdit.ps1 builds the isolated MappedPolicyBuild
candidate; it does not deploy it. Implementation/MappedEditsTests.cpp checks
no-edit Done, single and mixed changes, and all-or-nothing rejection.
Implementation/MappedEdits.h is the single field policy for this candidate;
the earlier Trace and Preview variants are retained only to reproduce
specific observations.

The native loader at 0x64B1B0 reads editor ordinals 3 through 110 into
0xDAF678 + ordinal*4, and native Done at 0x64C863 sends those ordinals back
to the field writer. Both native accessors (VA 0x628A20 and 0x6283E0) read the same four-character
field array at 0x8C43B0 and type array at 0x8C4570. The setter explicitly
excludes player and original-player identities. The opt-in startup diagnostic captured these arrays; visor, face shape,
and Speed match the previous traces. Duplicate aliases and fields with
unverified conversions remain disabled. The expanded preview uses one
guarded database update for up to 12 mapped fields, and rereads each
target value. No installer or save-file writes are performed by the mod.
Do not ask for one manual test per slider. Keep ratings and position edits
separate until native derived ratings and manual charts are verified.
Then verify representative no-op, Cancel, mixed appearance/gear, a rating,
and the standalone roster path. Compare every logical save table on a copy
and verify the intended player is the only edited player.

## Verified behavior

- Franchise Team Management opens the selected player from either Edit
  entry point. Cancel returns to Team Management. Position Battles and
  the other stock actions remain available.
- Standalone Player Management retains its working Edit action and drops
  the inert duplicate.
- The isolated save trials verified visor, face ID, face shape, skin
  color, and Speed persistence. Henry's Speed edit also recalculated his
  Overall and the Ravens running back rating. The depth chart stayed the
  same in that trial. Visual face asset selection needs separate checks.

## Runtime integration

Use the existing Gameplay package and its single Gameplay.dll owner.
Integrate the scene patch generator and verified module paths before
updating that package's pinned DLL hash. The stock UI archive is an input
to the build and remains in place. Keep the version and signature checks,
the verified load path, and the standalone popup correction.

Replace the disposable filename, player ID, baseline equipment and
one-commit checks with validation of the live franchise, player table,
selected player and team permissions across open and Done. Preserve
standalone native saves. Track intentional changes against the staged
editor state before deciding which fields to commit. Appearance-only
changes can bypass the entire native chart clear and rebuild wrapper.
Ratings should use verified native rating recalculation while preserving
manual depth-chart assignments. An already normalized depth chart was
used in the Speed trial, so manual chart preservation still needs a test.

Build against the stock archive with Implementation/build-flow.py. Under Implementation, the retained
Build-Flow.ps1, Build-ChartWrapper.ps1, Build-AppearanceGate.ps1 and
Build-Rating.ps1 reproduce the diagnostics. Each writes to its own local
build directory. These DLLs are development references.

Before packaging, verify top and popup opens, Cancel, standalone Done,
appearance and rating persistence, user-maintained charts, and normal
pregame chart refresh on the same test installation. Then run the
installer's profile dry runs and conflict checks. No installer manifest
or payload has been changed by this staging step.

## Rollback

With Madden closed, restore Local/BeforePopupPreview/Gameplay.dll for
the exact pre-preview build. Local/FlowBuild/Gameplay.dll is the
verified write-disabled build with both menu entry points. Keep existing
saves, roster and salary files, and the stock UI archive in place.

The retained FlowBuild DLL was rebuilt from the verified write-disabled source during staging. Its new hash is FCD90D5BA1B20EEA178DA0D95CE34AB476334AAC54BBE219694FCB8CF5C64345. This rebuild passed the export check. The previously tested binary had a different hash.

## Native Done trace

The write-disabled StagingRead build captured the existing-player
loader at 0x64B1B0 and commit at 0x64C5D0. The initial editor values
are staged in the 0xDAF6xx to 0xDAF8xx globals. Done calls 0x64BFF0
before the live player write at 0x6283E0. A Boolean result from 0x64BFF0
controls the call at 0x64C72D to the chart clear-and-rebuild wrapper
0x6EE600. A future field adapter must capture staged intent before
0x64BFF0 and translate it to bounded live updates with explicit
derived-rating behavior. There is no validated general commit yet.
Implementation/compare-franchise.py checks every parsed logical table,
with field-level detail for PLAY, DCHT and TEAM. Its no-change and
known Speed-change checks ran against the same saved baselines.

The no-edit Done run on Henry changed two bytes in the observed
workspace, at 0xDAF740 and 0xDAF870 (offsets 0xCC and 0x1FC).
Both went from 0 to 1. Stock close explicitly tests and clears
0xDAF870 as the commit flag. The role of 0xDAF740 still needs a
control comparison. The save hash remained unchanged. Next compare
an otherwise identical Done after one Speed increment, without
committing, to distinguish the rating value from editor bookkeeping.

Henry Speed 94 -> 95 changed staging offset 0x098 (VA 0xDAF70C)
from 0x5E to 0x5F. Only the two no-edit offsets also changed.
Both control runs were write-disabled and the save hash stayed
95AF32679A8D78EDFFD0894914FDB09E30A9451745BD96C06EA1B819B7CF3984.
read-stage-diff.py reports this verified mapping and flags unmapped
candidate fields for further analysis.

The visor control changed offset 0x0AC (VA 0xDAF720) from 2 to 1
plus the two observed Done bookkeeping flags. The diagnostic suppressed
the player commit. Implementation/Build-VisorOnly.ps1 builds a direct
visor-only trial. It permits no-op Done and guards the live PLAY visor
write by unique selected player, bounded value and matching pre-edit
value. Any other staged changes fail closed. It bypasses the native
full-record write and chart rebuild on the Franchise path. The live
write and reload have not yet been verified for this adapter.

Direct visor-only save verified after reload. All parsed tables compared
against VisorOnlyBuild/Before.fra. The only change was PLAY 1326 PVIS
2 -> 1. The live trace confirms the direct table update path. Original
saves and roster archives matched their baseline hashes.


## Duplicate right-click Edit candidate

The Franchise popup label dispatcher now assigns EDIT only to the appended ordinal 11. Stock ordinals 0–10 and the out-of-range fallthrough remain intact; the main-menu roster popup is unchanged. This candidate passed offline stock-dispatch and editor checks but was not installed or verified in-game. Do not treat it as the previously verified production dry-run binary or package it until the Franchise right-click menu shows one working Edit entry with Breakdown still present.

## Combined desktop test build (19 December)

The built 1.2.5.0 installer and subsequent finance DLL did not register the Edit Player implementation. The existing guarded player-editor sources are now linked alongside the finance, history, schedule, depth-chart, startup and team-rating display features by explicit -EditPlayerTrial in the unified Gameplay test build. Stock scene generator and field policy tests passed; current installed UI archive members 16/7, 7/14, 7/17, 7/11 and 7/5 are byte-identical to the verified stock scene data despite unrelated Owner Mode changes. The existing Gameplay.dll was replaced in-place; archive and saves unchanged. In-game confirmation of toolbar/right-click and safe write is pending. This was the initial desktop integration. The exact combined runtime was then staged and embedded in offline-verified installer 1.2.6.0.

## Duplicate popup follow-up (19 December)

Live 1.2.6.0 and the later native-list candidate both had two working
right-click Edit rows. The latter's live array capture confirmed an
eleven-element action list serving twelve rows. The native VM clamps the
twelfth index to the eleventh element, which is overwritten by Edit and
loses Progression. The [technical notes](TECHNICAL.md#duplicate-franchise-popup-edit-19-december-2026)
record the native indexing evidence, actual row-to-command mapping and
the array relocation repair. Build with the complete Gameplay profile.
The pinned 1.2.6.0 runtime must remain in place until the repaired desktop
menu, all stock actions and both independent Edit entry points have passed
the in-game check. No installer rebuild is part of this repair.
