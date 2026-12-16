# Skip startup videos

Skips the EA Sports intro and the random player clip. It leaves later menus and game movies alone.

- **What ships:** [the installer manifest](Installer/mod.json) adds `SkipStartupVideos.enabled`. A compatible `Gameplay.dll` supplies the code. See [technical notes](TECHNICAL.md) for staging and rollback.
- **Exact change:** two five-byte instructions in the running US Patch 6 `mainapp.exe`: at RVA `0x1E21A0`, `E8 5B 31 00 00` becomes `90 90 90 90 90`; at `0x1E21D4`, `E8 27 31 00 00` becomes the same five bytes. [Source](BootCalls.h) checks both sites first. `data0/MOVIEDAT.dat` and `data0/UIS_LIB_FMV.dat` are not edited.
- **To bring the intros back:** close Madden, move `SkipStartupVideos.enabled` out of the game folder, then reopen. Check that the game still reaches the main menu on your selected display.

[Technical notes and movie trace](TECHNICAL.md).
