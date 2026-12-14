# Native display implementation and verification history

An original 32-bit DLL for Madden NFL 2005 Patch 6. It uses the system Direct3D 9 runtime and statically links Microsoft Detours 4.0.1 for process-local hooks; no separate hook DLL is required. It does not modify mainapp.exe, Play.exe, or the game's disc handling. It keeps the configured gameplay and frontend resolutions across device Reset while preserving the movie mode. It does not add a menu entry or correct the camera/HUD aspect ratio.

## Build and use on a test copy

1. With Visual Studio C++ x86 tools and the Windows SDK installed, run `BuildNative.cmd`. It fetches and checks the pinned Microsoft Detours v4.0.1 source into ignored bin storage; set MADDEN_DETOURS_ROOT to an existing checkout of that exact revision to build offline. The output is `bin/d3d9.dll`.
2. In a separate working game copy, place the built DLL beside mainapp.exe, and copy `MaddenDisplay.example.ini` there as `MaddenDisplay.ini`. Do not overwrite an existing Direct3D wrapper.
3. Start with `Mode=1` to log the untouched request, or use `Mode=3` to request a windowed device and present directly into a borderless window on the selected monitor. Width and Height both zero preserve the game's requested backbuffer; both nonzero request an override. Launch with the normal portable Play.exe, not the older sidecar. Diagnostics go to `MaddenDisplay.log`.
4. With the test game closed, remove only the added DLL and INI to roll back; `Mode=0` also passes device creation through unchanged.

## Test log: December 13, 2026

| Test | Observed result |
| --- | --- |
| First per-object vtable prototype | Madden exited before device creation. The synthetic reset test also faulted. That implementation is not shipped. |
| Standard COM forwarding, pass-through | The isolated Madden window opened and the process stayed alive until the test closed it. |
| Trace-only startup | Madden requested and received a 934×584 windowed Direct3D 9 swap chain. |
| Borderless, no backbuffer override | The swap chain remained 934×584 and windowed. The window filled the 1400×876 secondary display without window borders. |
| Borderless with 1920×1080 request | The game opened its named window, Direct3D reported an actual 1920×1080 windowed swap chain, and the borderless window filled the 1400×876 secondary display. |
| Separate 32-bit test fixture | Same legacy SDK version (31): converted an 800×600 fullscreen request into a 1920×1080 windowed device. |

All isolated game and launcher processes closed; the production executable and INI hashes were unchanged. The isolated DLL was left disabled after testing. No claim is made about visible image quality, primary-monitor placement, gameplay, Alt+Tab, device reset, or true widescreen HUD/FOV. The 1920×1080 measurement is the render backbuffer, not the physical size of the display.

