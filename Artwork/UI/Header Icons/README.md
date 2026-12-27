# Modern toolbar icons

Five authored black/gray vector pictograms at 64x64 replace the original
16x16 Profile (138), News & Info (135), Stats (137), Settings (136), and
File (134) sprites in data0/UIS_LIB_FRONT_END.dat. Native toolbar layout,
state selection and click regions remain stock. Original contains extracted
references; Replacements contains authored PNGs; Vector Sources contains
editable SVGs; TextureIndex.json registers the five IDs in the shared UI
archive owner. Edit the named 64x64 PNG and use Artwork/Stage Installer.cmd.

The separate help/exit '?' and 'X' backgrounds are not global texture
replacements. Native member132 remains intact: it is shared with the
Player Info 'i' widget. The exact 36 eligible toolbar routes, 116 quad
offsets and label bindings are guarded by the shared runtime, which applies
the authored matte circle only to live '?' or 'X' labels. The 128x128 image
contains no text. Runtime geometry retains the prior -10/-17 x-unit
alignment, 14% smaller circle, original alpha center and native hitboxes.

Runtime Inputs/Scoped-Matte-Circle.png is the runtime-only source. It was
moved from Replacements because native artwork staging must not ingest it.
Verify its authored raster with:
python -B "Artwork/UI/Header Icons/build_matte_circle.py"
The runtime owns embedding and guarded use, not the archive installer.
Native artwork staging requires the exact reviewed FRONT_END plus runtime.

Research: audit_header_routes.py verifies the five VM icon assignments
across 36 routes; audit_circle_bindings.py verifies the exact adjacent
label widget and direct native texture coordinates. Older isolated builder
scripts are research-only; the normal Stage Installer command is canonical.
