[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$Media,
 [ValidateSet('VanillaPortable','CoreOnly','Full','Custom')][string]$Profile='Full',
 [string]$Select,
 [string]$TrustedScript,
 [string]$Destination,
 [string]$BuildDirectory=(Join-Path $PSScriptRoot 'Build Outputs'),
 [string]$Catalog=(Join-Path $BuildDirectory 'Mods')
)
$ErrorActionPreference='Stop'
$cli=Join-Path $BuildDirectory 'Madden05ModTool.exe'
. (Join-Path $PSScriptRoot 'TestWorkspace.ps1')
$owned=$null
if($Destination){
 $Destination=Assert-TestDestinationOutsideSource $PSScriptRoot $Destination
}else{
 $owned=New-OwnedInstallRun $PSScriptRoot "Live-$Profile"
 $Destination=$owned.Game
}
function Write-TestOutput {
 param([Parameter(ValueFromPipeline=$true)]$Line)
 process { if($owned){$Line | Tee-Object -FilePath $owned.Log -Append}else{$Line} }
}
try {
 if($Profile -ne 'VanillaPortable' -and !(Test-Path -LiteralPath $Catalog)){
  & $cli catalog --mods (Split-Path -Parent $PSScriptRoot) --dest $Catalog | Write-TestOutput
  if($LASTEXITCODE){throw 'Unable to stage installed catalog.'}
 }
 $flags=@('install','--media',$Media,'--dest',$Destination,'--mods',$Catalog,'--profile',$Profile)
 if($Select){$flags+=@('--select',$Select)}
 if($TrustedScript){$flags+=@('--trust-script',$TrustedScript)}
 & $cli @flags | Write-TestOutput
 if($LASTEXITCODE){throw 'Live installation failed.'}
 & $cli verify --dest $Destination | Write-TestOutput
 if($LASTEXITCODE){throw 'Integrated installation verification failed.'}
 if(!$owned){Write-Output $Destination}
}catch{
 if($owned){$_.ToString()|Add-Content -LiteralPath $owned.Log}
 throw
}finally{
 if($owned){
  try {
   $receipt=Join-Path $Destination 'madden05-build.json'
   if(Test-Path -LiteralPath $receipt -PathType Leaf){
    Assert-RealPathChain $receipt
    Copy-Item -LiteralPath $receipt -Destination $owned.Receipt
   }
  }finally{Remove-OwnedInstallRun $owned}
 }
}
