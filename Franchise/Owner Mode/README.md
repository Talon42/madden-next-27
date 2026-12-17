# Owner Mode: City and Stadium Information

- City Information shows **Metro Area**, **Metro Size**, **Free Agent Interest**, and larger **In State Teams** logos. Average Income stays on the screen and reads the shared Database export.
- Stadium Information still uses the venue's real location. If its team selector fails, the display retries the same lookup against the current franchise instead of immediately showing the Maitland fallback.
- The relocation picker still shows the selected destination. The logo strip is based on the standard team alignment; it is not a live realignment map. The game keeps its stock count when it cannot match a strip.

The installer catalog uses this package with Borderless Window 1.3.0, the only package that supplies d3d9.dll. This package changes four Owner Mode scenes in data0/UIS_GRP_ALL.dat with a verified archive delta, and supplies the runtime's feature markers and transformed stock team thumbnail strips. The income data is separate: OWCI.CAVI in data0/StreamedData.db is staged through Database, not this UI package. No save data is included.

For the next approved installer test, open City Information, Stadium Information, and Relocate > Other. Compare New York City against East Rutherford, check the logos during Quit/Cancel, and check Baltimore remains Baltimore when moving between screens. See the [research notes](Research/State%20Logos.md) for the patch and test details.
