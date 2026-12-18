# Madden 05 startup and resolution trace


Historical research. See the [current implementation and tests](Implementation%20and%20Test%20History.md) for later results.
Windows 11, Patch 6, December 13, 2026. Launched a separate portable copy via its existing Play.exe. The test profile was seeded with only the existing settings database for the matched runs; no franchise saves were copied.

## Results

- Without the copied settings database, the first high-resolution trial stopped at a startup dialog titled Note. This is not a resolution rejection test.
- With the same copied settings database in both runs and Windowed Mode set to Yes, requests of 1280×960 and 1920×1080 created the same framed startup window: 934×584 in the probe's coordinate space. The measurements were taken while Madden was not foreground; they are not a measurement of the render backbuffer or proof of true borderless.
- 1280×960 is within the ranges printed in the INI. 1920 exceeds the advertised maximum horizontal value of 1600. Seeing no change with either request does not identify which setting wins or prove the engine cannot render 1920×1080.
- The test INI retained the requested resolution through both launches. The test processes were terminated, so this does not establish what the game writes on a normal exit.
- Windows Performance Recorder captured file and registry activity in the initial attempt and file activity in the matched startup runs. The superseded raw traces and scratch install were removed. The observations above were retained; system-wide traces should not be committed to Git.
- All isolated game and launcher processes exited, the recorder was stopped, and the real INI's SHA-256 was unchanged.

## Diagnostic proposed at the time

Identify the effective Direct3D 9 backbuffer size and windowed/fullscreen flag at device creation/reset. Compare a focused, matched pair with one accepted in-game resolution change and a graceful quit of the test copy to separate startup settings selection from output scaling and INI regeneration.
