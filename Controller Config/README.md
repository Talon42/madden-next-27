# Controller Config 1 and Xbox prompts

The approved Xbox layout is the default Config 1 on the supported Madden NFL 2005 Patch 6 build. There is no Custom.1 requirement and no dependency on reWASD. Xidi supplies one virtual DirectInput controller to Madden from XInput. This is game-local, not a Windows driver install.

## Behavior and source

- Use the installed Play.exe, not mainapp.exe directly. The launcher checks the known game version, Xidi binaries, and exact mapper configuration before applying the digital Config 1 overrides. It updates the live device table and the two matching stock default tables so re-entering Practice does not restore stock button assignments. It leaves the game's analog mapping rows alone.
- Button order is A, B, X, Y, LB, RB, View, Menu, LS, RS. The virtual left stick is squared at 100% via Xidi. This eliminated the reproduced slowdown when changing direction on the verified setup. LT and RT are not mapped to new digital buttons; no new trigger or right-stick actions are promised.
- Play Call shows A to select the play under the applied mapping. Confirmed in Practice with the approved layout; not a claim of coverage across every controller or game mode. Gray sprite and artwork changes are documented separately under Artwork/Controller.
- The shipped Xidi.ini disables logs. The launcher recognizes both exact verified ini variants (logging on or off) but rejects altered mappings. The byte-for-byte logging-off config here is pinned by its SHA-256; do not normalize its line endings.

## Reproducing the launcher

The Launcher folder contains the verified test launcher sources, side-by-side manifest, and a synthetic INI-pin fixture for future development. Build on Windows with the .NET Framework 4 compiler:

    %WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /optimize+ /platform:x86 /target:winexe /out:<local-output>\Play.exe /r:System.Web.Extensions.dll /win32manifest:Player.manifest Player.cs XboxConfig1.cs

Run the command from Launcher and use an existing local output directory outside tracked source. The exact tested launcher hash is below; if compiler metadata changes the binary, use the newly compiled launcher as the installer baseline resource. Use the root installer to stage and package this mod rather than overwriting a working game. Recovery is by reinstalling a verified baseline/previous bundle in a separate destination, not patching an unknown build in place.

## Xidi provenance and packaging

Use the Win32 DInput8 wrapper and core library from [Xidi v5.0.0](https://github.com/samuelgr/Xidi/releases/tag/v5.0.0), not the x64 files or HookModule variant. Preserve the upstream license and bundled third-party notices in ThirdParty/Xidi with redistributions. Runtime binaries are installer assets in ignored local storage, not source-control inputs.

| File | Verified SHA-256 |
| --- | --- |
| Win32/dinput8.dll | 7F2A1C7616515153D899B726C8ECF72D5FA81C27A9D14B5C394CDD2E09F325C5 |
| Win32/Xidi.32.dll | 771C991CFBF7D02DC58EB1A83CA39A68B1A029446CFEF1F8875150DE6ACA38A8 |
| Xidi.ini | D33A29766E2D52BAAD1D516419CF4BE7289421D0C755935549BD9FFF34AC8DC7 |
| Verified test Play.exe | 2E90E756E52A29822E77EDFD541EBD9EEF502E7598708AC008AF6D44A223E9E0 |


The production launcher entry point is Installer_Source/Player.cs; it compiles against Launcher/XboxConfig1.cs and only engages the controller patch when all three known Xidi inputs match. The launcher is installed as the baseline Play.exe so its existing receipt and first-launch verification remain intact; the controller-config manifest supplies the optional runtime inputs. See [Artwork Packaging](Artwork%20Packaging.md) for the staging command. This folder owns the controller code, archive patch tools and combined manifest. [Artwork/Controller/Xbox](../Artwork/Controller/Xbox/README.md) holds source graphics and final PNGs. The combined package depends on Borderless Window for the shared display DLL; the developer can still plan Borderless alone. The optional test snapshot in Launcher/Player.cs remains the reference for the verified local run.
