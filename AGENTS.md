# Madden NEXT 27 contributor guide

Scope: `F:\Madden 05\Madden Mods`. The installed game is a test target, not the source workspace.

## Start here

Use the relevant guide and then its linked research; avoid rereading historical plans to discover current state.
- [Feature map](docs/MODS.md), [project README](README.md), [Madden project](page://page_6b1ef9eb57948191b3c45b5b57d097b5).
- [Database workflow](Database/README.md), [table index](Database/_TableIndex.md), [field dictionary](Database/_TableDictionary.md).
- [Roster method](Database/Research/Rosters/Research%20Notes.md), [overall formulas](Database/Research/Rosters/Overall%20Formula.md), [reusable calibration](Database/Research/Rosters/Calibration/Refined/README.md), [ratings and sim evidence](page://page_e2ce5b897e048191be0b971598ef68e8).
- [Franchise finance](Franchise/Budgets/README.md), [negotiation mechanics](Database/Research/Budgets/Negotiations.md), [finance research](Database/Research/Budgets/Research%20Notes.md), [finance page](page://page_6b21809612008191ac9145a1068c70c9).
- [Draft class](Database/Research/Draft%20Class/TECHNICAL.md), [franchise simulator](Franchise/Simulator/README.md) ([page](page://page_58c16c28b8b08191a621c940db20b0f6)). Draft classes before progression; keep the accepted salary curves frozen until roster, draft and progression evidence warrants retuning.
- [Franchise features](Franchise/README.md), [depth charts](Franchise/Depth%20Chart/README.md), [edit player](Franchise/Edit%20Player/README.md), [gameplay runtime](Gameplay/README.md).
- [Display](Borderless%20Window/README.md), [controller](Controller%20Config/README.md), [artwork](Artwork/README.md).
- [Installer](Installer_Source/README.md), [build and verification](Installer_Source/TECHNICAL.md), [manifest specification](MOD-MANIFEST.md), [installer page](page://page_5ecc23175c348191af098a8f9c967fe0).

The authoritative local stage is `Database/Local/Staged/receipt.json` (hash-pinned archives and paired runtime), not a historical research catalog. `Installer_Source/InstallerReleaseVersion.txt` and the numbered local release identify the latest built installer. Distinguish built, staged, and offline/in-game-tested state. Keep research and Pages as a knowledge base: established mechanisms, evidence, tables, failure modes and limitations; retire superseded plans rather than duplicating them.

## Non-negotiable boundaries

- Keep every Madden work file, including logs, temporary outputs, builds and backups, under `F:\Madden 05`. Ask Jacob before creating files outside it. Use the relevant ignored `Local/` directory; set TEMP/TMP under this root for toolchains.
- Prefer native table/database edits. Use runtime hooks only when the desired effect cannot be achieved safely with native data. Get Jacob's explicit spoken approval before creating or staging any permanent **new loose installed file** regardless of extension. Test/temporary files, in-place updates of existing installed components, and additions to the single `MaddenMods.NEXT` bundle are exempt. Do not use the bundle exception for additional loose DLLs.
- Use `F:\Madden 05\MaddenNext27` for authorized desktop tests; close Madden before replacing files. No scratch game install or installer launch/test without Jacob's permission. Never modify original media. Preserve saves unless explicitly asked to remove them. Respect manual desktop/laptop sync requests.
- Keep installer game files, disc images, saves, generated archives/binaries, raw roster exports, build outputs, traces and large local data out of Git. Track source, synthetic tests, small derived evidence, manifests and documentation. Only publish redistributable assets. Do not add nested ignore files; use root `.gitignore`.

## Native edits and validation

1. Consult current research first; establish the native behavior and input units. Prefer bounded, reversible changes and a single targeted test per distinct behavior; do not change values blindly.
2. Use `Database/*.csv` for editable native tables. Respect `_row`, `_identity`, row order, IDs and opaque metadata. Synchronize verified duplicate records and resolve conflicts explicitly. Keep table-value research in Database/Research; executable offsets, hooks and exclusive binary edits belong to the owning feature.
3. For schema or structural roster changes, preserve unknown bytes, field layout and allocator bookkeeping. Verify pinned sources, logical row/identity changes, byte differences and independent readback before promotion. Do not re-export a live game or save indiscriminately over CSVs; an explicitly approved structural rebase must verify all source and destination hashes and keep a rollback.
4. `Database/_Test Import.cmd` imports into the closed test build; `Database/_Stage Installer.cmd` creates verified installer deltas. Read the stage receipt; stale CSV hashes must stop the build. Keep the canonical seed, registry, CSVs and stage synchronized. Paired 17/18-bit finance tables and runtime must agree; the guard pins the ten protected table bodies, not unrelated roster bytes. Keep `Database/Local/ReleaseRuntime/Gameplay.dll` independently pinned so a later partial test build cannot replace the complete release payload.
5. Build runtime modules through `Gameplay/Build-Test.ps1` with the complete profile: `-FranchiseCandidate -DepthChartRelease -SkipStartupVideos -FranchiseHistory -FinanceCandidate -TeamRatingTrial -EditPlayerTrial`. Verify module status, regression tests and exact feature inputs before promoting a changed DLL. The team-overall display must preserve native simulation values; Edit Player must preserve unrelated fields and use the guarded editor. No separate sidecar mod.
6. Modular manifests own their exact targets, dependencies and SHA-256 values. Do not create two writers for one archive. Use code/data pins and fail closed; test positive and negative preconditions. Do not weaken a guard merely to get an install to pass.

## Installer and cleanup

- Use the canonical database stage plus the complete base catalog at `Franchise/Budgets/Local/Finance2026/Catalog`. Protect `Installer_Source/Local/BaselineAssets`, `Borderless Window/Game`, current seed/stage/runtime and current artwork/controller inputs; Local folders can contain required input files, not just junk.
- Resolve and verify Full, Vanilla Portable, Core Only and applicable Custom plans. Compare the Full mod-owned outputs to the intended test build; local settings are not installer defaults. Bump the four-part installer version and run `Installer_Source/Pack.ps1 -BuildOnly` when asked to build. Verify the embedded catalog without installing or launching the setup; record the exact release path/hash and limitations. Numbered releases are not overwritten; retain the newest three.
- Git: review paths and diffs, commit source/doc changes only, push only when authorized. GitHub draft publication is separate: follow [Releasing](Installer_Source/RELEASING.md) and require Jacob's approval of the exact tested numbered installer. Never publish a draft or rebuild during publication.
- Clean generated outputs only after checking dependencies and references; never delete an input, unique research evidence or an active stage because it is under Local. Keep newest necessary backups (Database keeps five), and retain only useful test evidence. Remove obsolete scratch installs, duplicated archives, logs and rebuildable compiler outputs when verified safe; do not touch outside the requested directory.

## Artwork and simulator

- [Artwork index](Artwork/TextureIndex.json) is the verified texture-to-file/slot map. Follow indexed filenames/dimensions and preserve unrelated archive entries. Keep stock/extracted assets local and controller art owned by its package.
- The continuous franchise simulator is standalone; it does not ship in the installer. Start from a manually saved Training Camp franchise, use the existing overwrite/checkpoint pipeline and exact-screen resume. Keep game saves and sim run outputs out of Git; retain only necessary evidence and check the current simulator guide.
