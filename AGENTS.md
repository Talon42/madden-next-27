# Madden NEXT 27 contributor guide

Scope: `F:\Madden 05\Madden Mods`. The installed game is a test target, not the source workspace. AGENTS.md is for standing project rules, architectural decisions and supported workflows. Keep feature-specific findings, release statuses, dated decisions and historical development/test results in the relevant feature documentation. Link to the authoritative guide instead of duplicating its details.

## Start here

Use the relevant guide and then its linked research; avoid rereading historical plans to discover current state.
- [Feature map](docs/MODS.md), [project README](README.md), [Madden project](page://page_6b1ef9eb57948191b3c45b5b57d097b5).
- [Database workflow](Database/README.md), [table index](Database/_TableIndex.md), [field dictionary](Database/_TableDictionary.md).
- [Rerate a new roster](Rosters/RERATE.md) is the canonical procedure; [research index](Database/Research/Rosters/Research%20Notes.md), [overall formulas](Database/Research/Rosters/Overall%20Formula.md) and [ratings and sim evidence](page://page_e2ce5b897e048191be0b971598ef68e8) support it.
- [Franchise finance](Franchise/Budgets/README.md), [negotiation mechanics](Database/Research/Budgets/Negotiations.md), [finance research index](Database/Research/Budgets/README.md), [finance code and experiments](Franchise/Budgets/Research/README.md), [finance page](page://page_6b21809612008191ac9145a1068c70c9).
- [Draft class](Database/Research/Draft%20Class/TECHNICAL.md), [franchise simulator](Franchise/Simulator/README.md) ([page](page://page_58c16c28b8b08191a621c940db20b0f6)); [player progression](Franchise/Player%20Progression/README.md), [progression research](Franchise/Player%20Progression/Native%20Research/README.md).
- Before investigating, evaluating, or modifying any franchise-related system, consult the [Franchise Audit Checklist](Franchise/Franchise%20Audit%20Checklist.md). Identify the applicable metric IDs, established targets, and related systems before proceeding. Preserve approved targets; record any proposed target change separately from implementation changes. Use the relevant subset for focused work and the complete standard for franchise validation.
- For franchise tuning, also read [Franchise Experiment History](Franchise/Franchise%20Experiment%20History.md) and its linked findings before choosing a lever. Record a named comparison parent, exact change, audit IDs and guardrails before testing; append observed effects, confidence and the keep/retest/revert decision afterward. Never treat the latest run as an accepted baseline without an explicit decision. Treat both local tuning files as canonical. If either changes, update the [Franchise Experiment History and Tuning Findings Page](https://chatgpt.com/space/page_31f608616df88191999920a17b5b122a) in the same task, verify the affected section against the local source, and report any sync blocker instead of leaving silent drift.
- Before interpreting an offline progression forecast or promoting any revised progression runtime, pin the exact game DLL, installed receipt and offline bridge; verify a live paired save/ledger against the compiled model for every affected write field and an annual rollover. Run Franchise/Player Progression/Replacement Engine/live_progression_parity.py with --require-sync on the new saved checkpoints; identify independent native changes (such as in-season injury) separately. A successful compile or matching model formula alone is not live persistence evidence. Historical replays must use the persistence behavior of their archived build, not a later correction.
- [Franchise features](Franchise/README.md), [depth charts](Franchise/Depth%20Chart/README.md), [edit player](Franchise/Edit%20Player/README.md), [gameplay runtime](Gameplay/README.md).
- [Display](Borderless%20Window/README.md), [controller](Controller%20Config/README.md), [artwork](Artwork/README.md).
- [Installer](Installer_Source/README.md), [build and verification](Installer_Source/TECHNICAL.md), [manifest specification](MOD-MANIFEST.md), [installer page](page://page_5ecc23175c348191af098a8f9c967fe0).

The authoritative local stage is `Database/Build Data/Staged/receipt.json` (hash-pinned archives and paired runtime), not a historical research catalog. `Installer_Source/InstallerReleaseVersion.txt` and the numbered local release identify the latest built installer. Distinguish built, staged, and offline/in-game-tested state. Keep research and Pages as a knowledge base: established mechanisms, evidence, tables, failure modes and limitations; retire superseded plans rather than duplicating them.

## Non-negotiable boundaries

- Keep every Madden work file, including logs, temporary outputs, builds and backups, under `F:\Madden 05`. Ask Jacob before creating files outside it. Use the relevant ignored purpose-named work folder (or an existing verified legacy Local path); set TEMP/TMP under this root for toolchains.
- Prefer native table/database edits. Use runtime hooks only when the desired effect cannot be achieved safely with native data. Get Jacob's explicit spoken approval before creating or staging any permanent **new loose installed file** regardless of extension. Test/temporary files, in-place updates of existing installed components, and additions to the single `MaddenMods.NEXT` bundle are exempt. Do not use the bundle exception for additional loose DLLs.
- Use `F:\Madden 05\MaddenNext27` for authorized desktop tests; close Madden before replacing files. No scratch game install or installer launch/test without Jacob's permission. Never modify original media. Preserve saves unless explicitly asked to remove them. Respect manual desktop/laptop sync requests.
- Keep installer game files, disc images, saves, generated archives/binaries, raw roster exports, build outputs, traces and large local data out of Git. Track source, synthetic tests, small derived evidence, manifests and documentation. Only publish redistributable assets. Do not add nested ignore files; use root `.gitignore`.

## Mod folder standard (approved Budgets example)

Every file, folder, script and document creates a maintenance cost. Keep it only when it provides sufficient value to someone maintaining, modifying, building or researching the mod.

Use Franchise/Budgets/README.md and Franchise/Budgets/Technical Guide.md as the reference for every new mod and every existing mod folder touched. The goal is a human-maintainable source repository, not an archive of agent work. A person unfamiliar with the project must be able to understand the feature, find its settings, reproduce a change, and know what each file is for.

### Decide where a mod belongs

1. Check docs/MODS.md, the existing feature folders, Database, and their README files before creating a folder.
2. Extend the existing owner when the change is part of the same feature or system. Do not create a new mod folder just because there is another table, script, experiment, or runtime function. Put related changes together.
3. Create a clearly named feature folder only when the mod represents a genuinely distinct feature with meaningful ownership. Use descriptive human-readable names; avoid version numbers, dates, trial names and unexplained abbreviations in permanent folder names.
4. If unsure whether a new mod folder should be created or the work belongs in an existing mod folder, ask Jacob for clarification before creating it. Do not guess. Independent research or inspection may continue while awaiting the answer.
5. Keep shared project inputs with their actual owner. Database owns authoritative editable CSVs and database-specific inputs; Installer_Source owns shared installer inputs; Gameplay owns the shared runtime build. A feature owns its specific source, assets, tests and knowledge, even when its code is compiled into MaddenMods.dll. Do not duplicate shared assets or settings in a feature folder.

### Folder template

Use only the entries the feature actually needs. Match documentation and folder structure to the complexity of the mod. Keep simple mods simple: a single setting or small patch may only need one short README with its worked example. Consolidate documents when one clear guide is easier to understand and maintain. Do not create empty folders for consistency.

Mod Name/
  README.md           Required: user-facing explanation and customization.
  Technical Guide.md  Use when implementation or maintenance merits a separate guide; otherwise include the necessary technical details in README.md.
  Source/             Active mod-specific code and patch implementation.
  Assets/             Actual artwork or other feature-owned input assets.
  Tools/              Maintained utilities users or developers can actually run.
  Tests/              Focused repeatable tests and small necessary fixtures.
  Research/           Concise findings, evidence and examples.
  Build Inputs/      Only irreducible feature-owned inputs required to reproduce a supported build; explain each.
  Backups/            Only if needed for the supported rollback workflow; keep a bounded number.

Use an appropriate manifest at the feature root whenever the existing manifest system requires one. A data-only feature does not need dummy source or a private copy of the Database CSVs. A runtime feature does not need its own installed DLL. Do not introduce a generic Local folder: use a clear purpose-based name for new or reorganized files. Existing verified Local paths in not-yet-reorganized features must remain functional until migrated and checked. Generated outputs go in an ignored, explicitly named build/test output location while needed, not in the mod's permanent source or research.

### README template (for people who already have the game)

- Title and purpose: what the mod changes and why, in plain language.
- Features: enumerate all user-visible effects and defaults, not just the editable settings. Include examples, units and limits when useful.
- How it works: distinguish native CSV/table edits, game-code patches/hooks, assets and configuration. State what is directly editable, what is fixed in code, and what is built into an existing shared DLL or bundle. State dependencies and whether user action or a fresh franchise is required. Do not imply an independent DLL exists when it does not.
- What is in this folder: explain the actual Source, Assets, Tools, Tests, Research and other present folders, and identify important files or groups by name and purpose. Say which are required for gameplay/development and which are optional research/testing. A user must not have to infer why source code or a folder exists.
- Customize: list each editable setting with its precise repository-relative path, field/key/value, units, valid range or relevant constraint, and required duplicate synchronization. Say which settings are not configurable without rebuilding or editing code. Point to the single authoritative file, not historical configurations.
- Worked example: real before/after value, exact file and field or code to edit, step-by-step apply/build instructions, what should visibly change, verification and how to undo it. For editable database changes use the normal Database/_Test Import.cmd workflow; say when a new franchise is needed. For native changes include the worked example in the README or, for a complex feature, the Technical Guide and point to it here. If a feature is not meant to be customized, say so and explain how to verify it instead.
- Notes and further information: concise limitations, optional tool usage (or Tools/README.md), technical guide and relevant research. Explain any necessary prerequisite, not generic installer setup.

Do not include an installer walkthrough, how to download/install Madden, ordinary editor recommendations (CSV editor, Notepad, etc.), generic developer boilerplate, dated progress, future plans, or duplicate instructions. Assume Madden is already installed and the user knows the installer. Mention installer integration only when it is essential to understanding ownership, dependencies or the effect of changes.

### Technical Guide template

When a separate Technical Guide is justified, explain the actual native mechanics, storage/units, formulae, field mappings, hook points or guarded patch behavior, dependency and required input ownership, source/build entry point, and known limitations. Reference existing authoritative research rather than repeating it.

Include at least one explicit, realistic code/binary/asset editing example where applicable: exact source file, function or field, before and after code/value, any companion changes or tests, exact complete build/import command, resulting file, controlled test deployment, what should happen, how to verify, and how to roll back. Explain how the game code is changed (e.g. in-memory hook rather than editing the EXE directly). Explain which changes need a DLL rebuild and which do not. Preserve safeguards, existing modules, receipt/hash verification and file ownership; never offer a shortcut that disables a guard. Keep example edits clearly hypothetical unless authorized and performed. Do not claim untested example outcomes as verified.

### Usable utilities and simple workflows

- Classify every retained executable script as a maintained utility, a required build component, or historical research. Document its role at the owning folder's entry point. Maintained utilities must have documented prerequisites, working dependencies, clear inputs/outputs, exact reproducible instructions and a verified entry point. Required build components must have an identified build consumer and supported invocation. Historical scripts must justify retention under the research rules below. Retire obsolete scripts once their useful findings are preserved.
- During development and cleanup, simplify the workflow as well as the folder tree. Reduce steps, scripts, commands, configuration files and manual decisions for common tasks. Consolidate overlapping utilities and settings, and favor one clear supported entry point with sensible defaults and validation. Keep necessary safeguards and genuinely different workflows; do not merge merely to reduce file count.
- Prefer one short guide for a small feature. Split documentation only when the additional guide improves clarity, reproducibility or maintenance; avoid templates that create boilerplate.

### Documentation style and maintenance

- Write human-facing mod README.md, Technical Guide.md and tool guides as simple ASCII text with Windows-friendly line endings. Basic Notepad must display them correctly without Markdown rendering. Use short headings, short paragraphs and simple lists; plain aligned tables are fine when they improve clarity. No smart punctuation, em dashes, fancy glyphs, Markdown links with encoded paths, or unnecessary markup.
- Paths are plain, descriptive, repository-relative text such as Database/TEMPLATES.SAYR.csv or Database/_Test Import.cmd. State the path base once. Do not write redundant link target syntax or ../ chains in user-facing prose. Use actual commands when necessary, not merely "run the script".
- Use a single source of truth for each setting, implementation and finding. Maintain README, Technical Guide, relevant research, feature index and applicable project Pages together when changes are approved or shipped. Summarize mechanics and evidence in Pages/research, not stale plans or a running transcript.
- Retain numerical examples, meaningful before/after tables, test conditions, negative results and limitations, and the reason for choices. Keep research concise and topic-based. Record what is verified versus unknown. Retire superseded plans and one-off experimentation once the useful conclusions are incorporated. Do not keep a separate full report for every test.

### Research subject template and retention test

For each retained research subject, use one clearly named guide or note with these sections (combine small subjects where sensible):
- Question: what was investigated and why.
- Findings: established behavior, exact units/formulas, numerical examples and useful tables, with the test conditions necessary to interpret them.
- Relevance: what the findings explain or support in the current mod; what has changed or been superseded.
- Unknowns: unresolved mechanisms, limitations, unverified assumptions and further evidence needed.
- Evidence and reproduction: what supporting data is retained, which scripts/inputs are required, the exact runnable command and expected results when there is a reproducible workflow. If historical raw data or a fixture is no longer available, say so explicitly and distinguish reproducing the method from reproducing the original numerical result.

A historical script is not evidence merely because it exists. For every retained research script, document its particular purpose, dependencies, input source, output, reproducible command or active import/build consumer, and whether it has been verified. Remove obsolete one-off staging/editing scripts, broken tools, missing-dependency scripts and scripts with retired fixed paths once useful findings are captured, unless a specific continuing need is demonstrated. If a script preserves unique technical knowledge but cannot be run, prefer translating that knowledge into formulas, tables or a short technical note; retain the source only with an explicit reason. Never keep code that appears to be a current workflow but cannot reproduce it. Move maintained shared helpers and tools to the actual owner rather than hiding active dependencies under Research. Verify all remaining dependencies and links. Do not duplicate the same conclusion in both feature research and Database/Research: table-value mechanics belong in Database/Research; feature-specific code/patch behavior belongs to the feature, with simple pointers between them.

### Cleanup checklist (on creation, reorganization and maintenance)

1. Inventory files, owners, sizes and dependencies. Identify the active source, required build inputs, settings, current staged files and small maintained tests. Check scripts, imports, manifests, build paths, documentation and research pointers before moving or deleting files.
2. Keep only those required inputs plus concise useful research and intentionally maintained tests/tools. Delete obsolete experiments, raw/redundant audit outputs, traces, screenshots, old test saves, duplicate data, unused scripts, package caches, intermediate compiler outputs, and superseded build catalogs once their useful findings are documented and dependencies are cleared. Do not keep or create a backup/archive merely because a past experiment existed. Keep large files only when genuinely required by an asset or a supported build/rollback workflow. Do not delete original media, live game saves, active staging/runtime inputs or another feature's files without authorization.
3. Move shared required inputs to the correct owner instead of duplicating or hiding them. Rename files and folders for clarity when practical; update every actual reference, root .gitignore rules, and paths in relevant guides. Remove empty directories. Check the new git status to ensure no proprietary or generated assets became tracked.
4. Verify the ordinary workflow actually resolves after cleanup: validate references, required input hashes, targeted tests or read-only plans, and complete build/stage dependencies when applicable. Do not rebuild or launch/install the game just for a documentation reorganization unless authorized. Remove temporary validation outputs when finished. Report what was kept, deleted and moved, before/after size, and any test limitation.
5. Five-minute acceptance check: can a new user read the README in Notepad, explain what the complete mod does, identify what is editable and where, follow a real worked change, and tell why every remaining folder exists? If not, revise before declaring the reorganization complete.

## Native edits and validation

For career history follow [Career Statistics](Database/Research/Rosters/Career%20Statistics.md) and [source workflow](Rosters/Career%20Stats%20Sources.md). Preserve native field layouts, identity mappings, verified capacity reserves and year indices; use real historical rows rather than invented stats. Keep historical display awards separate from the native AYPL/AWPL simulation history. See the feature research for exact fields, limits and validation.

1. Consult current research first; establish the native behavior and input units. Prefer bounded, reversible changes and a single targeted test per distinct behavior; do not change values blindly.
2. Use `Database/*.csv` for editable native tables. Respect `_row`, `_identity`, row order, IDs and opaque metadata. Synchronize verified duplicate records and resolve conflicts explicitly. Keep table-value research in Database/Research; executable offsets, hooks and exclusive binary edits belong to the owning feature.
3. After final opening roster trait/position/experience changes, run `python -B Rosters/reset_tendencies.py --apply` before database import/staging. It mirrors calibrated PTEN (with the native fullback rule) across active club and FA records; see [Overall Formula](Database/Research/Rosters/Overall%20Formula.md#native-tendency-classification-pten). Preserve stored historical rows. For schema or structural roster changes, preserve unknown bytes, field layout and allocator bookkeeping. Verify pinned sources, logical row/identity changes, byte differences and independent readback before promotion. Do not re-export a live game or save indiscriminately over CSVs; an explicitly approved structural rebase must verify all source and destination hashes and keep a rollback.
4. `Database/_Test Import.cmd` imports into the closed test build; `Database/_Stage Installer.cmd` creates verified installer deltas. Read the stage receipt; stale CSV hashes must stop the build. Keep the canonical seed, registry, CSVs and stage synchronized. Presentation-only finance formatting must not change monetary storage or units. The paired finance schema and runtime must agree; preserve the protected-table guard and see the Budgets Technical Guide for exact layout and limits. Keep `Database/Build Data/ReleaseRuntime/MaddenMods.dll` independently pinned so a later partial test build cannot replace the complete release payload.
5. Build runtime modules through `Gameplay/Build-Test.ps1 -Release` for the complete release profile, including the approved quick-sim and coach modules. Verify module status, regression tests and exact feature inputs before promoting a changed DLL. The team-overall display must preserve native simulation values; Edit Player must preserve unrelated fields and use the guarded editor. No separate sidecar mod. The shared `MaddenMods.dll` owns display and gameplay (borderless-window owns the DLL; approved gameplay rules are compiled in and no gameplay INI is required). The launcher verifies its receipt and loads it on launch. Never bundle our former `d3d9.dll`; optional user ReShade owns that slot. Full and Custom plans keep existing feature selection; Vanilla/Core use direct launch.
6. Modular manifests own their exact targets, dependencies and SHA-256 values. Do not create two writers for one archive. Use code/data pins and fail closed; test positive and negative preconditions. Do not weaken a guard merely to get an install to pass.

## Installer and cleanup

- Use the canonical database stage plus the complete base catalog at `Installer_Source/Build Inputs/Catalog`. Protect `Installer_Source/Build Inputs/Baseline Assets`, `Borderless Window/Game`, current seed/stage/runtime and current artwork/controller inputs; existing Local folders can contain required input files; verify dependencies before migrating them to meaningful owner paths.
- Resolve and verify Full, Vanilla Portable, Core Only and applicable Custom plans. Compare the Full mod-owned outputs to the intended test build; local settings are not installer defaults. Bump the four-part installer version and run `Installer_Source/Pack.ps1 -BuildOnly` when asked to build. Verify the embedded catalog without installing or launching the setup; record the exact release path/hash and limitations. Numbered releases are not overwritten; retain the newest three.
- Git: review paths and diffs, commit source/doc changes only, push only when authorized. GitHub draft publication is separate: follow [Releasing](Installer_Source/RELEASING.md) and require Jacob's approval of the exact tested numbered installer. Never publish a draft or rebuild during publication.
- Apply the Mod folder standard cleanup checklist. Preserve active inputs and concise useful findings, not every raw historical experiment. Database keeps five required backups; do not touch outside the authorized scope.

## Artwork and simulator

- [Artwork index](Artwork/TextureIndex.json) is the verified texture-to-file/slot map. Follow indexed filenames/dimensions and preserve unrelated archive entries. Keep stock/extracted assets local and controller art owned by its package.
- The continuous franchise simulator is standalone; it does not ship in the installer. Start from a manually saved Training Camp franchise, use the existing overwrite/checkpoint pipeline and exact-screen resume. Keep game saves and sim run outputs out of Git; retain only necessary evidence and check the current simulator guide.

Use the single existing `MaddenMods.log` for built-in runtime diagnostics; do not introduce a separate permanent per-feature log. Preserve launch reset, component labels and safe concurrent writes. Third-party and temporary developer traces are separate.
