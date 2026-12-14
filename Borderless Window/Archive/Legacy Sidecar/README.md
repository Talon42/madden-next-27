# Legacy borderless sidecar (historical)

This retired prototype adds a reversible borderless frame on Windows to a **separate** Madden NFL 2005 Patch 6 test copy. It uses the game's native windowed mode. It does not patch the game executable or provide a Video Settings entry.

1. Set `Windowed Mode [Yes/No] = Yes` in your test copy's `Saves\madden.ini`. Do not use your main install.
2. Run `.\Build.ps1 -TestGameDirectory "C:\path\to\test\copy"` from this folder. This compiles and self-tests the helper.
3. Close Madden, then open `bin\Start Borderless Test.exe` and approve its Windows admin prompt. Press **Ctrl+Alt+B** at the main menu to toggle. Exit from the game menu.

**Not part of the current mod.** Do not use the sidecar with the native display DLL. See the [current mod](../../README.md) for the verified launcher path.

## Test log

- Windows self-test passed: removed another process's window frame, covered the monitor, and restored the original styles and bounds.
- An automated live launch was blocked before Madden started because the session could not create the temporary Documents junction used by the portable launcher.
- Live Madden rendering, scaling, Alt+Tab, and gameplay are unverified. The native Video Settings toggle has not been implemented.

## Installed sidecar launcher

Build the helper, then copy the generated launcher alongside the existing `Play.exe` as `Play Borderless.exe`. Do not replace `Play.exe`. With Windowed Mode enabled in `Saves\madden.ini`, the sidecar uses the existing portable launcher and applies borderless automatically once the game window is stable. Ctrl+Alt+B toggles back to framed windowed mode. `borderless.log` records the measured window dimensions.

To remove the sidecar, close Madden and delete only `Play Borderless.exe` and its generated log. The stock launcher, game executable, assets, and saves are not replaced. This does not add an in-game Video Settings entry.

### Live Patch 6 check

On December 13, 2026, the installed sidecar launched the portable game and verified the live Madden window matched the Windows-reported 800×600 monitor bounds after applying borderless. The original launcher and game executable hashes were unchanged. This check did not validate gameplay, visual scaling, or an in-game menu entry.

### Follow-up: actual presentation mode

The 800×600 result above was a false positive for desktop borderless. During the same session, Windows reported 2560×1440 before Madden gained focus, then switched to 800×600 after focus despite Windowed Mode being set to Yes. The helper log recorded one transition to Off, but window framing cannot by itself change the renderer's fullscreen presentation. A scripted follow-up toggle was denied by Windows because the helper runs elevated. No game session was closed or restarted for this check.

Treat desktop-resolution borderless as unverified until Madden remains at the desktop display mode when focused.
