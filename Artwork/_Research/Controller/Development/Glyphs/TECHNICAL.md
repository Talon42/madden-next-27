# Xbox glyphs for Madden 05 Next, v1.0
Original vector drawings. No EA game data or official Microsoft artwork is included. This is a source and export kit. Do not overwrite game files with it.

The 4 by 4 sheets use the order in the [glyph kit index](../../../../../Controller%20Config/Research/GlyphKitMapping.json). Atlas filenames indicate cell size. See the confirmed mapping for the Xbox controller tested with Madden 05's Game Pad preset (1=A, 2=B, 3=X, 4=Y, 5=LB, 6=RB). The Assign screen showed the literal label Select for left-stick click (LS/L3), and Start for right-stick click (RS/R3). These named labels are recorded separately from numbered buttons 7 and 8; do not infer a binding from the label alone. Sheet position is not proof of a game button ID. LT and RT did not register in Madden's Assign dialog on the tested setup; no trigger IDs are assumed. LS and RS mean clicks. Arrows are directional prompts.

Color is RGBA. Mask PNGs use white with transparent cutouts for tinting. Mask SVGs are black on white with transparent surroundings. Multiply luminance by opacity when exporting them.

The [raw binary samples](../../../../../Controller%20Config/Research/Glyph%20Samples/) are headerless, row-major, four bits per alpha value, quantized to 16 levels. The first pixel uses the low nibble for the FNTS sample and the high nibble for the MMAP sample. The white RGBA palette belongs to the texture sample. No offsets, dimensions, metrics, palette headers or archive indexes are included. These are inputs for a future packer. The sheet is not laid out like GAMEDATA member 75.

Avoid editing shared digit glyphs. Verify per-control font selection and multi-digit bindings before integrating. The early monochrome preview used the inner artwork. See the [final Xbox artwork](../../Xbox/README.md) for the now-verified RGBA Play Call assets.

## Madden 05 Config 1 (Rushing)

The Controller Configuration screen lists gamepad button 5 as Juke Left, 6 as Juke Right, 7 as Stiff Arm Left, and 8 as Stiff Arm Right. LB and RB were confirmed as Madden buttons 5 and 6. Jacob confirmed controller IDs 7 (View/Select) and 8 (Menu/Start); their stiff-arm behavior still needs a gameplay check before labeling those prompts. This documents the menu assignments and controller IDs, not an in-play animation test. The Assign screen did not register LT/RT.

The test game's mainapp.exe directly imports DirectInput8Create from DINPUT8.DLL. Microsoft's [DirectInput and XUSB mapping](https://learn.microsoft.com/en-us/windows/win32/xinput/directinput-and-xusb-devices) explains why Xbox triggers may be exposed as opposing directions on one axis rather than independent buttons. Jacob confirmed that Windows sees the triggers as axis input in the Game Controllers panel. Do not assign trigger artwork to numbered slots or infer a new input binding from the artwork.
