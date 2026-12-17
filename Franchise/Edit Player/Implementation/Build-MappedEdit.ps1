param([switch]$MapDiagnostic,[switch]$FaceRenderDiagnostic,[switch]$ProductionDryRun,[switch]$FranchiseHistory,[string]$StockUiArchive)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
$runtime=Join-Path $repo 'Gameplay\Runtime'
$detours=Join-Path $repo 'Borderless Window\Native Display\bin\Detours401'
$lib=Join-Path $detours 'lib.X86\detours.lib'
if(!(Test-Path -LiteralPath $lib -PathType Leaf)){throw 'Existing x86 Detours build not found'}
if((& git -C $detours rev-parse HEAD) -ne 'e4bfd6b03e50de46b47abfbd1e46b384f0c5f833'){throw 'Unexpected Detours source'}
$vs=& (Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe') -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if(!$vs){throw 'Visual Studio tools unavailable'}
if($FranchiseHistory -and !$ProductionDryRun){throw 'History uses the full Gameplay production test profile.'}
if($ProductionDryRun) {
    if($MapDiagnostic -or $FaceRenderDiagnostic){throw 'Production dry run cannot include diagnostic hooks'}
    if(!$StockUiArchive -or !(Test-Path -LiteralPath $StockUiArchive -PathType Leaf)){throw 'Supply a stock UI archive to verify'}
    & python -B (Join-Path $PSScriptRoot 'build-flow.py') $StockUiArchive
    if($LASTEXITCODE -ne 0){throw 'Stock editor scene verification failed'}
}
$registry=Get-Content -LiteralPath (Join-Path $runtime 'ModuleRegistry.cpp') -Raw
if(!$ProductionDryRun) {
if(!$registry.Contains('static ModuleEntry modules[]={') -or !$registry.Contains('namespace Kickoff {')){throw 'Unexpected runtime registry'}
$registry=$registry.Replace('namespace Kickoff {', ('Gameplay::ModuleResult EditPlayerMenuTraceTick(const Gameplay::ModuleContext&);'+[Environment]::NewLine+'namespace Kickoff {'))
$registry=$registry.Replace('static ModuleEntry modules[]={', ('static ModuleEntry modules[]={'+[Environment]::NewLine+'        {L"edit-player-preview",EditPlayerMenuTraceTick},'))
$registry=$registry.Replace('Gameplay::ModuleResult EditPlayerMenuTraceTick(', 'Gameplay::ModuleResult LabelTraceTick(const Gameplay::ModuleContext&); Gameplay::ModuleResult EditPlayerMenuTraceTick(')
$registry=$registry.Replace('{L"edit-player-preview",EditPlayerMenuTraceTick},','{L"top-preview",LabelTraceTick},{L"context-trace",EditPlayerMenuTraceTick},')
}
$mode=if($ProductionDryRun){'ProductionDryRun'}elseif($FaceRenderDiagnostic){'FaceRenderDiagnosticBuild'}elseif($MapDiagnostic){'MappedEditorMapBuild'}else{'MappedPolicyBuild'}
$mapDefine=if($ProductionDryRun){'/DMADDEN_EDIT_PLAYER_PRODUCTION'}elseif($FaceRenderDiagnostic){'/DMADDEN_FACE_RENDER_DIAGNOSTIC'}elseif($MapDiagnostic){'/DMADDEN_EDIT_MAP_DIAGNOSTIC'}else{''}
$out=Join-Path (Join-Path (Split-Path -Parent $PSScriptRoot) 'Local') $mode
if($FranchiseHistory){$out=Join-Path $repo 'Franchise\History\Local\GameplayTest'}
New-Item -ItemType Directory -Path $out -Force | Out-Null
$historyOptions=''
$historyTests=''
if($FranchiseHistory){
    $history=Join-Path $repo 'Franchise\History'
    & py -B "$history\generate_history.py" "$out\HistoryRows.inc"
    if($LASTEXITCODE -ne 0){throw 'History baseline validation failed'}
    $historyOptions='/DMADDEN_FRANCHISE_HISTORY /I"'+$out+'" "'+$history+'\FranchiseHistory.cpp"'
    $historyTests='cl /nologo /std:c++17 /W4 /WX /MT /I"'+$out+'" "'+$history+'\HistoryTests.cpp" /Fe:HistoryTests.exe && HistoryTests.exe || exit /b 1'
}
$reg=if($ProductionDryRun){Join-Path $runtime 'ModuleRegistry.cpp'}else{Join-Path $out 'TraceRegistry.cpp'}
if(!$ProductionDryRun){$registry | Set-Content -LiteralPath $reg -Encoding ascii}
$policyTest=if($ProductionDryRun){'cl /nologo /std:c++17 /W4 /WX /MT "'+(Join-Path $PSScriptRoot 'MappedEditsTests.cpp')+'" /Fe:MappedEditsTests.exe && MappedEditsTests.exe || exit /b 1'}else{''}
$sources=@(
 "$runtime\Gameplay.cpp", "$runtime\Configuration.cpp", "$runtime\Diagnostics.cpp", "$runtime\GameVersion.cpp", $reg,
 "$repo\Gameplay\Kickoff\KickoffTee.cpp", "$repo\Gameplay\Touchbacks\KickoffTouchback.cpp",
 "$repo\Gameplay\Overtime\Overtime.cpp", "$repo\Franchise\Schedule\FranchiseRuntime.cpp",
 "$repo\Franchise\Depth Chart\PregameDepthChart.cpp", "$repo\Startup Videos\StartupVideos.cpp", "$PSScriptRoot\MappedEditPreview.cpp", "$PSScriptRoot\MappedEditTrace.cpp"
) | ForEach-Object { '"' + $_ + '"' }
@"
@echo off
call "$vs\VC\Auxiliary\Build\vcvars32.bat" || exit /b 1
cd /d "$out" || exit /b 1
cl /nologo /std:c++17 /W4 /O2 /MT /EHsc /LD /I"$runtime" /I"$(Join-Path (Split-Path -Parent $PSScriptRoot) 'Local')" /I"$detours\include" /DMADDEN_FRANCHISE_CANDIDATE /DMADDEN_DEPTH_CHART_RELEASE /DMADDEN_STARTUP_VIDEO_SKIP $mapDefine $($sources -join ' ') $historyOptions user32.lib advapi32.lib "$lib" /link /DEF:"$runtime\Gameplay.def" /OUT:Gameplay.dll || exit /b 1
$policyTest
$historyTests
dumpbin /exports Gameplay.dll > Gameplay.exports.txt || exit /b 1
"@ | Set-Content -LiteralPath (Join-Path $out 'build.cmd') -Encoding ascii
& (Join-Path $out 'build.cmd')
if($LASTEXITCODE -ne 0) { throw 'Preview guard build failed' }
if(!(Select-String -LiteralPath (Join-Path $out 'Gameplay.exports.txt') -Pattern '\bMaddenGameplayTickV1\b')) { throw 'Missing gameplay export' }
Get-FileHash -LiteralPath (Join-Path $out 'Gameplay.dll')
