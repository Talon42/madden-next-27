# Borderless Window

This prototype adds a reversible borderless frame on Windows to a **separate** Madden NFL 2005 Patch 6 test copy. It uses the game's native windowed mode. It does not patch the game executable or provide a Video Settings entry.

1. Set `Windowed Mode [Yes/No] = Yes` in your test copy's `Saves\madden.ini`. Do not use your main install.
2. Run `.\Build.ps1 -TestGameDirectory "C:\path\to\test\copy"` from this folder. This compiles and self-tests the helper.
3. Close Madden, then open `bin\Start Borderless Test.exe` and approve its Windows admin prompt. Press **Ctrl+Alt+B** at the main menu to toggle. Exit from the game menu.

## Test log

- Windows self-test passed: removed another process's window frame, covered the monitor, and restored the original styles and bounds.
- An automated live launch was blocked before Madden started because the session could not create the temporary Documents junction used by the portable launcher.
- Live Madden rendering, scaling, Alt+Tab, and gameplay are unverified. The native Video Settings toggle has not been implemented.
