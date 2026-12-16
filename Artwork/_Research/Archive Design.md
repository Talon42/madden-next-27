# Madden 05 artwork

Artwork packs are built by verified adapters before installation. This document retains the original design for broader archive composition; the current Newspaper adapter edits registered indexed MMAP members and stages ordinary v1 binary deltas. Do not add an independently discovered mod.json to an artwork source folder.

## Source and distribution

- Keep pack source notes, attribution, and eventually versioned manifests under `Artwork/<pack-id>/`. Put editable masters, exports, temporary unpacked files, and built packs under `Artwork/_BuildData/` (Git-ignored). Only check in small, redistributable artwork when useful; never check in stock game assets or generated game archives.
- Keep the setup EXE small. Publish versioned artwork packs as separate GitHub Release assets rather than committing every runtime texture to Git history. Package by feature (for example, uniforms or menus), and split a pack into numbered payload files if needed to stay under GitHub's per-file limit. Publish only artwork we have the right to distribute.
- A release catalog should pin each pack's ID, version, compatible game/installer versions, payload filenames, sizes, SHA-256 hashes and dependencies. The same pack should work from a user-supplied local file or a verified download. Include only manifests and game-ready replacement payloads in those packs, not PSDs, tests, tooling, or executable scripts.

## Proposed archive contract (not implemented)

Each contribution identifies the destination by **game-relative archive path + archive format + stable member identity**. The identity is discovered from the target archive, not inferred from a source filename or a byte offset. If a container has no unique names, use a format-specific key tied to the verified baseline; reject ambiguous lookups. Nested asset containers add another identity level where needed.

| Field | Purpose |
| --- | --- |
| Pack ID, version, dependencies | Resolve selected packs and order explicit chains. |
| Target archive, format, baseline SHA-256 | Select a supported archive variant from the patched base game. |
| Member identity and operation | Declare which entry is replaced or changed. A script *inside* the game archive is a member, not an installer script. |
| Expected and resulting member SHA-256 | Pin the exact before/after bytes at the adapter's declared member representation. |
| Payload asset ID and SHA-256 | Connect the operation to a verified file in the pack. |

The installer should resolve pack dependencies, group contributions by archive, then open each archive from a verified baseline, apply all member changes to a staging copy, and write **one** output archive. Independent members don't need an artificial code-first or art-first rule. Use a stable tie-breaker for reproducibility only. Two writes to the same member fail unless an explicit dependency orders them and the later operation requires the exact output of the earlier one. Whole-archive replacements, raw binary patches to the container, and opaque scripts that write that container remain exclusive until converted to compatible member-level operations. Never resolve a write conflict by silently picking a winner.

Example: a UI mod replaces a menu script and an artwork pack replaces a texture, both inside the same `.DAT`. Those can merge if they target separate, verified members. If both change the same texture, reject the selection unless the later operation explicitly depends on and verifies the earlier output. If a texture and script must ship together, declare that as a dependency.

Dry-run should report affected archives and members, conflicts, missing payloads, and unsupported baselines without writing game files. Verify all outputs before installing; the receipt records baseline, selected packs, ordered contributions, adapter version and final archive hashes. Upgrades and disabling packs should rebuild the affected archive from the verified baseline plus the remaining selection, not try to undo changes in place.

## First implementation gate

[QuickBMS lists a Madden TERF extraction script](https://mirror.aluigi.org/quickbms_list.php); that is not proof that it can safely repack the target game archives. The current installer supports ZIP/BIG member replacement and still considers each target file exclusive. Before changing that policy, choose one real Madden 05 archive and verify an unmodified round trip, untouched member preservation, a size-changing member replacement, mixed script/art edits, identical output on repeated builds, conflict rejection, and loading the changed assets in-game. Do not ship TERF changes until the applicable format variant passes.

GitHub documents separate limits for [regular Git files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) and [Release assets](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).

Controller artwork lives under [Controller/Xbox](Controller/Xbox/README.md), with verified art archives under the Artwork root _BuildData/Stock folder. Runtime code, scripts, bindings and generated patch payloads live in [Controller Config](../../Controller%20Config/README.md).
