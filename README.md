# Madden 05 Mods

Windows PC mods and tools for Madden NFL 2005. Each mod gets its own top-level folder with source, instructions, test results, and known limitations.

| Mod | Status |
| --- | --- |
| [Borderless Window](Borderless%20Window/) | Patch 6 preview: borderless, monitor picker, and verified menu and gameplay rendering through 4K. |

Keep game installs, EA assets, disc images, saves, local paths, and build outputs out of Git. Test on a separate game copy.


## Manifest installer

The [portable installer](Installer_Source/README.md) builds the stock Patch 6 baseline and then installs the selected manifest catalog. It supports Vanilla Portable, Core Only, Full and Custom, plus read-only plans and a reproducible installed-build record. [Manifest v1](MOD-MANIFEST.md) and [AGENTS.md](AGENTS.md) describe the required workflow for future mods.

Borderless Window is the initial Standard package. Its binary payloads and the baseline installer assets are deliberately local; neither the repository nor a dry run is a playable install.
