# Xbox controller label preview

This is an opt-in, DAT-only preview for the generic Game Pad configuration tested with an Xbox controller. It is intentionally outside the default standalone installer catalog.

- The four verified physical mappings are 1=A, 2=B, 3=X and 4=Y. The preview changes the captions in two related Game Pad label groups, not the underlying action IDs or bindings. Unknown buttons, keyboard labels and other device groups are untouched.
- Confirmed in Madden 05 Patch 6 Practice play calling: the action badges show A, B and X, while 8 and player numbers remain numeric. The on-field receiver prompts still use numbers. The preview uses the game's existing badge artwork and white text; it does not use the colored art pack yet.
- The direct change is limited to eight EVTX strings and the EVBN table checksum in the fourth zero-based member of `data0/DB_TEMPLATES.dat`. The hash-pinned manifest reproduces the exact output from stock without distributing a complete game archive. The installer rejects both an unknown archive and an already-applied preview.
- The stock Xbox X/A/B/L/R atlas in `GAMEDATA.dat` member 75 and a candidate background in `UIS_LIB_COMMON.dat` were tested as isolated diagnostics and did not change these generic controller prompts. Don't replace shared numeral glyphs to work around that result.

## Developer use

Point the developer CLI's `--mods` at this `PreviewCatalog` directory and pass `--profile Full` to plan against a clean Patch 6 portable copy. To combine it with Borderless in a private test build, stage both packages in one explicit developer catalog and validate conflicts; do not add the preview to the standard release yet. Full ordinary setup is unchanged.

For an in-place test, close the game, verify the stock file hash in the first manifest operation, and keep an exact copy before applying the staged patch. Verify the resulting SHA-256 against the last operation. To roll back, close the game and restore that original file only. No save or controller mapping needs to be reset. Local tools, diagnostic images, and full archives belong in the ignored `_Texture Tools` folder.

## Source references

Related [Madden08 Explorer TERF tools](https://github.com/futurepr0n/Madden08-Explorer) and [QuickBMS Madden TERF](https://mirror.aluigi.org/quickbms_list.php) informed the format investigation. The build uses the exact observed Madden 05 controller-table layout rather than assuming 08 compatibility.
