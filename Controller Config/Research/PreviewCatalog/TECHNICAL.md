> Historical prototype: superseded by [the final Xbox artwork](../../../Artwork/README.md). Do not use this catalog for a release. The old manifest is preserved as manifest.historical.json so discovery cannot install it.

# Xbox controller label preview

This is an opt-in, DAT-only preview for the generic Game Pad configuration tested with an Xbox controller. It is intentionally outside the default standalone installer catalog.

- The four verified physical mappings are 1=A, 2=B, 3=X and 4=Y. The preview changes the captions in two related Game Pad label groups, not the underlying action IDs or bindings. Unknown buttons, keyboard labels and other device groups are untouched.
- Confirmed in Madden 05 Patch 6 Practice play calling: the action badges show A, B and X, while 8 and player numbers remain numeric. The on-field receiver prompts still use numbers. The preview uses the game's existing badge artwork and white text; it does not use the colored art pack yet.
- The direct change is limited to eight EVTX strings and the EVBN table checksum in the fourth zero-based member of `data0/DB_TEMPLATES.dat`. The hash-pinned manifest reproduces the exact output from stock without distributing a complete game archive. The installer rejects both an unknown archive and an already-applied preview.
- The stock Xbox X/A/B/L/R atlas in `GAMEDATA.dat` member 75 and a candidate background in `UIS_LIB_COMMON.dat` were tested as isolated diagnostics and did not change these generic controller prompts. Don't replace shared numeral glyphs to work around that result.

## Developer use (letter-only manifest)

In the original preview, point the developer CLI's `--mods` at this `PreviewCatalog` directory and pass `--profile Full` to plan against a clean Patch 6 portable copy. To combine it with Borderless in a private test build, stage both packages in one explicit developer catalog and validate conflicts; do not add the preview to the standard release yet. Full ordinary setup is unchanged.

For an in-place test, close the game, verify the stock file hash in the first manifest operation, and keep an exact copy before applying the staged patch. Verify the resulting SHA-256 against the last operation. To roll back, close the game and restore that original file only. No save or controller mapping needs to be reset. Local tools, diagnostic images, and full archives belong in the ignored `_Texture Tools` folder.

## Source references

Related [Madden08 Explorer TERF tools](https://github.com/futurepr0n/Madden08-Explorer) and [QuickBMS Madden TERF](https://mirror.aluigi.org/quickbms_list.php) informed the format investigation. The build uses the exact observed Madden 05 controller-table layout rather than assuming 08 compatibility.

## Local artwork preview v2 (not the manifest above)

The separate, DAT-only local preview uses the inner strokes from the supplied mask artwork, without a second ring in the stock gray badge. It replaces the display names of gamepad buttons 1–8 and the named stick-click prompts; it does not edit bindings, XInput/DirectInput, triggers, or saves. It is Xbox-layout-specific and must not silently apply to other controllers.

Verified on the Windows Patch 6 test install:
- Controller Configuration > Rushing shows all ten symbols in Config 1 and reflects the existing bindings in Custom.
- Practice Play Call shows A, B, X and the Menu icon (Flip Play); jersey numbers remain unchanged.
- This menu-only preview did not change receiver numbers. Changing the generic EVBN labels was not enough to affect that separate on-field display, and the gray badge did not use the two tested COMMON texture candidates. See the separate native receiver preview below.

Reproduce with the local ignored runner: from the repo, run Python 3 with Pillow and pass the stock Patch 6 DB and font archives (not the files currently installed in the test game), the source art directory, and a new output folder:

    python "_Texture Tools/Menu/Local/make-existing-icons-preview.py" "<stock>/DB_TEMPLATES.dat" "<stock>/UIS_LIB_FONTS.dat" "Artwork/_Research/Controller/Development/Glyphs" "<new-output>"

Inputs are pinned by SHA-256. The builder verifies the DB's checksums, existing glyph pixels and descriptors, and new symbol codes; the companion local scene scan is "scan-preview-charset.py". Successful v2 output:
- DB_TEMPLATES.dat SHA-256: 37efb84feef0953bd2d259069bb9b3a96fa25ccc18921b795dd6070630b45aea
- UIS_LIB_FONTS.dat SHA-256: 1cae74e58a195578d891c3ee9dc9b7f112993b4b7693cb796e63aaef531fdefb

Back up both files before adding the preview and verify both after swapping. On this test installation, the exact pre-preview files are saved under "_Texture Tools/ExistingIconsRollback-20261213-230839". Restore both together with the game closed to return to the A/B/X/Y text preview. No complete DATs, capture frames, or texture tools are tracked.

## Native full-color receiver preview (local)

In US Patch 6 data1/STADATA.dat, zero-based member 153 is the generic round receiver bank. It is a codec-5-compressed MMAP with indexed 64×64 PASSICON0 through PASSICON12 sprites. This preview replaces slots 0–7 with A, B, X, Y, LB, RB, View, and Menu from Glyphs/color/64. Stock uses one-based printed labels on zero-based sprite slots. Other icons, keyboard/alternate gamepad banks, and all 283 other archive members are unchanged. The edited bank uses raw storage (codec 0); palette changes only use indices unused by untouched sprites.

Verified in Windows Practice: the supplied green A, red B, blue X, and LB/RB artwork was visible in play art before the snap. Jacob confirmed it stayed visible after the snap and matched the buttons. This test does not prove alternate controller banks or represent a release; Controller Configuration and Play Call remain monochrome. No bindings, executable patches, or wrappers were added.

Local rebuild (Python 3 with Pillow, using the ignored tool):

    python "_Texture Tools/Gameplay/make-xbox-receiver-preview.py" "<stock>/data1/STADATA.dat" "Artwork/_Research/Controller/Development/Glyphs" "<new-output>"

- Stock STADATA SHA-256: 7ca1962d5561f1fd3d98b367da8c633b3e6ca615a6d5ee07828d5e417a073fcb
- Verified preview SHA-256: dfdda534e5996a4a7c3d0df74f4ba18ba623057a372b5fcc934d83a97664ed45
- With the game closed, restore data1/STADATA.dat from _Texture Tools/Gameplay/ReceiverArtPreview/Rollback-STADATA-stock.dat to remove the receiver art and keep the menu preview.
- Do not distribute or track the complete archive. The release package still needs a small patch or asset-driven installation operation and an integrated installer test.
