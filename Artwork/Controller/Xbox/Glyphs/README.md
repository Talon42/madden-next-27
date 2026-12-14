# Xbox glyphs for Madden 05 Next, v1.0
Original vector drawings. No EA game data or official Microsoft artwork is included. This is a source and export kit. Do not overwrite game files with it.

The 4 by 4 sheets use the order in mapping.json. Atlas filenames indicate cell size. Only the first four slots are verified Madden button IDs (1 through 4). All other slots are organizational. LS and RS mean clicks. Arrows are directional prompts.

Color is RGBA. Mask PNGs use white with transparent cutouts for tinting. Mask SVGs are black on white with transparent surroundings. Multiply luminance by opacity when exporting them.

Raw binary samples are headerless, row-major, four bits per alpha value, quantized to 16 levels. The first pixel uses the low nibble for the FNTS sample and the high nibble for the MMAP sample. The white RGBA palette belongs to the texture sample. No offsets, dimensions, metrics, palette headers or archive indexes are included. These are inputs for a future packer. The sheet is not laid out like GAMEDATA member 75.

Avoid editing shared digit glyphs. Verify per-control font selection and multi-digit bindings before integrating. The game has not been tested with this art.
