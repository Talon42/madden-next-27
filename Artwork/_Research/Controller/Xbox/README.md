# Xbox controller artwork

Use the [root Artwork commands](../../../README.md) to preview and import controller art or stage it for the installer. Button mappings and the runtime stay in [Controller Config](../../../../Controller%20Config/README.md).

- **Play Call and Coin Toss:** Edit the existing `Replacements/PlayCall-Badges.png` (512 × 512). Keep the ten [badge cells](TECHNICAL.md) in place and keep pixels outside them transparent. To work in another Replacements folder, move this file rather than leaving a duplicate.
- **On-field receivers:** Copy a 64 × 64 `Original/Receiver-<button>.png` into any Replacements folder under Artwork. The adapter updates only its registered PASSICON sprite in `data1/STADATA.dat`, archive member 153. Keep transparency; Madden's shared palette limits available colors.
- **Glyphs:** Editable source vectors and legacy exports. Update the PNG that the Artwork workflow uses when changing a source symbol.

The [root texture index](../../../TextureIndex.json) maps the PNG names to the game. Verified source copies live in ignored `_BuildData/Stock`; see [Restore an original](../../../README.md#where-things-live). Menu font atlases, mappings and controller runtime behavior are not replaced by this art import.
