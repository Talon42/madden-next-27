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

See Technical Guide.md for the test build command and limitations.
For the opening roster, menus, Quick Sim and draft status, see
Fullback Removal/README.md.
