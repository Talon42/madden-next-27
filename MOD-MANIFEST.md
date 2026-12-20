# Madden 05 mod manifest v1

The installer discovers only `mod.json` files directly inside immediate child directories of the selected catalog root. Folder names are for people; dependencies and profile selection use the stable manifest ID. A catalog contains at most one version for a given ID. There is no downloading, version backtracking, wildcard filename matching, or per-mod installer code.

## Manifest fields

Use UTF-8 JSON with the exact lower-camel field names below. Paths are relative, delimited by `/`, and cannot escape their root. Treat paths as case-insensitive and avoid Windows device names, absolute paths, path traversal, symlinks/junctions, and alternate data streams.

| Field | Rule |
| --- | --- |
| `schemaVersion` | Required integer, currently `1`. |
| `id` | Required stable, lowercase ID, up to 128 characters, matching `[a-z0-9]+(?:[.-][a-z0-9]+)*`, such as `borderless-window`. |
| `name` | Required human-readable name. |
| `version` | Exact numeric `major.minor.patch` with no leading zeros, prerelease or build suffix. |
| `category` | `Core` or `Standard`; neither category is part of the baseline installer. |
| `firstLaunch` | Optional `{ "target": "<relative .exe>" }`. The same mod must supply the final tool as a hash-pinned add or replacement. The launcher offers to open it once before starting Madden, as a normal user. No executable arguments are accepted. |
| `order` | Optional integer; default 0. Smaller numbers precede larger numbers among ready mods; dependency edges take precedence. IDs break ties. |
| `dependencies` | Optional array of `{ "id": "...", "version": "..." }`. A dependency is automatically selected when allowed by the profile, and must install first. |
| `conflicts` | Optional array in the same format; selecting a matching mod fails even if the conflict is declared from only one side. |
| `assets` | Optional array of `{ "id": "...", "path": "Assets/...", "sha256": "..." }`. Put private or generated payloads in an appropriately named ignored `Build Inputs/` or `Build Outputs/` directory owned by the feature; use `Assets/` for tracked redistributable inputs. Legacy catalog paths are maintained only where required. |
| `operations` | Required nonempty ordered array of operations; describe every file the mod creates or changes. |

An omitted relationship version is `*`. A requirement can be an exact `1.2.3` or space-separated comparisons (operators `>=`, `<=`, `>`, `<`, `=`) such as `>=1.2.0 <2.0.0` (all must match). Missing mods, incompatible versions and dependency cycles fail resolution. An order number is not a conflict override.

## Operations

Except for `script`, each operation has `target` (relative to the staged game root), `expectedSha256` and `resultSha256`. Hashes are the raw file's 64 hexadecimal SHA-256 digits. `absent` is an explicit absence precondition, not a wildcard. Use `Get-FileHash -Algorithm SHA256 -LiteralPath <file>` to calculate hashes. For operations consuming an asset, `asset` is the manifest asset ID, not a filesystem path.

| `type` | Extra fields and behavior |
| --- | --- |
| `addFile` | `asset`. Target must be absent; result hash must match payload. |
| `replaceFile` | `asset`. Existing file must match its precondition; result hash must match payload. |
| `binaryDelta` | Uses a manifest asset with original-relative copy and literal runs. Validates input, asset and output SHA-256; supports resizing. |
| `binaryPatch` | `offset` (nonnegative zero-based byte offset), `beforeHex` and `afterHex` (nonempty, equal-length plain hex bytes). Checks whole-file hashes and the bytes at the offset; no splicing or file growth. |
| `patchIni` | `section`, `key`, `value`. Empty section means root. Updates everything after the matched `=`, including any inline comment, or adds a missing section/key. Rejects duplicate targeted sections/keys; preserves recognized encoding/BOM and existing line delimiters. |
| `archiveReplace` | `entry` (relative member path inside an existing ZIP, BIGF or BIG4 archive) and `asset`. Replaces one existing member, preserves other entries, rejects unsafe or ambiguous names and checks whole-archive hashes. BIG replacements write the raw on-disk member payload; they do not recompress proprietary payloads. Madden 05 primarily uses a distinct TERF container for game assets. Native TERF editing is not implemented; use an audited deterministic adapter script or a known-good complete replacement archive. |
| `script` | `asset` points to a PowerShell `.ps1`; use `targets` with entries `{ "target": "...", "expectedSha256": "...", "resultSha256": "..." }` instead of a single top-level target. Use `absent` on one side of a script target to declare creation or removal. Exact mod ID trust is required. Only declared inputs are staged for the script, undeclared output is rejected, and the staged work directory is the current directory and `MADDEN_MOD_STAGE`. No arguments; run non-interactively and without elevation. An approved script must not use the network or change the original game. This staging is **not a security sandbox**; a trusted script runs with the caller's OS permissions. |

First-launch tools are separate from install scripts. They are not run during planning or installation. The installed launcher verifies the tool against the receipt, asks the player before opening it, and remembers their choice locally for that mod version. Vanilla Portable has no first-launch tools.

