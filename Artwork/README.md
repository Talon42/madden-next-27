# Artwork

Use this folder to replace images in Madden, such as a newspaper headline banner or an Xbox button icon. **Export a reference, edit a copy, then import that copy into your test game.**

## First edit: change the Chicago newspaper banner

1. Open **Artwork** in File Explorer. Click the address bar, type `powershell`, and press Enter. That opens PowerShell in the right folder.
2. Paste this command and press Enter:

   ```powershell
   & '.\Export Originals.cmd' '032-Chicago.png'
   ```

   The new reference image is **`Artwork/ExportOriginals/032-Chicago.png`**. If that file was already there, the command keeps it.
3. Copy the PNG into **`Artwork/Franchise/Newspaper/Replacements`**. Create the `Replacements` folder if it's missing. Open the **copy** in your image editor, make your changes, and save it as `032-Chicago.png` at **512 × 64 pixels**. The script only uses PNGs in `Replacements`, so editing the reference in `ExportOriginals` alone won’t change the game.
4. Close Madden. Back in **Artwork**, double-click **`Test Import.cmd`**. Enter the path to your test game's folder (the one containing the game), review what the script found, then type `YES`. It backs up the game files it replaces and leaves your saves alone. Start Madden and check the Chicago newspaper screen.
5. When the art looks right, double-click **`Stage Installer.cmd`** in **Artwork**, review the list, and type `YES`. That saves the art for the **next** installer build. It does not build an installer or change your test game. Run it again after changing or removing any replacement.

## Which export script do I use?

**`Export Originals.cmd` in Artwork** is for looking up and exporting one image or a whole pack. Open [TextureIndex.json](TextureIndex.json) and search for a city, image description, or filename. The index lists the exact PNG name, its size, its pack ID, and where it lives in the game. It still works as a lookup if you delete your exported images.

| What you want | What to enter after `Export Originals.cmd` | Where the export goes |
| --- | --- | --- |
| One image with a unique name | `'032-Chicago.png'` | `Artwork/ExportOriginals/032-Chicago.png` |
| Every image in a pack | `franchise-newspaper-art` | `Artwork/ExportOriginals/franchise-newspaper-art/` |
| One image whose name appears in more than one pack | `franchise-newspaper-art '032-Chicago.png'` (pack ID first, filename second) | A loose PNG in `Artwork/ExportOriginals/` |

The other pack ID is `controller-artwork`.

**The pack launchers** are for opening a fresh set of originals in your own working folder. Double-click `_Export Newspaper Originals.cmd` in `Franchise/Newspaper` or `_Export Xbox Originals.cmd` in `Controller/Xbox`. Each creates `Original` beside itself, or `Original (2)`, `Original (3)`, and so on if those folders already exist.

You can copy a pack launcher to another folder and run it there. If it asks for the Artwork folder, point it to this project's `Artwork` folder. Once export succeeds, make a `Replacements` folder beside the copied script. The build remembers that location and reads the PNGs inside that `Replacements` folder. It doesn't scan the rest of your drive. To share a finished edit through Git, move it into a `Replacements` folder inside this repo.

## If your image doesn't show up

- **No changes found:** Make sure the edited PNG is in `Replacements`, not `Original` or `ExportOriginals`. Both of those hold reference images only.
- **Unknown file or wrong size:** Check the exact filename and pixel dimensions in `TextureIndex.json`.
- **Duplicate replacement:** Leave only one edited copy for that texture. The Xbox pack already includes `PlayCall-Badges.png`; move it if you want to edit it in a different `Replacements` folder. If the same filename belongs to two different packs, use the intended pack's `Replacements` folder inside the repo.
- **Want to undo an edit?** Move the PNG out of `Replacements` and run `Test Import.cmd` again. If you staged it for an installer, rerun `Stage Installer.cmd` too.
- **Missing a pack launcher?** Copy it back from [`_Tools/Backup`](_Tools/Backup/README.md).

## Where things live

- **`Original` and `ExportOriginals`:** Regenerable reference PNGs. Keep or delete them as needed. Git ignores them.
- **`Replacements`:** The edited PNGs the scripts use. Only put artwork you can redistribute here.
- **`_Tools`:** The code behind the `.cmd` files. Keep it. The scripts require Python and Pillow.
- **`_BuildData`:** Verified source files in `Stock`, installer files prepared in `Staged`, backups, and `Workspaces.json` for folders you registered outside Artwork. Git ignores it. Keep `Stock` even if you delete the exported PNGs.
- **`_Research`:** Optional notes and design files, including the editable Xbox glyph masters in `Controller/Development`. Builds do not use it.

If you need to recover missing newspaper source archives from a supported stock install, run `Export Originals.cmd` with `franchise-newspaper-art --game 'path to your stock game'` in PowerShell.
