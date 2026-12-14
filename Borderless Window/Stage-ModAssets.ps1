[CmdletBinding()]
param([string] $VerifiedPackage)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'mod.json') -Raw | ConvertFrom-Json
$sources = @{
    'display-dll' = 'Native Display\bin\d3d9.dll'
    'settings-exe' = 'Native Display\bin\Madden 05 Display Settings.exe'
    'display-ini' = 'Release\MaddenDisplay.ini'
    'detours-license' = 'Native Display\Detours-LICENSE.md'
}
$store = Join-Path $PSScriptRoot 'Local\Assets'
$changes = @(foreach ($asset in $manifest.assets) {
    if (-not $sources.ContainsKey($asset.id) -or $asset.path -notmatch '^Local/Assets/([^/\\]+)$') {
        throw "Unexpected asset declaration: $($asset.id). Update the release source map intentionally."
    }
    $name = $Matches[1]
    $source = if ($VerifiedPackage) { Join-Path $VerifiedPackage $name } else { Join-Path $PSScriptRoot $sources[$asset.id] }
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
        throw "Missing source $source. Build Native Display or pass -VerifiedPackage with the extracted verified release."
    }
    $source = (Resolve-Path -LiteralPath $source).ProviderPath
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $source).Hash
    if ($hash -ne $asset.sha256) {
        throw "Unexpected SHA-256 for $source. Expected $($asset.sha256), found $hash. Use the verified bytes or validate and version a new mod release."
    }
    $destination = Join-Path $store $name
    if (Test-Path -LiteralPath $destination) {
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath $destination).Hash -ne $hash) {
            throw "Refusing to overwrite different staged bytes: $destination. Archive previous assets outside Local/Assets before staging."
        }
    } else {
        [pscustomobject] @{ Source = $source; Destination = $destination; Hash = $hash }
    }
})
New-Item -ItemType Directory -Path $store -Force | Out-Null
foreach ($change in $changes) {
    [System.IO.File]::Copy($change.Source, $change.Destination, $false)
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $change.Destination).Hash -ne $change.Hash) {
        throw "Staged bytes failed verification: $($change.Destination)"
    }
}
Write-Output "Verified $($manifest.assets.Count) assets for $($manifest.id) $($manifest.version) in $store."
