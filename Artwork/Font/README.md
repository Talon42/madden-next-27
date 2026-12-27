# Modern UI fonts

The full release uses genuine Sofia Sans outlines at 4× resolution, with real per-strike size, weight, width, italic and kerning. Native digital display glyphs are reconstructed from simple geometric primitives; existing controller and other special glyphs retain their original appearance and metrics. The stock game archives are unchanged by the font feature; it renders through the existing MaddenMods.dll, only in verified UI scenes. Jersey, gameplay HUD/scorebug and unrelated textures are excluded.

## Source and build

- `Source/` contains the exact native UI layout/renderer hooks and derived scene route table. The 19 font banks are generated locally in ignored `Build Output/Release Inputs/` during `Gameplay/Build-Test.ps1 -Release`.
- `Tools/Build-UIFonts.py`, `Approved Profiles.json`, and `Sofia Sources.json` recreate the accepted bank from the original local game font archive, the existing controller font delta, and official pinned Sofia Sans OFL source. The build verifies all 19 atlas alpha, glyph and kerning hashes and the final pack. No interim proprietary font files or source experiments are required.
- `Sofia Sans Sources/` contains official variable TTFs and upstream OFL notices. The notice is included with the existing shared runtime license file, not as a new installed file.
- `Tests/` contains the x86 layout/texture fixtures, including actual observed Team Management clone shape and protected-route negatives. The standard release build runs these tests along with the UI feature fixtures.

The current release uses fixed approved profiles. Change only the intended strike profile or approved source, regenerate and verify all bank hashes before testing a new candidate. The runtime fails closed to stock when native source/layout/texture identity cannot be established. It does not change franchise save data or fonts in the original game files.

The editable-field bank uses coherent Sofia Sans SemiCondensed Regular outlines with the exact original stock advances, flags and kerning, keeping caret and selection measurement aligned. Standard build verifies the editable pack and all 8,836 ASCII pairs.
