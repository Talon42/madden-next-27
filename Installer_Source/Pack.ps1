[CmdletBinding()]
param([switch]$BuildOnly)
$ErrorActionPreference='Stop'
$version=(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'InstallerReleaseVersion.txt') -Raw).Trim()
if($version -notmatch '\A(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){3}\z'){
 throw 'InstallerReleaseVersion.txt must contain four dot-separated numbers, e.g. 1.1.0.0.'
}
$release=Join-Path (Join-Path $PSScriptRoot 'Local\Releases') ("MaddenInstaller_"+$version)
$build=Join-Path $PSScriptRoot 'Local\Build'
if(Test-Path -LiteralPath $release){throw "Installer version $version already exists. Bump InstallerReleaseVersion.txt; releases are never overwritten."}
if($BuildOnly){ & (Join-Path $PSScriptRoot 'Compile.cmd') build-only }else{ & (Join-Path $PSScriptRoot 'Compile.cmd') }
if($LASTEXITCODE){throw 'Standalone setup build failed. No release was created.'}
New-Item -ItemType Directory -Path $release | Out-Null
$out=Join-Path $release 'Madden05Setup.exe'
[IO.File]::Copy((Join-Path $build 'Madden05Setup.exe'),$out,$false)
Get-FileHash -LiteralPath $out -Algorithm SHA256
Write-Output $out
