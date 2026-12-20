Owner Mode technical guide
==========================

MNXT v1 is a CRC-checked section container. OUIM contains OSL2 logo rows; FEAT is a four-byte little-endian mask (1 Franchise 2026, 2 History, 4 Skip Startup Videos). Duplicate or invalid sections fail closed. Use the canonical package, never hand-edit MaddenMods.NEXT or add legacy .poc files. Owner labels patch four archive scenes, while owner data and game code have separate owners.

Source/CityFieldsPoc.h, Interest(int pop), returns Unknown below 1, Low through 500000, Medium below 3000000, otherwise High. This is not a free-agent engine mechanic. Example code edit: for a 550000 city to show Low instead of Medium, move the 500000 cutoff to 600000 and update both boundary static assertions in that file. Use the full build and controlled rollback in Franchise/README.md. Compare 550000 and 650000 city displays, NYC/East Rutherford stadium selection, and the logo count. Revert the source and test DLL to undo. No data row is changed by this example.

Tools/build_city_field_labels.py takes a hash-matching original UI archive and a new output archive. Tools/build_state_logo_strips.py takes save/context, native thumbnails, and a new output; both support --help and make local candidates only. Review the result before affecting the canonical package. Tests/NextBundleTests.cpp covers native bundle policy. Research/State Logos.md records verified fallback and remaining limitations.
