> Historical prototype: superseded by [the final Xbox artwork](../../../Artwork/README.md). Do not use this catalog for a release. The old manifest is preserved as manifest.historical.json so discovery cannot install it.

# Xbox controller label preview

This is an opt-in, DAT-only preview for the generic Game Pad configuration tested with an Xbox controller. It is intentionally outside the default standalone installer catalog.

- The four verified physical mappings are 1=A, 2=B, 3=X and 4=Y. The preview changes the captions in two related Game Pad label groups, not the underlying action IDs or bindings. Unknown buttons, keyboard labels and other device groups are untouched.
- Confirmed in Madden 05 Patch 6 Practice play calling: the action badges show A, B and X, while 8 and player numbers remain numeric. The on-field receiver prompts still use numbers. The preview uses the game's existing badge artwork and white text; it does not use the colored art pack yet.
- The direct change is limited to eight EVTX strings and the EVBN table checksum in the fourth zero-based member of `data0/DB_TEMPLATES.dat`. The hash-pinned manifest reproduces the exact output from stock without distributing a complete game archive. The installer rejects both an unknown archive and an already-applied preview.
- The stock Xbox X/A/B/L/R atlas in `GAMEDATA.dat` member 75 and a candidate background in `UIS_LIB_COMMON.dat` were tested as isolated diagnostics and did not change these generic controller prompts. Don't replace shared numeral glyphs to work around that result.

## Reproduction status

This is archived evidence, not a supported staging guide. The old manifest is disabled.

## Source references

Related [Madden08 Explorer TERF tools](https://github.com/futurepr0n/Madden08-Explorer) and [QuickBMS Madden TERF](https://mirror.aluigi.org/quickbms_list.php) informed the format investigation. The build uses the exact observed Madden 05 controller-table layout rather than assuming 08 compatibility.

## Local artwork preview v2 (not the manifest above)

The separate, DAT-only local preview uses the inner strokes from the supplied mask artwork, without a second ring in the stock gray badge. It replaces the display names of gamepad buttons 1?8 and the named stick-click prompts; it does not edit bindings, XInput/DirectInput, triggers, or saves. It is Xbox-layout-specific and must not silently apply to other controllers.

Verified on the Windows Patch 6 test install:
- Controller Configuration > Rushing shows all ten symbols in Config 1 and reflects the existing bindings in Custom.
- Practice Play Call shows A, B, X and the Menu icon (Flip Play); jersey numbers remain unchanged.
- This menu-only preview did not change receiver numbers. Changing the generic EVBN labels was not enough to affect that separate on-field display, and the gray badge did not use the two tested COMMON texture candidates. See the separate native receiver preview below.

The old preview runner and its outputs are historical. The maintained workflow is in Artwork/README.md.

## Native full-color receiver preview (local)

In US Patch 6 data1/STADATA.dat, zero-based member 153 is the generic round receiver bank. It is a codec-5-compressed MMAP with indexed 64?64 PASSICON0 through PASSICON12 sprites. This preview replaces slots 0?7 with A, B, X, Y, LB, RB, View, and Menu from Glyphs/color/64. Stock uses one-based printed labels on zero-based sprite slots. Other icons, keyboard/alternate gamepad banks, and all 283 other archive members are unchanged. The edited bank uses raw storage (codec 0); palette changes only use indices unused by untouched sprites.

Verified in Windows Practice: the supplied green A, red B, blue X, and LB/RB artwork was visible in play art before the snap. Jacob confirmed it stayed visible after the snap and matched the buttons. This test does not prove alternate controller banks or represent a release; Controller Configuration and Play Call remain monochrome. No bindings, executable patches, or wrappers were added.

The old receiver demo is not a release workflow. Use Artwork/README.md with the pinned stock and approved receiver bank. Stock SHA-256: 7ca1962d5561f1fd3d98b367da8c633b3e6ca615a6d5ee07828d5e417a073fcb. Verified receiver preview SHA-256: dfdda534e5996a4a7c3d0df74f4ba18ba623057a372b5fcc934d83a97664ed45.
