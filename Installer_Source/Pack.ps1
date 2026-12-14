[CmdletBinding()]
param([ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')][string]$Label='preview',[switch]$BuildOnly)
$ErrorActionPreference='Stop'
$release=Join-Path (Join-Path $PSScriptRoot 'Local\Releases') ("Madden05-Setup-"+$Label)
$build=Join-Path $PSScriptRoot 'Local\Build'
if(Test-Path -LiteralPath $release){throw 'Choose a new release label; packaging never overwrites an existing folder.'}
if($BuildOnly){ & (Join-Path $PSScriptRoot 'Compile.cmd') build-only }else{ & (Join-Path $PSScriptRoot 'Compile.cmd') }
if($LASTEXITCODE){throw 'Standalone setup build failed. No release was created.'}
New-Item -ItemType Directory -Path $release | Out-Null
$out=Join-Path $release 'Madden05Setup.exe'
[IO.File]::Copy((Join-Path $build 'Madden05Setup.exe'),$out,$false)
Get-FileHash -LiteralPath $out -Algorithm SHA256
Write-Output $out
