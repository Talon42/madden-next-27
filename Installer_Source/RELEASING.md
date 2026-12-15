# Installer release workflow

Create a GitHub **draft** only after Jacob tests a numbered installer locally and explicitly asks to release that version. A successful build, a push to main, or a prior approval for another version is not release approval. Never rebuild, substitute a newer build, or publish the draft as part of this workflow.

1. Record the approved four-part version and SHA-256 of the exact build. The only upload is `Installer_Source/Local/Releases/MaddenInstaller_<version>/MaddenNext27_Installer.exe`. No separate patch binary, disc images, saves, receipts, or extra attachments. GitHub may display its own source archives once a tag is published.
2. Identify the matching source commit already on GitHub `main`. Use the build record, not necessarily the latest commit. For local build 1.2.1.0, the installer source changes are at `2064e93fd0a1cf517a8a8a6effd242b6293596dc`. Later documentation or test-only changes did not rebuild that installer.
3. Write short notes for players based on what is actually included. Group related changes and omit internal logs, tooling, and unverified claims. Example: **Franchise** | Updated schedule for 2026.
4. Preview locally. This checks the embedded version, official patch, mod catalog, and installer SHA-256 without contacting GitHub or editing release state.

```powershell
.\Installer_Source\New-InstallerReleaseDraft.ps1 -Version 1.2.1.0
```

Once Jacob explicitly approves the tested build, run from this Windows checkout with [GitHub CLI](https://cli.github.com/manual/gh_release_create) signed in to an account with release write access. Pass the recorded hash, matching full Git commit, and player-facing notes. Use one `'Area | Player-facing change'` string per bullet.

```powershell
.\Installer_Source\New-InstallerReleaseDraft.ps1 -Version <approved-version> -ApprovedSha256 <hash-of-approved-local-build> -SourceCommit <full-commit> -Change 'Franchise | Updated schedule for 2026' -CreateDraft
```

The script checks the target repository and source version, refuses to overwrite existing tags or releases, and verifies that the GitHub draft has exactly one uploaded asset with the approved size and SHA-256. If a partial draft exists, inspect it; do not automatically overwrite or publish it. Send Jacob the draft link and leave it unpublished. There is no self-hosted runner, repository secret, scheduled job, or automatic release trigger.
