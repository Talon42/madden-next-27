# Display verification and known limits

Render size, swap chain, output placement and native input are different measurements. Device creation alone is not a proof of the actual gameplay or menu resolution: stock initializes modes at 640x480, 800x600 and 1024x768 on later resets. The scene-aware runtime preserves or overrides each as configured, and leaves small offscreen targets alone.

| Case | Measured outcome |
|---|---|
| Fixed 2560x1440; recreated device | Both windowed swap chains kept 2560x1440; a deliberate invalid-call fixture recovered with the same requested size instead of silently dropping to 1080p |
| 1440p frontend and match | Both Select Teams panels and Select Sides rendered; physical clicks advanced into the match and the main target, viewport and backbuffer measured 2560x1440 |
| 4K using real settings app | Saved 3840x2160; frontend and field target/viewport matched on a 2560x1440 monitor |
| Automatic monitor fixture | Passed 720p/4K, native physical sizing on primary and 200%-scaled secondary, and disappeared monitor fallback |
| Clean profile with 934x584 device request | Active 1440p rendering still exposed legacy 800x600 panel clip rectangles; scoped back-buffer correction now keeps both panels visible |
| Saved existing profile | Warm device creation updates pointer scale before any Reset; launcher normalizes only a verified display-enabled existing Windowed Mode setting |
| Combined runtime, no ReShade | Confirmed game launch and 2560x1440 with the paired runtime; this does not prove all ReShade builds or fresh installs |

The overlay host is separate from the game's input window. Keep the native window paired under it so the second monitor does not retain a black window after device recreation. Proxy-era sidecars, output folders and recordings were development evidence, not release requirements. See the [current technical guide](../TECHNICAL.md) for maintained build paths.
