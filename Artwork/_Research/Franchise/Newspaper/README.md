# Franchise newspaper artwork

Find your image in the [root texture index](../../../TextureIndex.json). It lists the export filename, original subfolder, visual description, dimensions and native archive slot.

Copy it from **Original** into any **Replacements** folder under Artwork, then edit that copy. For Chicago, use `032-Chicago.png`. Keep the name and dimensions. If Original was deleted, [restore the PNG from the pinned local archives](../../../README.md#where-things-live).

- **Mastheads** and **Story Images** come from `data0/UIS_LIB_NEWSPAPERIMAGES.dat`.
- **Screen Parts** are selected textures from `data0/UIS_LIB_FRONT_END.dat`.
- The scrolling news text is separate: `CITY.CYNP`.

Original is ignored. Put only redistributable art in Replacements. Remove a replacement and rerun Test Import or Stage Installer to revert it. Keep transparent pixels where needed; the game uses a limited color palette.
