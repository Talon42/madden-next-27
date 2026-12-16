# 2026 roster college correction

Use the pinned Madden 27 roster export as the player source. The first
conversion used template colleges, and the modern PCOL IDs cannot be copied
directly into the legacy IDs. Resolve the source PCOL to a school, then map
to Madden 05's COLL table. Match the original conversion's stored name
widths and use age/height when multiple Madden 27 rows have that same name.

The modern college-label lookup is the pinned [Madden 27 Roster Builder
college table](https://github.com/Kingston5390/madden27-roster-builder/blob/60d591891eb094fa16708d18e6a4add4aa4381e4/lib/colleges.json)
(MIT; inferred from roster/draft entries and ESPN). The script pins the
download independently. Madden 05 StreamedData.db is authoritative for
existing legacy IDs. The script explicitly maps abbreviations and older
names, and fills source gaps from official team, school, and NFL records.
Texas A&M keeps legacy ID 215 (39 players); East Texas A&M and Texas A&M
Kingsville are different schools. The five players with the modern
no-college code use the existing No College entry.

The candidate checks all 2,381 modern stock-roster and free-agent players;
2,353 legacy PCOL fields needed correction. It adds 52 missing schools
at IDs 277-328, leaves the original 277 records in order, and preserves
every other StreamedData table byte-for-byte. Both roster archives undergo
readback and comparison. The installer was not changed.

Installed in MaddenNext27 and synchronized with Local/Current. Startup
passed. Verify a new franchise's existing-school case (Lamar Jackson,
Louisville) and an appended-school case (Dallas Goedert uses the existing
South Dakota State entry; Tyreek Hill uses the new West Alabama entry).
Existing franchise saves keep their original roster data.

Rebuild the offline candidate from the reviewed baseline Current:
download the pinned raw JSON, then run stage_colleges.py with the install
directory, local JSON path, and an unused --out directory. The script
refuses changed input hashes or dirty Current edits. Read
Local/CollegeCandidate-2026/receipt.json and colleges-audit.csv for
old/new archive hashes and player-level mapping. Rollback copies in
Local/History/BeforeCollege2026 cover both game data and Current.

For installer integration, preserve the shared DB_TEMPLATES and DB_TEAMS
merge, and stage the matching StreamedData with the exact original and
result hashes. Do not ship only the roster archives: IDs 277-328 require
the matching school table.
Jacob confirmed the colleges looked correct in a fresh franchise. Handedness audit: all 108 QBs, 52 kickers, and 42 punters matched the pinned Madden 27 source. No handedness changes were needed.
