# Build the 64-bit offline bridge and compare exact C++ vectors across x86/x64.
$ErrorActionPreference='Stop'
$feature=Split-Path $PSScriptRoot -Parent
$out=Join-Path $feature 'Build Output\ReplacementProgressionTrial'
New-Item -ItemType Directory -Path $out -Force | Out-Null
$env:TEMP=$out;$env:TMP=$out
$vswhere=Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs=& $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if(!$vs){throw 'Visual Studio C++ build tools are required'}
$src=Join-Path $feature 'Tools\OfflineModel.cpp'
$test=Join-Path $feature 'Tests\ReplacementParityTests.cpp'
foreach($arch in '32','64'){
    $vc=Join-Path $vs "VC\Auxiliary\Build\vcvars$arch.bat"
    $runner=Join-Path $out "offline-$arch.cmd"
    $lines=@('@echo off',('call "'+$vc+'" || exit /b 1'),('pushd "'+$out+'" || exit /b 1'))
    if($arch -eq '64'){
        $lines+=('cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc /LD "'+$src+'" /link /OUT:OfflineModel.dll || exit /b 1')
    }
    $lines+=('cl /nologo /std:c++17 /W4 /WX /O2 /MT /EHsc "'+$test+'" /Fo:Parity'+$arch+'.obj /Fe:Parity'+$arch+'.exe || exit /b 1')
    $lines+=('Parity'+$arch+'.exe > Parity'+$arch+'.txt || exit /b 1')
    $lines+='popd'
    Set-Content -LiteralPath $runner -Value $lines -Encoding Ascii
    & $runner
    if($LASTEXITCODE -ne 0){throw "Offline $arch-bit build failed"}
}
$a=Get-Content "$out\Parity32.txt" -Raw
$b=Get-Content "$out\Parity64.txt" -Raw
if($a -cne $b){throw "Offline/runtime integer parity mismatch: $a / $b"}
$a
Get-FileHash -LiteralPath "$out\OfflineModel.dll"
