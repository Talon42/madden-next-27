Edit Player technical guide
===========================

No UI archive is repacked. Source/MappedEditPreview.cpp validates known stock US Patch 6 scene hashes and supplies in-memory copies: Franchise Team Management 16/7, standalone 7/14, native editor 7/17 and Information 7/11. The commit barrier at RVA 0x24CE2E blocks the unrestricted native commit. MappedEditTrace.cpp applies approved native field writes and the validated derived Overall route. Two original eleven-element popup arrays require twelve slots for all stock actions plus one Franchise Edit.

Source/MappedEdits.h maps stage offset 0x098 to native reversed tag DPSP (PSPD Speed), validated in 0-99. Position 0x004 is 0-20 and also checks the source group's roster floor. Face selection requires exact compatible mapped fields, not an unrestricted raw write.

Hypothetical edit: in MappedEdits.h change the HB source minimum (index 1 of MinimumForPosition()) from 3 to 4. Four HBs cannot leave the group but a fifth can. Update Tests/MappedEditsTests.cpp; run the complete build in Franchise/README.md. It calls Tools/build-flow.py on pinned stock data and compiles the three generated include fragments. In disposable copies test exactly four and five HBs, preserve other fields, and undo by reverting source/test edits and restoring the predecessor DLL. This is not a current game change.

The maintained inspection tool is Tools/inspect-popup.py; it is read-only and requires an explicitly authorized open Patch 6 process and PID. All other generator scripts in Tools/ are dependency components of build-flow.py or offline scene validation. See Research/Native Editor Evidence.md for concise findings.
