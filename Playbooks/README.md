Playbooks
=========

This mod changes who lines up in formations without moving the spots or
rewriting the plays. The offline formation archive replaces native FB depth
assignments in formations and packages with existing TE or HB depth slots.
It is not installed as a complete replacement for the live playbooks.

What is here
------------
Tools/build_no_fullback.py - maintained offline builder and verifier.
Tools/special_teams.py - offline KR and reserve-only blocker rules.
Tools/audit_special_teams.py - read-only reference depth chart audit.
Tests/test_special_teams.py - offline selection checks.
Technical Guide.md - data fields, worked example and verification.
Test Builds - local generated trial, not a source file or installer input.

Customize
---------
Set the preferred position/rank pairs in Tools/build_no_fullback.py
under PREFERENCE. The first integer is the native position (1 = HB,
4 = TE); the second is the one-based depth rank. The builder chooses an
unused pair across all packages that share a slot. Carry assignments
and receiving slots in two-TE sets prefer HB2, then a spare HB. Other
slots prefer a TE. Geometry and original assignments stay in place.

From Madden Mods, preview without writing:

    python -B "Playbooks/Tools/build_no_fullback.py"

Named coaching playbooks
------------------------
The 32 team offensive playbooks display the start-of-2026 head coach and
current club abbreviation. Edit BNAM in Database/TEMPLATES.PLAB.4.csv
and TEMPLATES.PLAB.9.csv (same BGID and BOFF); keep both mirrors equal,
generic 12 labels unchanged, and use at most 20 ASCII characters.
The name does not change the playbook assignment, formations, plays or
coach strategy. The authoritative coach list is
Database/Research/Coaches/2026-week1-coaches.csv. Playbook assignment is
checked against TEAM.TOPB and COCH.CPID. The installer validates the
full controller member plus the exact name-only changes.

See Technical Guide.md for the test build command and limitations.
For the opening roster, menus, Quick Sim and draft status, see
Fullback Removal/README.md.
