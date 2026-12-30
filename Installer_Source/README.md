# Installer and launcher

Builds the standalone Madden NEXT 27 installer and portable launcher. Public Setup always uses Full; the developer CLI can also resolve Vanilla Portable, Core Only, or Custom. The installer does not bundle the game discs. Only build or test an install when requested.

| Path | Purpose |
| --- | --- |
| Build Inputs/Catalog | Complete private base manifests and verified non-database payloads. |
| Build Inputs/Baseline Assets | Private cover.png, portable version.dll.bin, verified official patch.exe, and signed vc_redist.x86.exe. |
| Build Outputs | Replaceable setup, launcher, developer CLI, and build receipts. |
| Releases | Newest three immutable numbered installers. |
| Test Outputs | Synthetic fixtures, approved integration logs, and bounded rollback artifacts. |
| Tests and Tools | Reproducible offline checks, runtime comparison, and binary-delta utility. |

The database stage and paired MaddenMods.dll come from Database, not a feature-local archive or a partial runtime build. See the [technical reference](TECHNICAL.md) for exact commands and checks and [release approval](RELEASING.md) before publishing.

[Release Candidate Pins.json](Release%20Candidate%20Pins.json) records the exact staged database, runtime, source and committed artwork hashes for the current combined candidate. It does not replace the private local staging inputs or assert a public release.

## Development and sealed stage are separate

Release Candidate Pins.json identifies the sealed local next-installer stage and its historical source hashes at closure. Later standalone simulator tool revisions are not staged runtime changes. The installed development candidate and its exact source overlay are separate and not automatically promoted. See Franchise/Depth Chart/Research/Current Development Candidate.md. The published installer is unchanged.
