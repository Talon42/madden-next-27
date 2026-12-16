# Compile using the staged Database catalog without publishing a numbered release.
[CmdletBinding()]
param([switch]$PlanOnly)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
$database=Join-Path $repo 'Database'
$stage=Join-Path $database 'Local\Staged'
$base=$env:MADDEN_MOD_CATALOG
if(!$base){$base=Join-Path $repo 'Franchise\Budgets\Local\Finance2026\Catalog'}
$catalog=Join-Path ([IO.Path]::GetTempPath()) ('MaddenNext27-Catalog-'+[guid]::NewGuid().ToString('N'))
$old=$env:MADDEN_MOD_CATALOG
$guard=$env:MADDEN_DATABASE_CATALOG_RESOLVED
try {
 & python -B (Join-Path $PSScriptRoot 'Stage-DatabasePayload.py') --catalog $base --stage $stage --csv-root $database --output $catalog
 if($LASTEXITCODE){throw 'Database catalog validation failed. Run Database\_Stage Installer.cmd.'}
 if($PlanOnly){
  $cli=Join-Path $PSScriptRoot 'Local\Build\Madden05ModTool.exe'
  if(!(Test-Path -LiteralPath $cli -PathType Leaf)){throw 'Build the developer CLI first using option 3.'}
  & $cli plan --mods $catalog --profile Full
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
 # Preserve the resolved catalog in the temp folder for build diagnosis.
}
