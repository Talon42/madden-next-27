# Startup videos - technical guide

Source/StartupVideos.cpp checks the US Patch 6 image, installed flag and original instructions. Source/BootCalls.h changes only the two guarded CALL instructions in process memory; it does not edit mainapp.exe on disk or replace video files. Tests/BootCallsTests.cpp verifies expected bytes and rejection of an altered signature.

This feature has no editable settings. The [complete runtime build](../Gameplay/TECHNICAL.md) runs the checks without launching Madden. If testing a candidate, use an explicitly authorized closed build and expect just the two opening movies to be absent. Verify normal menus and the MaddenMods.log module status. Restore the prior exact shared DLL if necessary; do not disable the patch signature for testing.
