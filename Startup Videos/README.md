# Skip startup videos

Skips the EA Sports intro and the random player clip. It leaves later menus and game movies alone.

- **What ships:** In the current Full package, the installer folds the startup-video manifest marker into the shared MaddenMods.NEXT data file. Gameplay.dll supplies the code. Older installer catalogs still install the original loose marker.
- **Exact change:** two five-byte instructions in the running US Patch 6 `mainapp.exe`: at RVA `0x1E21A0`, `E8 5B 31 00 00` becomes `90 90 90 90 90`; at `0x1E21D4`, `E8 27 31 00 00` becomes the same five bytes. [Source](BootCalls.h) checks both sites first. `data0/MOVIEDAT.dat` and `data0/UIS_LIB_FMV.dat` are not edited.
- **Legacy installs only:** moving SkipStartupVideos.enabled out of the game folder restores the intros on next launch. New Full installs have no user switch; a developer Custom profile can omit Skip Startup Videos.

[Technical notes and movie trace](TECHNICAL.md).
