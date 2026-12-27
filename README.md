# Madden NEXT 27 | PC Edition

<img src="docs/images/cover.png" alt="Madden Next 2027 PC Edition cover featuring Ray Lewis" width="390">

MaddenNext27 is a Windows PC mod for the original Madden NFL 2005. The portable setup includes official Patch 6 and installs the bundled mods together.

## Requirements

- The **three original US retail Madden NFL 2005 PC CDs**, available as their original disc-image files. If you've stored all three original images in a single PC ISO, extract the three images to a folder first. The current installer verifies each disc separately and **does not read a single combined game ISO directly**.
- Windows and a writable location for the new game folder.
- `MaddenNext27_Installer.exe`, the setup program. Patch 6 is included; you don't need a separate patch download.

Before running the installer, you can compare its SHA-256 checksum with the published value in [Installer checksums](CHECKSUMS.md). The same checksum is listed in the corresponding release notes.

## Install

1. Open **`MaddenNext27_Installer.exe`**.
2. Next to **Game media folder**, click **Browse** and select the folder containing the three original disc images. Setup also searches its subfolders.
3. Under **Install location**, choose where the game should go. Enter a **New game folder name**. Setup creates that folder for you.
4. Click **Install game**. When the official patch says **Madden NFL 2005 has been successfully updated**, click **OK** and wait for setup to finish.

The setup window shows the installer version.

<img src="docs/images/portable-setup.png" alt="Portable setup: game media folder, install location, and new game folder name" width="690">

<img src="docs/images/patch-complete.png" alt="Patch completion dialog: click OK to continue setup" width="400">

## First launch

1. In the new game folder, open **`MaddenNext27.exe`**. That's the game launcher; `MaddenNext27_Installer.exe` is the installer.
2. At **Madden first-launch setup**, click **Yes** to open the display settings.
3. Choose your monitor and render resolution, then click **Save**.
4. If Madden shows its one-time graphics settings dialog, **leave everything as-is and click OK**. The screen may stay black briefly at startup before the game opens on the selected monitor.
5. On later launches, a small window may appear briefly during the intro. It closes when the main game window opens.

<img src="docs/images/first-launch.png" alt="Madden first-launch setup: choose Yes to configure your display" width="402">

<img src="docs/images/display-settings.png" alt="Display Settings with monitor and render resolution controls and the Save button" width="514">

## Saves, updates, and uninstall

All saves and game settings are in the game folder under **`Saves`**.

**To update:** Close the game and copy the entire `Saves` folder somewhere outside the game folder. Check that the backup is there, then run the updated installer into a new game folder. If continuing an existing game, copy your backed-up `Saves` folder into the new installation. Keep the old installation and backup until you've confirmed your saves load.

**For pre-release updates:** Start a new franchise for the current roster, database and franchise-system changes to take full effect. Existing franchise saves may not be compatible or receive the new starting data. Keep your previous installation and a full `Saves` backup until you have tested the new version.

**To uninstall:** Close the game and delete the game folder. Back up `Saves` first if you want to keep your progress.

## Development

- [Database: edit native tables, test-import, and stage the installer](Database/README.md)
- [Mod guide: what each mod changes and how to edit it](docs/MODS.md)
- Mod Menu.cmd opens the common development tasks; see docs/MODS.md for the menu and current feature guides.
- [Installer source and build instructions](Installer_Source/README.md)
- [Franchise budgets and salary cap](Franchise/Budgets/README.md)
- [Franchise draft class research and save audit](Database/Research/Draft%20Class/TECHNICAL.md)
- [Borderless display](Borderless%20Window/README.md), [Xbox controls and artwork](Controller%20Config/README.md), [gameplay rules](Gameplay/README.md), and [franchise schedule and roster](Franchise/README.md)
- [Mod manifest specification](MOD-MANIFEST.md) and [contributor workflow](AGENTS.md)

Keep disc images, patch binaries, saves, playable installs, and build outputs out of Git.

## License and attribution

Madden NEXT 27 is an unofficial, free, non-commercial fan project. Original project work is provided for private, personal use only. Unauthorized redistribution, rebranding, repackaging, and commercial use are prohibited. See the [project license](LICENSE) for permitted uses and written permission requirements. Third-party materials retain their own licenses and rights; the original game must be lawfully obtained.
