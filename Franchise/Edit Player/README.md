Franchise Edit Player
=====================

Adds Edit to Team Management and right-click, opening the highlighted player. Franchise names are read-only; mapped ratings and appearance controls can be saved. Unsupported bulk changes, invalid position moves and mismatched native layouts are rejected. Standalone editing remains separate. Existing supported franchises can use the editor; no save conversion or separate DLL is needed.

Source/ contains the guarded native editor. Tools/ produces pinned scene fragments under Build Output/, which is local generated output. Tests/ checks allowed edits, rollback and bounded writes. Research/ explains the native route and duplicate-menu diagnosis.

Worked check: in a disposable save, try both Edit paths on the same player. Set Speed 93 to 94 and save normally. Reopen after franchise save/reload and verify speed is 94 while contract/name remain unchanged. Cancel a second edit and verify it did not persist. Restore 93 or discard the disposable copy. See Technical Guide.md for the allowlist and rebuild example.
