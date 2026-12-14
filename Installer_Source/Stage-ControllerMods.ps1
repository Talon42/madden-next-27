
[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$BaselineGame,
 [Parameter(Mandatory=$true)][string]$ApprovedGame,
 [Parameter(Mandatory=$true)][string]$XidiZip
)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
$config=Join-Path $repo 'Controller Config'
$art=Join-Path $repo 'Controller Artwork'
$python=(Get-Command python -CommandType Application -ErrorAction Stop|Select-Object -First 1).Source
$gen=Join-Path $PSScriptRoot 'Tools\Make-BinaryDelta.py'
$stage=Join-Path ([IO.Path]::GetTempPath()) ('MaddenControllerAssets-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage|Out-Null
function Hash($file){(Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash.ToLowerInvariant()}
function RequireHash($file,$expected){if((Hash $file) -ne $expected){throw "Unexpected bytes: $file"}}
$deltas=@(
 @{id='button-labels';path='data0/DB_TEMPLATES.dat';old='14506eb0c7d200a49bfbed9e773a63e31f0fac72a9fd2b6ba2fc5214ee63c2ae';new='37efb84feef0953bd2d259069bb9b3a96fa25ccc18921b795dd6070630b45aea'},
 @{id='button-font';path='data0/UIS_LIB_FONTS.dat';old='c3bacdb9d26e1686c496c256421f4d7241a7703d2c4aa7338ea3d293b09e03be';new='29193dac84af734452777be716565c8cf960863b4fbe4d7088e5b6949472f2b2'},
 @{id='receiver-badges';path='data1/STADATA.dat';old='7ca1962d5561f1fd3d98b367da8c633b3e6ca615a6d5ee07828d5e417a073fcb';new='dfdda534e5996a4a7c3d0df74f4ba18ba623057a372b5fcc934d83a97664ed45'}
)
try{
 $local=Join-Path $stage 'Config';$localArt=Join-Path $stage 'Art'
 New-Item -ItemType Directory -Path $local,$localArt|Out-Null
 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $zip=[IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $XidiZip).ProviderPath)
 try{
  foreach($file in @('dinput8.dll','Xidi.32.dll')){
   $entries=@($zip.Entries|Where-Object FullName -ceq ('Xidi-v5.0.0/Win32/'+$file))
   if($entries.Count -ne 1){throw "Missing unique Win32 entry $file in official Xidi 5.0.0 archive"}
   [IO.Compression.ZipFileExtensions]::ExtractToFile($entries[0],(Join-Path $local $file),$false)
  }
 }finally{$zip.Dispose()}
 RequireHash "$local\dinput8.dll" '7f2a1c7616515153d899b726c8ecf72d5fa81c27a9d14b5c394cdd2e09f325c5'
 RequireHash "$local\Xidi.32.dll" '771c991cfbf7d02dc58eb1a83ca39a68b1a029446cfef1f8875150de6aca38a8'
 Copy-Item -LiteralPath "$config\Xidi.ini" -Destination $local
 RequireHash "$local\Xidi.ini" 'd33a29766e2d52baad1d516419cf4be7289421d0c755935549bd9fff34ac8dc7'
 foreach($license in 'LICENSE','Boost_LICENSE','Hookshot_LICENSE','XstdBitSet_LICENSE'){
  Copy-Item -LiteralPath "$config\ThirdParty\Xidi\$license" -Destination $local
 }
 $png=Join-Path $repo 'Artwork\Controller\Xbox\Final\PlayCall-Badges.png'
 RequireHash $png '890c8a418b694473dabdb81a1b2c58879bbbc001ab4dc2ec65833de510ed7aed'
 Copy-Item -LiteralPath $png -Destination $localArt
 foreach($entry in $deltas){
   $old=Join-Path $BaselineGame $entry.path;$new=Join-Path $ApprovedGame $entry.path
   RequireHash $old $entry.old
   if($entry.id -eq 'button-labels'){
     $new=Join-Path $stage 'DB_TEMPLATES.dat'
     & $python (Join-Path $PSScriptRoot 'Tools\Make-PlayCallLabels.py') $old $new
     if($LASTEXITCODE){throw 'Patch 6 label generation failed'}
   }
   if($entry.id -eq 'button-font' -and (Hash $new) -eq '818f95bbf47461d2702caaf6998d7df5eee43219b78c0f4f596d74e9a2d18ec5'){
     $candidate=Join-Path $stage 'ScopedFont'
     & $python (Join-Path $PSScriptRoot 'Tools\Make-NativeMenuFonts.py') $old $new $candidate
     if($LASTEXITCODE){throw 'Scoped native font generation failed'}
     $new=Join-Path $candidate 'UIS_LIB_FONTS.dat'
   }
   RequireHash $new $entry.new
   & $python $gen $old $new (Join-Path $localArt ($entry.id+'.bdelta'))
   if($LASTEXITCODE){throw "Delta generation failed: $($entry.id)"}
 }
 $packs=@(
  @{root=$config;source=$local},
  @{root=$art;source=$localArt}
 )
 foreach($pack in $packs){
   $manifest=Get-Content -LiteralPath (Join-Path $pack.root 'mod.json') -Raw|ConvertFrom-Json
   foreach($asset in $manifest.assets){
     $name=Split-Path -Leaf $asset.path
     if($asset.path -cne "Local/Assets/$name"){throw 'Unexpected controller asset path'}
     RequireHash (Join-Path $pack.source $name) $asset.sha256
     $target=Join-Path $pack.root $asset.path
     if((Test-Path -LiteralPath $target) -and (Hash $target) -ne $asset.sha256){throw "Refusing to overwrite different staged bytes: $target"}
   }
 }
 foreach($pack in $packs){
   $manifest=Get-Content -LiteralPath (Join-Path $pack.root 'mod.json') -Raw|ConvertFrom-Json
   $dest=Join-Path $pack.root 'Local\Assets'
   New-Item -ItemType Directory -Path $dest -Force|Out-Null
   foreach($asset in $manifest.assets){
     $name=Split-Path -Leaf $asset.path;$target=Join-Path $dest $name
     if(!(Test-Path -LiteralPath $target)){[IO.File]::Copy((Join-Path $pack.source $name),$target,$false)}
     RequireHash $target $asset.sha256
   }
 }
 'Controller assets staged; no game files changed.'
} finally{
 $found=(Resolve-Path -LiteralPath $stage).ProviderPath
 if($found -ne [IO.Path]::GetFullPath($stage) -or [IO.Path]::GetDirectoryName($found).TrimEnd('\') -ne [IO.Path]::GetTempPath().TrimEnd('\') -or [IO.Path]::GetFileName($found) -notmatch '^MaddenControllerAssets-[a-f0-9]{32}$'){
  throw 'Refusing to clean unexpected controller staging directory'
 }
 Remove-Item -LiteralPath $found -Recurse -Force
}
