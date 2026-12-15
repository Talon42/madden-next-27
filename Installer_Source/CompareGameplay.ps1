$ErrorActionPreference = 'Stop'
$gameplay = Join-Path (Split-Path $PSScriptRoot) Gameplay
$manifest = Get-Content -Raw -LiteralPath "$gameplay\mod.json" | ConvertFrom-Json
foreach ($item in @(
    @{Id='gameplay-dll'; Path='Local/RuntimeTest/Gameplay.dll'; Label='Test build'}
    @{Id='gameplay-dll'; Label='Installer DLL'}
    @{Id='gameplay-ini'; Label='Installer settings'}
)) {
    $asset = $manifest.assets | Where-Object id -eq $item.Id
    if (!$asset.path) { throw "Missing manifest entry for $($item.Id)" }
    $path = if ($item.Path) { $item.Path } else { $asset.path }
    Write-Host "$($item.Label) - Gameplay/$path"
    $file = Join-Path $gameplay $path
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) {
        Write-Host '  Missing'
        continue
    }
    $hash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
    Write-Host "  Actual   $hash"
    Write-Host "  Expected $($asset.sha256)"
    if ($hash -eq $asset.sha256) { Write-Host '  MATCH' }
    else { Write-Host '  DIFFERENT' }
}
Write-Host 'A different test build is OK. Use option 2 to validate installer files.'
