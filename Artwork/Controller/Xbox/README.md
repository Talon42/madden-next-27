# Xbox artwork source

- **`Final/PlayCall-Badges.png`** is the 512×512 artwork-only sheet used by the display DLL. It contains ten black badges and leaves the rest of the native game texture alone.
- **[Glyphs](Glyphs/README.md)** holds the editable source and exports. Start there when you want to redraw a symbol.
- **`Local`** can contain old previews with stock game pixels. Those don't ship and must not be committed.

If you edit the sheet, keep the badges in their [exact cells](TECHNICAL.md) and preserve the transparent corners. This folder does not patch a game file. The [Controller Config mod](../../../Controller%20Config/README.md) handles installation and archive changes.
