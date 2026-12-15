[CmdletBinding()]
param([switch]$BuildOnly,[string]$Catalog,[string]$Patch)
$ErrorActionPreference='Stop'
$setupName='MaddenNext27_Installer.exe'
$knownNames=@('Madden05Setup.exe','Madden27Next.exe',$setupName)
$versionPattern='(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){3}'
$version=(Get-Content -LiteralPath (Join-Path $PSScriptRoot 'InstallerReleaseVersion.txt') -Raw).Trim()
if($version -notmatch "\A$versionPattern\z"){
 throw 'InstallerReleaseVersion.txt must contain four dot-separated numbers, e.g. 1.1.0.0.'
}
$releaseRoot=Join-Path $PSScriptRoot 'Local\Releases'
foreach($path in @((Split-Path -Parent $releaseRoot),$releaseRoot)){
 if((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){
  throw "Release paths must not be links: $path"
 }
}
$release=Join-Path $releaseRoot ("MaddenInstaller_"+$version)
$build=Join-Path $PSScriptRoot 'Local\Build'
if(Test-Path -LiteralPath $release){throw "Installer version $version already exists. Bump InstallerReleaseVersion.txt; releases are never overwritten."}

# Own only plain, version-named directories containing exactly our regular setup EXE.
$existing=@()
if(Test-Path -LiteralPath $releaseRoot){
 $existing=@(Get-ChildItem -LiteralPath $releaseRoot -Directory -Force | ForEach-Object {
  $dir=$_
  if($dir.Name -cmatch "\AMaddenInstaller_($versionPattern)\z" -and -not ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint)){
   $releaseVersion=[version]$Matches[1]
   $files=@(Get-ChildItem -LiteralPath $dir.FullName -Force)
   if($files.Count -eq 1 -and $files[0].Name -cin $knownNames -and -not ($files[0].Attributes -band ([IO.FileAttributes]::Directory -bor [IO.FileAttributes]::ReparsePoint)) -and $files[0].Length -gt 0){
    [pscustomobject]@{Version=$releaseVersion; Name=$dir.Name}
   }
  }
 } | Sort-Object Version -Descending)
}
if($existing.Count -gt 0 -and $existing[0].Version -gt [version]$version){throw 'Use a version newer than the newest retained installer.'}

$oldCatalog=$env:MADDEN_MOD_CATALOG
$oldPatch=$env:MADDEN_OFFICIAL_PATCH
try {
 if($Catalog){$env:MADDEN_MOD_CATALOG=(Resolve-Path -LiteralPath $Catalog).Path}
 if($Patch){$env:MADDEN_OFFICIAL_PATCH=(Resolve-Path -LiteralPath $Patch).Path}
 if($BuildOnly){ & (Join-Path $PSScriptRoot 'Compile.cmd') build-only }else{ & (Join-Path $PSScriptRoot 'Compile.cmd') }
 if($LASTEXITCODE){throw 'Standalone setup build failed. No release was created.'}
}finally{
 $env:MADDEN_MOD_CATALOG=$oldCatalog
 $env:MADDEN_OFFICIAL_PATCH=$oldPatch
}
New-Item -ItemType Directory -Path $release | Out-Null
$out=Join-Path $release $setupName
[IO.File]::Copy((Join-Path $build $setupName),$out,$false)
$hash=Get-FileHash -LiteralPath $out -Algorithm SHA256
if($hash.Hash -ne (Get-FileHash -LiteralPath (Join-Path $build $setupName) -Algorithm SHA256).Hash){throw 'Published installer differs from the build output; older releases were not pruned.'}
# The new release is newest. Keep two prior releases; never delete recursively.
$resolvedRoot=(Get-Item -LiteralPath $releaseRoot -Force).FullName
foreach($oldRelease in ($existing | Select-Object -Skip 2)){
 $dir=Get-Item -LiteralPath (Join-Path $resolvedRoot $oldRelease.Name) -Force
 if($dir.Parent.FullName -ne $resolvedRoot -or $dir.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Cannot safely prune $($oldRelease.Name)."}
 $files=@(Get-ChildItem -LiteralPath $dir.FullName -Force)
 if($files.Count -ne 1 -or $files[0].Name -cnotin $knownNames -or $files[0].Attributes -band ([IO.FileAttributes]::Directory -bor [IO.FileAttributes]::ReparsePoint)){throw "Contents changed; not pruning $($oldRelease.Name)."}
 Remove-Item -LiteralPath $files[0].FullName
 [IO.Directory]::Delete($dir.FullName,$false)
 Write-Output "Pruned $($oldRelease.Name)"
}
$hash
Write-Output $out
