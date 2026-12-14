# Release preview

`BuildPreview.ps1` packages the existing outputs of [BuildNative.cmd](../Native%20Display/BuildNative.cmd). From the Borderless Window folder, run:

```powershell
.ReleaseBuildPreview.ps1 -Version preview
```

The command writes `LocalReleasesMadden05-Borderless-preview.zip` under the mod folder. It refuses to overwrite a preview with the same name; choose a new label when rebuilding. This is local packaging, not a GitHub publication step.

The ZIP contains the built DLL, settings executable, this folder's default configuration and player readme, and the Detours license. It excludes the original game, Play.exe, any saves, binaries from the test fixture, and any local logs or configuration.
