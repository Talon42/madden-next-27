# Local display preview ZIP

This packages the display mod for local testing. It does not publish a release or build the main installer.

From the Borderless Window folder, run `./Release/BuildPreview.ps1 -Version preview` after building [Native Display](../Native%20Display/README.md). The ZIP appears at `Local/Releases/Madden05-Borderless-preview.zip`. Pick a new version label if that file already exists.

The ZIP contains only the DLL, settings app, default INI, player readme, and license. The script does not edit game files. See the [packager](BuildPreview.ps1) for its exact allowlist.
