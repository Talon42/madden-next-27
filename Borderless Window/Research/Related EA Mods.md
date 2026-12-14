# Related EA PC display mods


Historical research. See the [current implementation and tests](Implementation%20and%20Test%20History.md) for later results.
Research checked December 13, 2026. No ready-made Windows borderless or higher-resolution mod was verified for Madden NFL 2005 Patch 6 specifically.

- [NBA Live Launcher](https://github.com/muratcansarkalkan/NBALiveLauncher) is the closest open-source EA Sports precedent: NBA Live 2005–08, modern resolutions and windowed mode. The author's [standalone resolution documentation](https://github.com/muratcansarkalkan/NBALiveResolution) explicitly distinguishes the resolution used at startup and in menus from the gameplay options.
- [Madden 07 community report](https://forums.operationsports.com/forums/forum/football/madden-nfl-football/madden-nfl-old-gen/146077-is-there-a-way-to-play-madden-pc-in-widescreen) described custom resolutions reverting after opening Video Settings when the mode was not exposed. This is a first-person report on a later Madden, not confirmation for 05.
- [Madden 08 windowing discussion](https://www.footballidiot.com/forum/viewtopic.php?f=11&start=30&t=2939) documents one outside helper producing an 800×600 borderless window, demonstrating why borderless geometry alone does not prove higher rendering resolution.
- [MVP Baseball 2005 community test](https://www.wsgf.org/dr/mvp-baseball-2005) demonstrated replacing an existing game resolution choice with a widescreen mode, rather than relying on an INI edit.
- [Need for Speed: Most Wanted Fusion Fix](https://github.com/ThirteenAG/WidescreenFixesPack/blob/master/.github/docs/nfsmw.md) offers desktop-borderless and render-size window modes along with HUD and FOV corrections. Its [windowing source](https://github.com/ThirteenAG/WidescreenFixesPack/blob/master/source/NFSMostWanted.WidescreenFix/Windowed.ixx) shows a game-specific implementation, not a drop-in Madden plugin.

## Experiment proposed at the time

Test [DxWrapper's Direct3D 9 windowed path](https://github.com/elishacloud/dxwrapper/wiki/Configuration) on the isolated copy only. Compare unmodified and wrapped known-good launches. Verify desktop mode does not change at focus or kickoff, then measure the game's backbuffer across menus and gameplay. Treat desktop borderless, higher native render resolution, and widescreen UI/FOV as separate acceptance checks. No mods or DLLs were installed during this research.
