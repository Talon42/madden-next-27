# Madden 05 Mods: contributor instructions

Scope: this repository. The game installation is not the development workspace.

## Layout

- `Installer_Source/`: portable baseline builder, manifest installer and tests. The official patches, existing portable `version.dll` and required launch/configuration components remain baseline inputs, not discoverable mods.
- `Installer_Source/Local/BaselineAssets/`: locally supplied baseline inputs. Discs and original game assets stay outside the repository.
- One immediate subfolder per mod, with a versioned `mod.json` in that folder. See [mod manifest v1](MOD-MANIFEST.md) and [Borderless Window](Borderless%20Window/README.md).
- `<mod>/Local/Assets/`: local installer payloads. Check in source, instructions, fixtures made from synthetic inputs, and manifests; do not commit game files, saves, binaries, large assets, release archives, traces or playable installs.
- The standalone release contains only MaddenNext27_Installer.exe, including the verified official Patch 6 resource. Keep the unbundled official patch and installer cover out of Git. Build its embedded catalog from verified, manifest-declared payloads. The public GUI always installs the full bundle; profile selection and dry runs are developer CLI functions. Keep the developer CLI, working catalogs, test assets and external artwork packs out of this release.
- Installer releases follow [the approval-only draft workflow](Installer_Source/RELEASING.md): explicit approval of a locally tested numbered build is required. Upload only MaddenNext27_Installer.exe, never rebuild during release, and never publish the draft.
- Never retain or create a full test installation inside Installer_Source. Use the installer test scripts, which remove their owned scratch copies after verification and remove the empty _Installer Test Scratch parent; place any explicitly retained gameplay test copy outside Installer_Source, then remove it when the test ends. Retain small logs and receipts instead of whole game trees.
- Use ignored `Local/` folders for builds and temporary work. Use fresh disposable destinations when verifying. Do not patch the original media, baseline or a known-working installation in place.

## Mandatory workflow

1. Before designing a fix, look for documented analogous issues and established solutions upstream. Record sources and what is applicable in the mod README or research notes.
2. Define the smallest independent module and choose **Core** (required project-wide enhancement, still separate from the installer) or **Standard** (optional feature). Give it a stable ID. Add `mod.json`, human-readable build, staging, installation and rollback instructions, and supported baseline/build requirements. Include origin/licensing and exact staging steps for all external or offline assets.
3. Declare dependencies, conflicts and all writes. Pin the raw SHA-256 of each asset, the original hash or explicit absence of every target, and the expected result hash. Prefer native declarative operations; only use an audited, explicitly trusted script if none fits. Declare whole-file conflicts even for edits to a single key or archive member. Do not loosen preconditions to make a dirty build succeed.
4. Run the installer tests and dry-run Vanilla Portable, Core Only, Full and the applicable Custom selections. Include positive and negative tests for known conflicts, missing or altered assets, dependencies and unexpected file content. Verify that a conflict fails instead of silently overriding another mod. For a declared first-launch tool, verify its receipt hash, one-time prompt, and normal-user launch before elevation.
5. Apply to a fresh disposable portable install and run the verifier. Launch the integrated game and exercise affected features plus at least game startup and one representative gameplay flow. Record profile, build manifest, tested cases and any limitations. Rebuild a vanilla install to recover rather than modifying original media or treating unknown files as stock.
6. Inspect staged Git paths, keep generated binaries and playable files local, bump the mod version when manifest behavior or payload bytes change, and commit source/docs/tests only. Do not change a published version's pinned hashes to make an unrelated local build install.

For exact commands and available fixtures, see the [project README](README.md).

## Artwork packs

Keep authored graphics and art notes under Artwork, grouped by what they replace. Xbox source images, masters and final PNGs live in Artwork/Controller/Xbox. Controller scripts, runtime headers, DLLs, bindings and installer payloads belong in Controller Config; do not create a second root controller artwork package.

Use [Artwork/README.md](Artwork/README.md) for the artwork workspace and proposed archive composition contract. The current whole-file conflict policy remains in force until member-level support is implemented and verified. Keep large masters, generated archives and local pack files in ignored local storage.

## Gameplay rules

Keep gameplay-rule source under Gameplay, with one directory per ruleset. The versioned Gameplay.dll entry point is optional and is loaded by the existing Native Display d3d9.dll; do not put gameplay logic in the graphics DLL or add another manifest that writes d3d9.dll. Each gameplay patch must target a supported executable hash, validate the exact code or data it expects, and leave stock play intact when it cannot verify a match. Rules own their configuration, supported builds, patch checks and reported status. Register each rule explicitly in Gameplay/Runtime/ModuleRegistry.cpp. Keep the central runtime rule-agnostic, report partial or failed initialization in Gameplay.log, and use live polling only for development. See Gameplay/README.md for testing and packaging.
