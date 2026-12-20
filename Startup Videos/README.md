# Skip startup videos

Skips the two startup movies. Menus, sounds, presentation videos and their files remain untouched. This is part of MaddenMods.dll and selected via the installer-built MaddenMods.NEXT bundle, not an independent DLL or INI setting.

No source or roster edit is needed to turn the feature on in a selection that includes it. Verify Madden opens the main menu without the two movies and MaddenMods.log reports Startup videos active. Compare with the mod selection omitted if needed. There is no configurable timing or individual movie toggle.

Source contains the guarded patch; Tests checks the exact two callsites and rejects a changed signature. Installer holds the pinned feature marker/manifest used to compose the bundle, not an instruction to create an installed loose marker. See [native patch and rebuild](TECHNICAL.md).
