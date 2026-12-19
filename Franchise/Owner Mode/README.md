# Owner Mode: City and Stadium Information

- City Information shows **Metro Area**, **Metro Size**, **Free Agent Interest**, and larger **In State Teams** logos. Average Income stays on the screen and reads the shared Database export.
- Stadium Information still uses the venue's real location. If its team selector fails, the display retries the same lookup against the current franchise instead of immediately showing the Maitland fallback.
- The relocation picker still shows the selected destination. The logo strip is based on the standard team alignment; it is not a live realignment map. The game keeps its stock count when it cannot match a strip.

Installer 1.2.4.0 introduced the Owner Mode bundle. Installer 1.2.5.0 also folds the Franchise 2026, Franchise History and Skip Startup Videos memberships into that bundle. The UI layout still patches four scenes inside data0/UIS_GRP_ALL.dat. The existing d3d9.dll reads MaddenMods.NEXT, which contains the transformed team logo strips and identifies the installed Owner Mode package. Its four features are always on when the package is present; there is no new settings file, injector, or DLL. Fresh installs no longer contain the four Owner*.poc files. Owner Mode city/stadium UI is in the display component; Gameplay reads the bundle for its own feature membership. The income data is separate: OWCI.CAVI in data0/StreamedData.db is staged through Database, not this UI package. No save data is included.

For the next approved installer test, open City Information, Stadium Information, and Relocate > Other. Compare New York City against East Rutherford, check the logos during Quit/Cancel, and check Baltimore remains Baltimore when moving between screens. See the [research notes](Research/State%20Logos.md) for the patch and test details.


## Bundle maintenance

The top-level file MaddenMods.NEXT is installer-generated data, not a file for players to edit. This package owns the single installer write. The version-1 format uses an MNXT header, a version, a section count, and a CRC32. Each section has a sorted unique four-character tag and a length. OUIM carries the existing OSL2 logo rows unchanged and represents Owner Mode installation, not a set of user switches. Gameplay 1.7.2+ uses the same container. The installer writes a single selected-package bundle: OUIM retains the exact logo rows and FEAT is a four-byte little-endian membership mask (1 Franchise 2026, 2 Franchise History, 4 Skip Startup Videos). This is generated data, not player configuration. Gameplay honors the old loose markers only for pre-bundle or original OUIM-only installs. Missing features in a new bundle stay off. Per-franchise ScheduleRanks snapshots are not installer assets.

To reproduce the migration, run stage_next_bundle.py against a verified pre-bundle installer catalog, the rebuilt existing display DLL, and a new candidate folder. Verify the resulting runtime data with NextBundleTests.cpp and resolve all installer profiles before promotion. The old stage_owner_ui.py is the historical 1.0.0 baseline generator, not the current installer path.

Older installs without a bundle can still use their legacy files with the new reader. A malformed bundle fails closed and logs the error rather than falling back to loose files. The installer creates a new destination; it does not remove files from an existing game installation. Its own install receipt and unrelated Gameplay module markers are unchanged.
