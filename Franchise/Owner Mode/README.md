Owner Mode: City and Stadium Information
========================================

City screens display Metro Area, Metro Size, Average Income, Free Agent Interest and larger In State Teams logos. Stadium Information retries a failed team lookup using the selected franchise rather than showing Maitland. The relocation screen still uses the selected city; logo strips are standard alignment, not a live map. Free Agent Interest here is display-only and does not change signing logic.

MaddenMods.dll reads the selected package in MaddenMods.NEXT. No new loose file, user switch or save conversion. The layout delta and bundled assets live with the canonical package at Installer_Source/Build Inputs/Catalog/Owner Mode. Source/ contains display hooks and bundle parser, Tests/ validates the format, Tools/ regenerates reviewed asset candidates, and Research/ covers observed UI behavior.

Worked example: Database/STREAM.OWCI.csv owns CAVI, raw income dollars. Resolve the exact city identity, temporarily raise one row from e.g. 70,000 dollars to 71,000, keeping keys unchanged, and use Database/_Test Import.cmd with Madden closed. Open the same city's Average Income and check an unedited city. Restore the row and import to undo. It does not change cash or population. See Technical Guide.md for a code-edit example.
