# Madden 05 Mods: contributor instructions

Scope: this repository. The game installation is not the development workspace.

## Layout

- `Installer_Source/`: portable baseline builder, manifest installer and tests. The official patches, existing portable `version.dll` and required launch/configuration components remain baseline inputs, not discoverable mods.
- `Installer_Source/Local/BaselineAssets/`: locally supplied baseline inputs. Discs and original game assets stay outside the repository.
- One immediate subfolder per mod, with a versioned `mod.json` in that folder. See [mod manifest v1](MOD-MANIFEST.md) and [Borderless Window](Borderless%20Window/README.md).
- `<mod>/Local/Assets/`: local installer payloads. Check in source, instructions, fixtures made from synthetic inputs, and manifests; do not commit game files, saves, binaries, large assets, release archives, traces or playable installs.
- The standalone release contains only MaddenNext27_Installer.exe, including the verified official Patch 6 resource. Keep the unbundled official patch and installer cover out of Git. Build its embedded catalog from verified, manifest-declared payloads. The public GUI always installs the full bundle; profile selection and dry runs are developer CLI functions. Keep the developer CLI, working catalogs, test assets and external artwork packs out of this release.
- Installer releases follow [the approval-only draft workflow](Installer_Source/RELEASING.md): explicit approval of a locally tested numbered build is required. Upload only MaddenNext27_Installer.exe, never rebuild during release, and never publish the draft.
- Never put a full test installation inside Installer_Source. Do not create a scratch game install without Jacob's explicit permission. Approved installer scratch tests must remove their owned copy and the empty _Installer Test Scratch parent. Retain small logs and receipts.
- Keep all Madden mod work, including simulator runs, local builds, diagnostics, and backups, under `F:\Madden 05`. Use the relevant ignored `Local/` folder for active work. If a task requires creating a file outside that root, ask Jacob for approval first and explain why.
- Use ignored `Local/` folders for builds and temporary work. Use the designated test install at `F:\Madden 05\MaddenNext27` for authorized game tests, unless Jacob specifies a different path. Do not patch the original media or baseline in place.

## Database tables

- Use the raw CSVs in [Database](Database/README.md) as the local editing source for exported tables. One CSV maps to one physical table. [The Table Index](Database/_TableIndex.md) lists the archive and entry; [the Table Dictionary](Database/_TableDictionary.md) lists native field codes and meanings. `_tables.json` is the table map used by the tools, not an installer manifest. Team exports are named `TEAMS.<club>.<table>.csv`.
- Put table-value experiments, source data and evidence in `Database/Research`. Keep executable hex edits, raw binary layout changes, DLL hooks and injection, artwork, and runtime behavior with their feature mods. An exclusive table in a mixed mod can stay with that mod; if multiple features edit the same table, use the shared Database workflow. Document the game file, archive entry and fields for table edits, and exact offsets and expected bytes for raw patches.
- Promote only approved fields. Do not re-export a live game or test save over the editable CSVs. Preserve native field names, rows, and IDs. Review proposed syncs across verified copies; keep intentionally different records separate and resolve conflicts explicitly. Mark unverified definitions as unknown in the dictionary.
- Use `Database/_Test Import.cmd` with the game closed. It backs up replaced archives and synced CSVs under timestamped `Database/Backup/` folders and leaves saves alone. Use `Database/_Stage Installer.cmd` to prepare pinned deltas; an out-of-date stage fails rather than packaging older CSVs.
- Do not add a separate `mod.json` or a second archive writer for table values. Keep raw game table exports, seeds, backups, generated deltas, and local catalogs out of Git.

- For binary edits, schema changes, and save migrations, verify the source layout and engine-owned metadata before writing. Prefer changing only the intended fields; preserve unknown bytes, record identities, and bookkeeping. Check the output with a byte diff and an independent readback of the relevant invariants. Reject unexpected inputs or changes. Do this offline first, then run one targeted in-game test per distinct behavior or boundary; repeat only when new evidence warrants it.

## Mandatory workflow

1. Before designing a fix, look for documented analogous issues and established solutions upstream. Record sources and what is applicable in the mod README or research notes.
2. Define the smallest independent module and choose **Core** (required project-wide enhancement, still separate from the installer) or **Standard** (optional feature). Give it a stable ID. For independently packaged mods, add `mod.json`. Document build, staging, installation, rollback and supported baseline requirements. Include origin/licensing and exact staging steps for all external or offline assets.
3. Declare dependencies, conflicts and all writes. Pin the raw SHA-256 of each asset, the original hash or explicit absence of every target, and the expected result hash. Prefer native declarative operations; only use an audited, explicitly trusted script if none fits. Declare whole-file conflicts even for edits to a single key or archive member. Do not loosen preconditions to make a dirty build succeed.
4. Run the installer tests and dry-run Vanilla Portable, Core Only, Full and the applicable Custom selections. Include positive and negative tests for known conflicts, missing or altered assets, dependencies and unexpected file content. Verify that a conflict fails instead of silently overriding another mod. For a declared first-launch tool, verify its receipt hash, one-time prompt, and normal-user launch before elevation.
5. Verify in the designated test install, or use an explicitly approved disposable install for a fresh-install test. Run the verifier. Launch the integrated game and exercise affected features plus at least game startup and one representative gameplay flow. Record profile, build manifest, tested cases and any limitations. Rebuild a vanilla install to recover rather than modifying original media or treating unknown files as stock.
6. Inspect staged Git paths, keep generated binaries and playable files local, bump the mod version when manifest behavior or payload bytes change, and commit source/docs/tests only. Do not change a published version's pinned hashes to make an unrelated local build install.

For exact commands and available fixtures, see the [project README](README.md).

## Artwork

- Use [Artwork/TextureIndex.json](Artwork/TextureIndex.json) as the single map from PNG names to verified game files and slots. Keep entries even without replacements. Export references, then edit copies in `Replacements` with the indexed filename and dimensions. Only commit redistributable art.
- Use [the Artwork guide](Artwork/README.md) for exports and external work folders. Run `Artwork/Test Import.cmd` with Madden closed to test, and `Artwork/Stage Installer.cmd` after edits or removals. Preserve archive hashes, unrelated entries, and single-writer ownership. Controller art stays in the Controller Config package.
- Keep build scripts in `Artwork/_Tools`, local stock and output in `Artwork/_BuildData`, and optional notes and design files in `Artwork/_Research`. Put ignore rules in the repository root `.gitignore`; don't add per-folder ignore or placeholder files.

## Gameplay rules

Keep gameplay-rule source under Gameplay, with one directory per ruleset. The versioned Gameplay.dll entry point is optional and is loaded by the existing Native Display d3d9.dll; do not put gameplay logic in the graphics DLL or add another manifest that writes d3d9.dll. Each gameplay patch must target a supported executable hash, validate the exact code or data it expects, and leave stock play intact when it cannot verify a match. Rules own their configuration, supported builds, patch checks and reported status. Register each rule explicitly in Gameplay/Runtime/ModuleRegistry.cpp. Keep the central runtime rule-agnostic, report partial or failed initialization in Gameplay.log, and use live polling only for development. See Gameplay/README.md for testing and packaging.
