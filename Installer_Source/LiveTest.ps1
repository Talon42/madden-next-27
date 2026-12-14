[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$Media,
 [ValidateSet('VanillaPortable','CoreOnly','Full','Custom')][string]$Profile='Full',
 [string]$Select,
 [string]$TrustedScript,
 [string]$Destination,
 [string]$BuildDirectory=(Join-Path $PSScriptRoot 'Local\Build'),
 [string]$Catalog=(Join-Path $BuildDirectory 'Mods')
)
$ErrorActionPreference='Stop'
$cli=Join-Path $BuildDirectory 'Madden05ModTool.exe'
$fixtures=Join-Path $PSScriptRoot 'Local\Integration'
if(!$Destination){
 New-Item -ItemType Directory -Path $fixtures -Force|Out-Null
 $Destination=Join-Path $fixtures ('Game-'+$Profile+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
}
if($Profile -ne 'VanillaPortable' -and !(Test-Path -LiteralPath $Catalog)){
 & $cli catalog --mods (Split-Path -Parent $PSScriptRoot) --dest $Catalog
 if($LASTEXITCODE){throw 'Unable to stage installed catalog.'}
}
$flags=@('install','--media',$Media,'--dest',$Destination,'--mods',$Catalog,'--profile',$Profile)
if($Select){$flags+=@('--select',$Select)}
if($TrustedScript){$flags+=@('--trust-script',$TrustedScript)}
& $cli @flags
if($LASTEXITCODE){throw 'Live installation failed.'}
& $cli verify --dest $Destination
if($LASTEXITCODE){throw 'Integrated installation verification failed.'}
Write-Output $Destination
