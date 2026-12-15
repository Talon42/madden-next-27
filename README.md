# Madden 05 Mods

**New here?** Double-click `Mod Menu.cmd` in File Explorer and press **1** for the [beginner guide](START%20HERE.txt). Press **2** to check the mods or **3** to rebuild the launcher and setup. To play, use `Play.exe` in your installed game folder.

Windows PC mods and tools for Madden NFL 2005. Each mod gets its own top-level folder with source, instructions, test results, and known limitations.

| Mod | Status |
| --- | --- |
| [Borderless Window](Borderless%20Window/) | Patch 6 preview: borderless, monitor picker, and verified menu and gameplay rendering through 4K. |
| [Controller Config](Controller%20Config/) | Xbox bindings and button graphics. |
| [Gameplay](Gameplay/) | Standard kickoffs and kickoff touchbacks at the 35. Punt touchbacks stay at the 20. |

The [Controller Config package](Controller%20Config/) includes Xbox bindings and installed glyphs. [Artwork/Controller/Xbox](Artwork/Controller/Xbox/README.md) contains their source graphics.

Keep game installs, EA assets, disc images, saves, local paths, and build outputs out of Git. Test on a separate game copy.


## Manifest installer

The [portable installer](Installer_Source/README.md) ships as one Madden27Next.exe with the verified manifest catalog and current mod payloads embedded. No adjacent Mods folder is needed. Players supply their three original US retail disc images. Setup already includes official Patch 6, builds the baseline and applies the bundled mods. The public installer always installs all bundled mods and records the exact installed build. Profile selection and read-only plans are available in the developer CLI. [Manifest v1](MOD-MANIFEST.md) and [AGENTS.md](AGENTS.md) describe the required workflow for future mods.

Borderless Window and Controller Config are Standard packages. Their binary payloads and the baseline installer assets are deliberately local; neither the repository nor a dry run is a playable install.