Two different mods cannot own the same output path even when they change separate offsets, INI keys or ZIP members. For intentional multi-change composition, put the operations into a single mod, pin the hash chain between each operation, and bump that package's version. Declare judgment-based incompatibilities explicitly (for example, two distinct wrappers with distinct file targets but competing runtime hooks).

## Shared database tables

[Database](Database/README.md) is the editing source for exported game tables, not a discoverable installer package. Its `_tables.json` maps CSVs to their exact game archive, member and table. It does not use the mod manifest schema. Do not add `mod.json` for an individual table.

`Database/_Stage Installer.cmd` combines table edits with the audited existing archive contributions. The resulting catalog uses ordinary v1 `binaryDelta` operations with one owner per file for `data0/DB_TEMPLATES.dat`, `data0/DB_TEAMS.dat` and `data0/StreamedData.db`. The build checks that CSV hashes still match the stage, as well as the original file, delta asset and resulting file hashes. Restage after CSV edits. The installer does not read raw CSVs or run the CSV sync tool.

If a mixed mod also needs to change one of these archives, reconcile that contribution during composition instead of declaring a second writer. Keep unrelated operations in their feature mod. Whole-file conflict checks and the v1 schema are unchanged.

## Artwork packs

Put matching PNGs in `Replacements` under the registered [Artwork packs](Artwork/README.md), then stage with `Artwork/Stage Installer.cmd`. Pack metadata and verified mappings are registered in `Artwork/TextureIndex.json`; `_Research` is not a build input. The installer catalog composer accepts the resulting v1 `binaryDelta` operations after checking the PNG, stock archive, result and payload hashes. The installer does not read PNGs or run the artwork adapter. A stale or conflicting artwork contribution stops the build. Whole-file ownership remains exclusive, including when two mods would write different members of the same archive.

## Selection and reproducibility

All profiles start from the existing portable baseline. **Vanilla Portable** adds no mods; **Core Only** enables Core mods and rejects dependencies on Standard mods; **Full** enables all; **Custom** enables explicitly selected IDs and their dependencies, with no implicit Core selection. Full and Custom can fail if they select mutually incompatible mods.

Use a plan before applying. With a clean baseline directory the planner can check first-write preconditions against actual bytes; a plan does not run custom scripts or guarantee a game launch. Installation to a new destination checks each precondition and output hash as operations apply. The mod layer cannot target the existing Play.exe, official patch.exe, version.dll, version.json or installer-owned receipt. A declared engine patch is launchable only if the resulting mainapp.exe matches the locally recorded output hash; this is an integrity check, not a signature. Preserve the generated madden05-build.json build manifest, exact catalog revision, baseline inputs and local payload bytes; the manifest records the resolved order, versions and hashes but cannot recover deleted assets.

See the [borderless manifest](Borderless%20Window/mod.json) for a working four-file package and the Installer_Source/TECHNICAL.md for exact CLI syntax.

## Design references

- [BepInEx plugin guide](https://docs.bepinex.dev/master/articles/dev_guide/plugin_tutorial/2_plugin_start.html): stable identities, hard dependencies and explicit incompatibilities.
- [Cargo dependency resolution](https://doc.rust-lang.org/stable/cargo/reference/resolver.html): exact resolution artifacts separate from authored constraints. This installer deliberately does not implement a package registry or Cargo-style multi-version resolution.
- [Git apply](https://git-scm.com/docs/git-apply): check applicability separately from writing; Madden uses explicit hash preconditions for known portable game builds.


- [WinGet manifest schema](https://learn.microsoft.com/windows/package-manager/package/manifest): separately pin payload identities and hashes.
- [Debian package relationships](https://www.debian.org/doc/debian-policy/ch-relationships.html): fail on cross-package file ownership conflicts rather than overwriting silently.
- [OpenSAGE BIG format](https://github.com/OpenSAGE/Docs/blob/master/file-formats/big/index.rst) and [unvivtool parser](https://github.com/bfut/unvivtool/blob/main/libnfsviv.h): BIGF/BIG4 directory and payload layout. [Madden08 Explorer TERF reader](https://github.com/futurepr0n/Madden08-Explorer/blob/main/Madden08.API/src/IO/TerfReader.cs) documents a different container.

### Binary delta assets

Generate a delta from two exact local files with:

    python Installer_Source/Tools/Make-BinaryDelta.py <original> <modified> <new-output.bdelta>

Pin the delta asset, original target and resulting target separately using SHA-256. Use deltas for local modifications to game data instead of shipping full copies of the modified archives. Inspect delta size before packaging: unrelated files have few reusable spans and can produce a large literal-only delta.

The little-endian stream starts with eight ASCII bytes M05DLTA1, an unsigned 64-bit output length and an unsigned 32-bit run count. Each run contains one kind byte and an unsigned 64-bit length. Kind 0 copies from an unsigned 64-bit offset in the original target; kind 1 contains that many literal bytes. Runs are nonempty, must exactly fill the declared output, and must consume the entire delta. The installer bounds output at 8 GiB and the run count at 1,000,000, rejects out-of-range copies and truncated, unknown or trailing data, and verifies the streamed result before atomic replacement. Delta assets do not run code and still exclusively claim the whole target for conflict detection.
