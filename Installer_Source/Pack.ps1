[CmdletBinding()]
param([ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')][string]$Label='preview')
$ErrorActionPreference='Stop'
$parent=Join-Path $PSScriptRoot 'Local\Releases'
$release=Join-Path $parent ("Madden05-Setup-"+$Label)
$build=Join-Path $PSScriptRoot 'Local\Build'
$cli=Join-Path $build 'Madden05ModTool.exe'
foreach($name in @('Madden05Setup.exe','Madden05ModTool.exe')){
 if(!(Test-Path -LiteralPath (Join-Path $build $name) -PathType Leaf)){throw 'Run Compile.cmd before packaging.'}
}
if(Test-Path -LiteralPath $release){throw 'Choose a new release label; packaging never overwrites an existing folder.'}
New-Item -ItemType Directory -Path $parent -Force|Out-Null
$work=Join-Path $parent ('.stage-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work|Out-Null
try{
 foreach($name in @('Madden05Setup.exe','Madden05ModTool.exe')){Copy-Item -LiteralPath (Join-Path $build $name) -Destination $work}
 & $cli catalog --mods (Split-Path -Parent $PSScriptRoot) --dest (Join-Path $work 'Mods')
 if($LASTEXITCODE){throw "Catalog validation failed; incomplete packaging files are in $work."}
 foreach($profile in @('VanillaPortable','CoreOnly','Full')){
  & $cli plan --mods (Join-Path $work 'Mods') --profile $profile --manifest (Join-Path $work ("plan-"+$profile+".json"))
  if($LASTEXITCODE){throw "Profile $profile failed; no release was created."}
 }
 Move-Item -LiteralPath $work -Destination $release
 Write-Output $release
}catch{throw "Packaging failed; nothing published. Inspect $work. $($_.Exception.Message)"}
