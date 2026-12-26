# Player Portraits

Update the player headshots in Madden NEXT 27. This folder contains the
current 256 x 256 portrait artwork and the tool for replacing individual
images without changing player ratings or identity.

## Replace a portrait

1. Open Portrait IDs.xlsx and find the player and their Portrait ID.
   For example, Jack Fox uses 906.png.
2. Edit or replace Replacements/906.png. Keep the exact numeric
   Portrait ID filename, 256 x 256 dimensions and transparent PNG background.
3. Close Madden. Run ReplacePortraits.cmd. The default game folder is
   F:\Madden 05\MaddenNext27; choose option 5 for a different installation.
4. Choose option 1 to preview the recognized PNGs. Option 3 prepares and
   validates the archive, lists the number changed, and asks before writing.
   The exact previous archive is backed up. Option 4 restores a backup.

The tool checks the game version, roster and runtime compatibility before
writing. The approved runtime policy must match the exact installed build.
Preview is always local and writing is blocked on an incompatible installation.

## Game files

Individual artwork swaps replace only data0/UIS_LIB_PLAYER_PORT.dat in the
selected game folder. The tool does not change player IDs, the databases,
MaddenMods.dll, saves, or the installer. The archive's existing texture
slots and size are preserved.

The initial extended portrait setup is a separate mod: it assigns portrait
IDs in data0/DB_TEAMS.dat and data0/DB_TEMPLATES.dat and requires the compatible
existing MaddenMods.dll runtime. That initial setup is separate,
not performed by ReplacePortraits.cmd.

Technical details and source tools: Rosters/Portraits/README.md.


## Installer artwork

Use the standard Artwork/Stage Installer.cmd. The adjacent TextureIndex.json
maps the assigned logical portrait IDs to native archive members. Incoming
Replacements PNGs update only their IDs; omitted PNGs retain committed art.
The installer catalog requires the exact paired database and approved masked
runtime. Current reference/alternate startup and prior identical-object visual
evidence verify compatibility; final manual UI checking is still pending. No installer or game is changed by
staging. See Artwork/README.md for rollback and recovery.
