param([string]$TestGameDirectory)
$ErrorActionPreference='Stop'
$bin=Join-Path $PSScriptRoot 'bin'
New-Item -ItemType Directory -Path $bin -Force | Out-Null
$source=Join-Path $PSScriptRoot 'Borderless.cs'
$manifest=Join-Path $PSScriptRoot 'TestLauncher.manifest'
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$self=Join-Path $bin 'Borderless.exe'
$runner=Join-Path $bin 'Start Borderless Test.exe'
& $csc /nologo /target:exe /platform:x64 /optimize+ "/out:$self" $source
if($LASTEXITCODE -ne 0){throw "Prototype compilation failed: $LASTEXITCODE"}
& $self --self-test
if($LASTEXITCODE -ne 0){throw "Window self-test failed: $LASTEXITCODE"}
& $csc /nologo /target:winexe /platform:x64 /optimize+ "/out:$runner" "/win32manifest:$manifest" $source
if($LASTEXITCODE -ne 0){throw "Test runner compilation failed: $LASTEXITCODE"}
if($TestGameDirectory){
  $copy=Get-Item -LiteralPath $TestGameDirectory
  if(!$copy.PSIsContainer -or !(Test-Path -LiteralPath (Join-Path $copy.FullName 'mainapp.exe') -PathType Leaf) -or !(Test-Path -LiteralPath (Join-Path $copy.FullName 'Play.exe') -PathType Leaf)){
    throw 'Supply a separate, working portable Madden test copy.'
  }
  Set-Content -LiteralPath (Join-Path $bin 'test-game-path.txt') -Value $copy.FullName -Encoding utf8
}
Write-Output $runner
