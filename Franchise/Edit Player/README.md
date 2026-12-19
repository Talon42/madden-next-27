# Franchise Edit Player

> Installer 1.2.6.0 contains the guarded Franchise editor. Live testing confirmed two working right-click Edit rows where all eleven stock actions are eligible. The native VM clamps both popup arrays to their declared eleven-element capacity. The desktop repair expands those arrays to twelve elements; see [the technical notes](TECHNICAL.md#duplicate-franchise-popup-edit-19-december-2026) for the live failure evidence and repaired build status.

Adds Edit to the Team Management toolbar and right-click menu. Both should open the highlighted player in the game's native editor. Unmapped field changes are rejected rather than sent through the full native player commit.

**Scope:** Runtime in Gameplay.dll. It supplies guarded copies of data0/UIS_GRP_ALL.dat scenes, not a repacked archive. Franchise menu group/member 16/7 shares a layout with standalone 7/14; the editor is 7/17, and Information is 7/11. Edits target the active PLAY row and can involve DCHT for position changes. The native commit guard is RVA 0x24CE2E. See the [installer handoff](INSTALLER-HANDOFF.md) and [technical notes](TECHNICAL.md) for pinned bytes and field mappings.

**Verify:** Use a disposable franchise save. Test both Edit buttons and Cancel first; confirm the highlighted player, then test one supported edit across normal save/reload. Check the standalone editor separately.
