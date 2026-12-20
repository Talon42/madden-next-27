# Compile using the staged Database catalog without publishing a numbered release.
[CmdletBinding()]
param([switch]$PlanOnly,[ValidateSet("Full","VanillaPortable","CoreOnly","Custom")][string]$Profile="Full",[string]$Select)
if($Profile -eq "Custom" -and !$Select){throw "Custom requires -Select with explicit mod IDs."}
if($Select -and $Profile -ne "Custom"){throw "-Select requires -Profile Custom."}
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
$database=Join-Path $repo 'Database'
$stage=Join-Path $database 'Build Data\Staged'
$base=$env:MADDEN_MOD_CATALOG
if(!$base){$base=Join-Path $repo 'Installer_Source\Build Inputs\Catalog'}
. (Join-Path $PSScriptRoot 'TestWorkspace.ps1')
$scratch=Join-Path $PSScriptRoot 'Build Outputs'
Assert-RealPathChain $scratch
New-Item -ItemType Directory -Path $scratch -Force | Out-Null
$catalog=Join-Path $scratch ('MaddenNext27-Catalog-'+[guid]::NewGuid().ToString('N'))
$old=$env:MADDEN_MOD_CATALOG
$guard=$env:MADDEN_DATABASE_CATALOG_RESOLVED
try {
 & python -B (Join-Path $PSScriptRoot 'Stage-DatabasePayload.py') --catalog $base --stage $stage --csv-root $database --output $catalog
 if($LASTEXITCODE){throw 'Database catalog validation failed. Run Database\_Stage Installer.cmd.'}
 if($PlanOnly){
  $cli=Join-Path $PSScriptRoot 'Build Outputs\Madden05ModTool.exe'
  if(!(Test-Path -LiteralPath $cli -PathType Leaf)){throw 'Build the developer CLI first using option 3.'}
  $argsList=@('plan','--mods',$catalog,'--profile',$Profile)
  if($Select){$argsList+=@('--select',$Select)}
  & $cli @argsList
  if($LASTEXITCODE){throw 'Installer catalog plan failed.'}
  return
 }
 $env:MADDEN_MOD_CATALOG=$catalog
 $env:MADDEN_DATABASE_CATALOG_RESOLVED='1'
 & (Join-Path $PSScriptRoot 'Compile.cmd')
 if($LASTEXITCODE){throw 'Standalone installer build failed.'}
}finally{
 $env:MADDEN_MOD_CATALOG=$old
 $env:MADDEN_DATABASE_CATALOG_RESOLVED=$guard
 if(Test-Path -LiteralPath $catalog){
  Assert-Inside $scratch $catalog
  Assert-RealPathChain $catalog
  if((Get-Item -LiteralPath $catalog).Name -cnotmatch '\AMaddenNext27-Catalog-[a-f0-9]{32}\z'){throw "Unexpected catalog location"}
  if(Get-ChildItem -LiteralPath $catalog -Force -Recurse | Where-Object {$_.Attributes -band [IO.FileAttributes]::ReparsePoint}){throw "Linked item in temporary catalog"}
  Remove-Item -LiteralPath $catalog -Recurse -Force
 }
}
