# 2026 league identity and franchise test patch

> Historical research and staging notes, kept for reference. For current installed status and the supported edit/test path, start with the [README](../../../Franchise/League%20Data/README.md).

Status: installed in the main test build; the Titans, Rams, and Raiders passed fresh-franchise Stadium Information checks. Not wired into the installer. Source for this batch: [Coaches](../../../Franchise/Coaches/README.md), [Stadiums](../../../Franchise/Stadiums/README.md), [Team Identity](../../../Franchise/League%20Data/Teams/Identity/README.md), and [Markets](../../../Franchise/League%20Data/Franchise/Markets/README.md). Shared archive builders and rollback snapshots stay here.

## Scope
- TEAM changes the three relocated labels and Washington's nickname wherever the 32 active clubs are loaded. Existing team IDs, schedule join keys and TSNA legacy abbreviations remain unchanged. Streamed CTLC and CTLG rename the exact active Washington logo lookup without changing its asset IDs or the historical teams.
- STAD updates 32 primary stadium records and five verified alternates, using 2026 seating and proportionally allocating seat categories for changed capacities. Actual stadium models, turf/roof flags, asset IDs and on-field geometry are unchanged. Jacksonville uses its temporary 2026 capacity.
- CITY updates supported venue city/state text, January and September temperatures and the Rams time zone. Census income and population remain in the source data. Stock population scope mixes city and metro; the owner-mode income field (OWCI.CAVI candidate) has not been demonstrated in the PC UI. No semantic guess changes the live owner-mode economy.
- COCH updates 127 named coaches across the three source representations. Uses the head-coach audit's inclusive 2026 remaining seasons (27 sourced; five one-year defaults), verifies the documented coordinator term where available, and defaults the other named coordinators to one year. Tampa Bay's original defensive coordinator slot remains untouched because the 2026 club has no separately named DC; coach ID, salaries, inherited likenesses, playbooks, free agents and historical rows remain stock. Portrait reference links do not imply asset availability or redistribution rights.

## Rebuild and rollback

From the repo root, run:
```powershell
python -B 'Franchise/League Data/compose_2026.py' . 'F:\Madden 05\MaddenNext27' 'Franchise/League Data' 'Franchise/League Data/Local/Candidate'
```
This expects the exact pre-change hashes hardcoded in the composer, not the patched build, and does not touch the installation. City, stadium, team, and coach modules claim individual fields. The writer rejects overlaps, checks DB checksums and exact readback, and checks player/depth-chart copies and unrelated tables. Rebuild from an authorized baseline containing those exact data files. Keep one installer writer per physical archive, adding changes only after user validation.

The installed patch receipt and original copies of all three archives plus the matching editable roster are under `Franchise/League Data/Local/TestBuild-20261216-090837`. To undo, close the game and restore the files from Before/Game to the main test install's data0 and Before/Roster to Rosters/Local/Current. Verify with Rosters/current_roster.py check and the receipt hashes. Existing saves were not edited.

Smoke test: Play Now team select for Washington, Raiders, Chargers and Rams; start a new cap-on franchise, check Buffalo and Jacksonville stadium screens plus two coaching contracts (Sean Payton five years, Matt LaFleur one-year fallback), then sim into Week 1 and through offseason for hiring. Older saves can embed old data and do not constitute fresh-seed verification. Keep records and runtime offsets untouched.
