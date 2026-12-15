[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$detours=Join-Path $repo 'Borderless Window\Native Display\bin\Detours401'
if($env:MADDEN_DETOURS_ROOT){$detours=$env:MADDEN_DETOURS_ROOT}
$lib=Join-Path $detours 'lib.X86\detours.lib'
if(!(Test-Path -LiteralPath $lib -PathType Leaf)){throw 'Build pinned x86 Detours with Native Display first.'}
if((& git -C $detours rev-parse HEAD) -ne 'e4bfd6b03e50de46b47abfbd1e46b384f0c5f833'){throw 'Unexpected Detours version.'}
$vswhere=Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs=& $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if(!$vs){throw 'Visual Studio x86 tools are unavailable.'}
$out=Join-Path (Join-Path $PSScriptRoot 'Local') ('DevBuild-'+[Guid]::NewGuid().ToString('N'))
New-Item -Path $out -ItemType Directory | Out-Null
$def=Join-Path $repo 'Gameplay\Runtime\Gameplay.def'
@"
@echo off
call "$vs\VC\Auxiliary\Build\vcvars32.bat" || exit /b 1
cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "$PSScriptRoot\ChartTransactionTests.cpp" /Fe:ChartTransactionTests.exe || exit /b 1
ChartTransactionTests.exe || exit /b 1
cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc /LD /I"$detours\include" "$PSScriptRoot\PregameDepthChart.cpp" "$lib" /link /DEF:"$def" /OUT:Gameplay.dll || exit /b 1
dumpbin /exports Gameplay.dll > Gameplay.exports.txt || exit /b 1
"@ | Set-Content -LiteralPath (Join-Path $out 'build.cmd') -Encoding ascii
Push-Location -LiteralPath $out
try {
    & .\build.cmd
    if($LASTEXITCODE -ne 0){throw 'Depth-chart development build failed.'}
    if(!(Select-String -LiteralPath 'Gameplay.exports.txt' -Pattern '\bMaddenGameplayTickV1\b')) {throw 'Gameplay export missing.'}
    Get-FileHash -LiteralPath 'Gameplay.dll'
} finally {Pop-Location}
