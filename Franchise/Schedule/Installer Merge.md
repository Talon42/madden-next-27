# Franchise installer merge candidate

> Historical catalog merge and acceptance evidence. For the current build and single-owner packaging flow, use the [installer technical guide](../../Installer_Source/TECHNICAL.md).

The validated scratch behavior is ready for a fresh-install gameplay check. Production manifests, installer releases, the main installation and all saved games are unchanged. The candidate uses the existing Gameplay.dll entry point, without the scratch wrapper, blanket SQL tracing, forced venue routing, offseason recovery callbacks or edited save fixtures. Runtime enablement is supplied by the candidate catalog, not by a developer flag.

## File ownership

| Installed target | Candidate owner | Verified contributors |
|---|---|---|
| data0/DB_TEMPLATES.dat | franchise-2026 | Controller Config alone writes archive member 4 (EVBN). Schedule writes member 3 (OTIW, SCHD, SCHH) and adds opening seed 12; stock seed 7 is byte-identical. Roster evolves members 1, 2, 5 and 9. Game-day capacity touches members 1 and 3, optional fullback changes PLPS/DRPS in member 9, offseason capacity changes only PROR in member 3. |
| data0/DB_TEAMS.dat | franchise-2026 | Validated 400-initial-free-agent roster, not the original 300-player draft. |
| data0/StreamedData.db | franchise-2026 | Existing verified OWFW expansion to 22 records, regenerated from stock. |
| Gameplay.dll | gameplay-kickoff | Existing kickoff, kickoff/punt touchbacks and overtime; adds the franchise module only in the candidate build. |
| d3d9.dll | borderless-window | Existing shipped display loader, unchanged. |
| UIS_LIB_FONTS.dat / STADATA.dat / Xbox assets | controller-config | Existing payloads, unchanged. |

Table comparisons exclude the preceding table's CRC word. The schedule, game-day capacity, and offseason capacity changes in member 3 are in different actual tables. The FA expansion intentionally revises the earlier roster's PLAY/DCHT contribution in member 5; those are consecutive revisions of one owner, not independent mods. The portable baseline is untouched.

For now Full installs one composed archive and Custom selecting Controller Config pulls its verified template dependency. That is not the long-term optional-composition design. For future independently selectable mods, declare contributions by archive, member, table and stable row/field where available. Resolve dependencies, reject duplicate claims by default, and stage one deterministic output per physical file from pinned stock files. A shared table does not imply a collision if claims are independent; a full member replacement reserves all its children. Overrides should name the superseded contribution and require the expected intermediate hash. Keep contributions separate in source and keep the existing installer whole-file safeguard.

## Rebuild and verify locally

1. Run `Gameplay/Build-Test.ps1 -FranchiseCandidate` from the repository. Use the candidate Gameplay.dll output, not its generated display DLL or a diagnostic probe.
2. Run `python -B Franchise/Schedule/stage_installer_candidate.py --vanilla <clean-Patch-6-root> --verified <validated-scratch-root> --controller <controller-only-DB_TEMPLATES.dat> --dll Gameplay/Local/FranchiseCandidate/Gameplay.dll --dest <new-ignored-local-catalog>`. Inputs are local owned files; pinned by SHA-256. The controller-only reference in the scratch install is data0/DB_TEMPLATES.stock.rollback. The script checks the combined archive preserves the exact controller member, validates the expected franchise members/caps, generates the streamed weekly data, and emits one writer for each physical file.
3. Run plans for Vanilla Portable, Core Only, Full and Custom, and confirm known duplicate targets, unexpected stock archive bytes and altered assets are rejected. Run LiveTest.ps1 with the isolated catalog and owned US retail media. It verifies an actual installation and removes its owned game copy. Do not copy the candidate catalog over production manifests yet.
4. Before publishing, launch a fresh candidate installation and verify Xbox Config 1 and glyphs, new-franchise 2026 roster and year label, Play and Sim, 3 preseason and 17 regular-season games across 18 weeks, both postseason games, and offseason into 2027. Repeat against a stock-origin control; do not replace or repair user saves. Verify kickoff/touchback and an overtime flow still use the previously validated rules. A launch of the old scratch binary is not a launch of the new combined DLL.
5. Roll back by discarding the disposable installation and isolated catalog. Keep data archives, compiled payloads, and the complete install out of Git.

## Candidate checks completed

The x86 candidate built and the native gameplay test executables passed. All four installer profiles passed against a hash-pinned baseline fixture. A duplicate DB_TEMPLATES writer, wrong baseline hash, and changed payload each failed as intended. A fresh Full install from the three retail disc images and official Patch 6 verified all 20 declared outputs and portable baseline files; the owned install was removed afterwards. In-game acceptance of the cleaned DLL remains the release gate.

## Preserved scratch evidence

Jacob confirmed the Game of the Week year fix. The scratch trace recorded legacy 2004 → 2026 and 2005 → 2027. The verified 2027 Week 1 save and ranks remain unchanged. The verified offseason copied 2,332 players successfully after raising the live PROR cap to 4,096. Details remain in Integration Evidence and the offseason handoff; historical references to retired probes and disposable logs are not build steps.