The implementation is original. References used for design: [ThirteenAG's window handling](https://github.com/ThirteenAG/WidescreenFixesPack/blob/master/source/NFSMostWanted.WidescreenFix/Windowed.ixx), [NBA Live's per-game windowed switch](https://github.com/muratcansarkalkan/NBAWindowedMode/blob/main/EnableWindowed.cpp), and [the Microsoft presentation-parameter contract](https://learn.microsoft.com/en-us/windows/win32/direct3d9/d3dpresent-parameters). No NBA or NFS patch offsets or DLLs are reused.

## 1440p device-recreation follow-up

The first live attempt accepted 2560×1440 and later returned a Direct3D invalid-call error on device recreation. The revised build leaves the requested backbuffer dimensions unchanged while retrying with conservative windowed presentation options. It also avoids unnecessary borderless resizes and no longer overwrites the caller's parameters on total failure.

- Isolated Madden recreated its device on a different adapter, kept a real 2560×1440 windowed swap chain on both creations, and matched the 2560×1440 primary desktop. The process stayed alive for the 55-second capture, including focus changes, and was closed afterward.
- The standalone x86 regression fixture deliberately caused the same Direct3D invalid-call return on a second creation. The fallback succeeded and Direct3D still reported 2560×1440, not 1080p. This fixture does not establish that the original in-game rejection had the same cause.
- Installed the revised DLL in the requested game folder after verifying the above. The production mod INI still specifies the owner's chosen 2560×1440; the original launcher, game executable, and game INI were not changed. A copy of the prior DLL remains in the mod's Git-ignored Local workspace.
- Still unverified: the exact sequence that originally failed in the production copy, gameplay after kickoff, visual aspect ratio, and the native settings toggle.

## Primary-monitor candidate (not installed in the working game)

- The working install logged a 2560x1440 backbuffer displayed on DISPLAY13 (1400x876 in the game's coordinates). The candidate defaults to Windows' primary monitor. `PrimaryMonitor=0` preserves nearest-monitor placement.
- The x86 fixture started on the secondary monitor, verified both placement policies, and kept the 2560x1440 backbuffer in both cases. The fixture expects a secondary display.
- Through the isolated copy's normal `Play.exe`, the candidate opened on the 2560x1440 primary screen. The title screen responded to a click, but the visible Play Now row did not. It also did not respond in a borderless test with stock backbuffer dimensions. The reported Select Device dialog did not recur during these observed launches; its cause and any fix remain unverified. No candidate DLL or configuration was installed in the working copy.

### Mouse trace
- The traced Play Now down/up reached the game window at client (497,549), over the displayed button; Win32 cursor coordinates matched the message coordinates, but the menu did not advance. A click on the title screen did advance. This rules out Windows delivering the tested button click to the wrong window and leaves Madden's own menu input path as the next target.
- The early-placement candidate set the client to 2560x1440 before device creation, but the test window did not get foreground and its menu behavior was not verified. An on-time foreground check is required before drawing a conclusion about input.
- The framed control opened Select Teams after clicking the visible Play Now row. It used the stock render dimensions without borderless placement; the same test input failed on the borderless candidate.

## 1440p borderless presentation with working mouse input

Mode 3 keeps the original game-owned window and its input geometry. It creates an owned, non-activating borderless presentation window and directs the real Direct3D 9 backbuffer to it. The host forwards mouse events in the original window's coordinates. While the original game is in the foreground, the mod prevents its own UI thread from recentering the real cursor back inside that small window. Other processes and other display modes are not hooked.

The isolated Patch 6 game received a genuine 2560x1440 backbuffer; the second output window filled the Windows primary monitor at 2560x1440. Direct3D reported success when presenting repeatedly. Real Windows mouse input opened Play Now → Select Teams, and the right arrow changed the away team from Carolina to New England. A second fresh Play.exe launch repeated 1440p presentation and reached Select Teams. The graphics picker did not appear on either validated launch. Historical results above describe earlier prototypes, not this implementation.

Related implementations: [ThirteenAG's engine-window lifecycle](https://github.com/ThirteenAG/WidescreenFixesPack/blob/master/source/NFSMostWanted.WidescreenFix/Windowed.ixx) keeps window creation and style changes consistent with engine state. [NBA Live 2005's native frontend mouse mapping](https://github.com/muratcansarkalkan/NBALiveLauncher/blob/2fd6aba/GameLive2005.cpp#L364-L459) pairs a widescreen render transform with its own mapping to a 640×480 logical UI; its executable offsets are not portable to Madden. Our host avoids changing Madden's native input geometry rather than copying either game's offsets.

## Internal render resolution after Reset

Before changing the patch, we checked [Microsoft’s Direct3D Reset documentation](https://learn.microsoft.com/en-us/windows/win32/api/d3d9/nf-d3d9-idirect3ddevice9-reset) and compared [ThirteenAG’s Reset handling](https://github.com/ThirteenAG/d3d9-wrapper/blob/master/source/dllmain.cpp) and [NBA Live’s separate frontend mouse transform](https://github.com/muratcansarkalkan/NBALiveLauncher/blob/2fd6aba/GameLive2005.cpp#L364-L459). Those are references, not drop-in Madden fixes.

The old build created a 2560×1440 device, but Madden reset it to 640×480 at startup, to 800×600 for menus, and to 1024×768 on entering the default match. The borderless output window was stretching those smaller render areas. Device construction alone is not a rendering-resolution test.

Forcing 2560×1440 for the whole frontend produced a 2560×1440 backbuffer, main target and viewport, but the Select Sides panels were empty or incomplete. The previous build filled those panels and started the same matchup. Do not treat the all-mode prototype as working.

The scene-aware patch preserves the 640×480 movie and 800×600 frontend modes by default. Set both FrontendWidth and FrontendHeight to change the 800×600 frontend; the tested installation uses 2560×1440. When the game requests its larger gameplay mode, it preserves the configured 2560×1440 through Reset. Testing through the same Play.exe → Play Now → Select Sides → Play Game path verified the actual backbuffer, main render target and viewport at 2560×1440 on the field. The small 128×128 auxiliary target was left alone. Original texture resolution and 16:9 camera/HUD layout remain separate issues.

### Verified 1440p frontend clipping correction

The 1600×1200 comparison showed a sharp cut exactly at the old 800×600 boundary. Tracing confirmed that during Select Teams and Select Sides, Madden enables the [Direct3D 9 scissor test](https://learn.microsoft.com/en-us/windows/win32/direct3d9/scissor-test) and still sends clips like 0,0–800,600 and 50,113–300,313. The patch now scales those legacy rectangles into the configured frontend dimensions, only on the main backbuffer. It does not scale auxiliary render targets, already-full-size rectangles, or movie clips. Frontend mouse coordinates are also mapped into the configured render dimensions.

The combined 2560×1440 frontend and on-field build showed team logos, names and controls in Select Teams, accepted mouse clicks through Select Sides and Play Game, and rendered the resulting match at 2560×1440. The movie and low-resolution texture files themselves were not changed. Source investigation compared Microsoft’s documented behavior with existing wrapper Reset handling and NBA Live’s separate frontend input transform before testing Madden-specific changes.

## Release resolution picker

Copy the mod files beside a supported Patch 6 mainapp.exe. Open Madden 05 Display Settings.exe: select Windows primary or a named connected display, choose Match monitor or a fixed preset (720p through 3840×2160), then save. Custom sizes through 4096×2160 are supported. Start or restart the game normally; for the tested portable installation, use Play.exe. The picker does not launch the game or set a Windows display mode.

Match monitor uses the selected display's current **physical pixel** size, not its DPI-scaled logical size. Display modes above the limit are capped proportionately. A disconnected selected monitor falls back to Windows primary at the next launch. The borderless window fills the monitor even when the internal render resolution differs. The player-facing picker writes both frontend and gameplay overrides. Editing those two pairs separately in MaddenDisplay.ini is still available for advanced use.

Madden's original resolution menu still selects the request the engine uses on entering a match. Leave it at 1024×768 or higher for the current Patch 6 override; the stock 640×480 movie and 800×600 frontend modes have their own handling. The game menu is not expanded to 4K by this release and will not show the mod's actual render resolution. Aspect-ratio corrections and original texture quality remain separate.

Research: [NFS Most Wanted's resolution selector](https://github.com/ThirteenAG/WidescreenFixesPack/blob/master/source/NFSMostWanted.WidescreenFix/Resolution.ixx) defaults to desktop when available; [NBA Live Resolution](https://github.com/muratcansarkalkan/NBALiveResolution/blob/main/README.md) separates configured modes from selecting a mode in the game. [Microsoft's display enumeration docs](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-enumdisplaysettingsa) specify that current display modes are returned in physical pixels; this is why automatic sizing does not rely on DPI-virtualized window coordinates.

The build produces bin/Madden 05 Display Settings.exe. Its --self-test covers validation and atomic INI writes, and the D3D9 smoke can test fixed 720p and 4K, automatic physical sizing, missing-monitor fallback, and both frontend/gameplay resets.

Tested release picker: saving 4K using the actual dialog wrote 3840×2160 to both frontend and gameplay. The saved file then drove a fresh Play.exe session through Select Teams, Select Sides and into a match. The real backbuffer, main render target and viewport all measured 3840×2160, presented on a 2560×1440 test monitor. Separate hardware fixtures passed 1280×720, 3840×2160, automatic sizing on the primary and 200%-scaled secondary displays, and fallback when the selected monitor was missing.

## First-launch split-window regression

A fresh portable profile accepted the stock Select Device dialog and produced a 2560x1440 primary-monitor presentation host. Its original D3D/input window remained visible on the second monitor, leaving a black window there. Rendering itself was healthy. The native fix keeps the original game window beneath the presentation host after placement and restores that pairing after D3D resets, without taking foreground focus or replacing the game window. This follows the distinction in Microsoft's [Direct3D 9 device window documentation](https://learn.microsoft.com/en-us/windows/win32/direct3d9/working-with-device-windows).

- The dual-monitor fixture deliberately starts the game window on the second display, moves it back off the host before a reset, and confirms alignment and forwarded clicks at 2560x1440.
- A clean real game launch, after accepting the stock desktop HAL defaults, moved the game window's origin from the secondary to the primary. The native log confirmed a 2560x1440 presentation and mapped a click from the host to the real game window.
- A fresh profile with only a locally generated VIDEO.GUID did not show Select Device, but switched to a 640x480 backbuffer and did not reliably accept the test click. Adding the stock windowed/resolution keys on that clean profile did not fix the fallback. No prompt-suppression workaround or machine-specific GUID is included. Display Settings remains the mod's resolution and monitor control; the stock prompt remains the game's device setup.

## Play Now on a fresh display profile

A stock Select Device acceptance can retain a 934x584 native request while the mod renders at 2560x1440. Select Teams still emits 800x600-era clipping rectangles; the old correction only ran after an 800x600 reset. The correction now also recognizes the observed team-panel rectangles and full legacy clip in this startup path and keeps the existing backbuffer-only guard. Verified in the D3D9 fixture and visually in a fresh game: both team logos, team controls, ratings, and Select Sides were visible at 1440p.


## Saved-profile startup

A repeat launch could create two D3D devices and forward clicks before any reset updated input dimensions. It could also request exclusive 640x480 even though the mod targets 1440p. The DLL now sets input dimensions on device creation and retains the configured frontend size on a 640x480 reset. The standalone launcher applies the proven stock Windowed Mode=Yes workaround only to existing, unambiguous profiles with an enabled, receipt-matched Borderless mod. A clean profile still uses the stock setup path; no driver ID or user configuration is bundled.
