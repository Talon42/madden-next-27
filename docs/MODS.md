# Mod guide

Start with the README in the feature folder. It tells you what the mod does, what it ships, and what to edit. Open the linked technical notes for full build commands, raw signatures, and older experiments.

| Feature | Guide |
|---|---|
| Display and resolution | [Borderless Window](../Borderless%20Window/README.md) |
| Xbox controls and menu icons | [Controller Config](../Controller%20Config/README.md) · [Artwork](../Artwork/README.md) |
| Kickoffs, touchbacks, overtime | [Gameplay](../Gameplay/README.md) |
| Skip the intro clips | [Startup Videos](../Startup%20Videos/README.md) |
| Modern player roster | [Rosters](../Rosters/README.md) |
| Raw table editing and imports | [Database](../Database/README.md) |
| Franchise features | [Franchise](../Franchise/README.md) |
| Package verified mods | [Installer Source](../Installer_Source/README.md) |

## How to read a change

- **File or archive member:** For example, `data0/DB_TEMPLATES.dat` is a container; member 5 is one database inside it.
- **Table and field:** For example, `STAD.SCAP` means the capacity field in the stadium table. Edit the project's CSV or source first, not the installed archive.
- **Byte offset or RVA:** A file offset is measured from the start of a file. An RVA is measured from the start of the loaded program in memory. They are not interchangeable.
- **SHA-256:** A file fingerprint used to verify a known input or output. If it doesn't match, don't just update the pin to get past the check.
- **Local:** This folder is ignored by Git. It can contain required inputs, installer assets or rollback copies, not just logs. Check that mod's README before deleting it.

To see what a particular installer includes, check its embedded mod catalog and file manifest. The [installer guide](../Installer_Source/TECHNICAL.md#installer-1260) summarizes built 1.2.6.0; the [finance guide](../Franchise/Budgets/README.md) separates built, staged, and experimental work. Research handoffs are historical unless the current feature guide explicitly points to them as active instructions.
