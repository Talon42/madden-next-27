# Borderless display - technical guide

The x86 launcher loads the receipt-owned combined runtime. Native Display/CombinedDisplayBootstrap.inl guards the Patch 6 factory call (RVA 0x2CC564), IAT (0x40A510) and thunk (0x3B34BC), delegates to the Windows-selected Direct3D9 provider, and wraps the returned object. MaddenDisplay.cpp applies the display settings through CreateDevice, Reset and Present, adjusts window placement and pointer mapping, and hosts the controller-art integration. DisplayChoice.h owns monitor/DPI choice. The DisplaySettings source and resource files build the separate settings app; Smoke.cpp is an optional synthetic graphics fixture, not the executable patched by the installer.

## Cursor focus

In borderless mode, background Madden cannot reposition or confine the desktop pointer. On focus loss, the display layer releases only the active clip it still owns. Verify by switching to another app, moving the pointer across the entire Madden monitor, then returning to Madden and checking menu pointer input.

## Rebuild

The [complete shared runtime build](../Gameplay/TECHNICAL.md) produces Gameplay/Build Output/CombinedDisplayTrial/MaddenMods.dll. The optional Native Display/BuildNative.cmd uses the pinned x86 Detours checkout in Build Inputs/Detours401 and writes the settings utility and a legacy reference proxy to Native Display/Build Output. Native Display/BuildSmoke.cmd builds its separate fixture. Neither that legacy proxy nor the fixture ships. Keep user ReShade files untouched.

## Worked source edit

To try a smaller fallback for unavailable desktop detection, open Native Display/MaddenDisplay.cpp, go to ResolveDisplay, and change only its final fallback `MaddenDisplay::Size{1920,1080}` to `{1600,900}`. Do not change the validators or normal monitor path. Rebuild the complete profile. In an authorized closed test build, check that invalid detection and no explicit fixed pair select 1600x900, while a valid 1440p display is unchanged. Read the actual back buffer and check pointer alignment; restore the prior DLL or revert the initializer and rebuild. For ordinary users, Fixed display settings give a supported size without code changes.

See [display evidence](Research/Implementation%20and%20Test%20History.md). A no-ReShade live check does not certify every third-party chain or installer installation.
