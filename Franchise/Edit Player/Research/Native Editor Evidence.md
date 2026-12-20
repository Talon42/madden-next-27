Native editor evidence
======================

Question: can Franchise use the stock editor without opening the standalone route or handing an unsafe whole record to the stock commit?

Verified: group 16/7 and standalone group 7/14 share assets but not accepted mode. The original initializer differentiates create versus selected player at VA 0x64C490. The patched route opens group 7/17 for the currently highlighted PGID. Group 7/11 supplies name labels; copies are locked only for Franchise, leaving the shared standalone editor unchanged.

Failure: both stock and patched actions could be selected when the VM tried to fit an inserted button into the two declared eleven-entry popup arrays. Expanding the arrays to twelve, fixing references for both variants, keeping stock indices, and suppressing the standalone fallback yields one Franchise row. The offline generator checks 51 and 5 references to the two arrays and 298 relative text references before accepting a candidate.

Commit: RVA 0x24CE2E matches bytes before switching the route. Offset/key/max checks and permitted derived values are in Source/MappedEdits.h; rejected mixed edits do not silently partially commit. Native layouts outside the verified variant fall back or reject. Tests/ checks small synthetic writes and the historical user observed speed 94 and recalculated overall persist. A name unlock or arbitrary appearance field is not covered.

Reproduce: python -B "Franchise/Edit Player/Tools/build-flow.py" "Borderless Window/Game/data0/UIS_GRP_ALL.dat" then the shared build and disposable save procedure in Franchise/README.md. Inspect only the selected player's record and cancel behavior; retained old source UI fingerprint is the guard. Old preview DLLs and staged prototypes are not current inputs.
