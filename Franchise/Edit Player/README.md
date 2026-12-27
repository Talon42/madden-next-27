Franchise Edit Player
=====================

Adds Edit to Team Management and right-click, opening the highlighted player. Franchise names are read-only; mapped ratings and appearance controls can be saved. Unsupported bulk changes, invalid position moves and mismatched native layouts are rejected. Standalone editing remains separate. Existing supported franchises can use the editor; no save conversion or separate DLL is needed.

Source/ contains the guarded native editor. Tools/ produces pinned scene fragments under Build Output/, which is local generated output. Tests/ checks allowed edits, rollback and bounded writes. Research/ explains the native route and duplicate-menu diagnosis.

Worked check: in a disposable save, try both Edit paths on the same player. Set Speed 93 to 94 and save normally. Reopen after franchise save/reload and verify speed is 94 while contract/name remain unchanged. Cancel a second edit and verify it did not persist. Restore 93 or discard the disposable copy. See Technical Guide.md for the allowlist and rebuild example.

### Modern jersey numbers

New draft prospects use a weighted 2026 number distribution. Incoming club players keep an available preferred number (including existing historical numbers); when occupied, native assignment chooses among legal available numbers first. The franchise editor lists legal available numbers, including 0, and keeps a player's existing legacy number only for unchanged position/number. Position moves require a legal number. Same-club duplicates are rejected and existing team reservation bits are preserved. No bulk renumbering of opening rosters or saved players occurs.

Legal ranges: QB 0–19; HB/FB/WR/TE 0–49 or 80–89; OL 50–79; LE/RE and LB 0–59 or 90–99; DT 50–79 or 90–99; CB/FS/SS 0–49; K/P 0–49 or 90–99. LE/RE use the requested edge/LB range instead of the NFL defensive-line range. If every legal number is taken, automatic signing uses the native emergency fallback rather than block roster completion. The editor does not expose out-of-range alternatives. See `Research/Modern Jersey Numbers.md` for source and verification.
