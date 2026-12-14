[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Media)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'TestWorkspace.ps1')
$build=Join-Path $PSScriptRoot 'Local\Build'
$owned=New-OwnedInstallRun $PSScriptRoot 'Rollback'
try {
 $a=[Reflection.Assembly]::LoadFrom((Join-Path $build 'Madden05Setup.exe'))
 $engine=$a.GetType('Setup')
 $report=[Action[string,int]]{param($s,$i) $s | Tee-Object -FilePath $owned.Log -Append | Write-Host}
 $files=$engine::Find((Resolve-Path -LiteralPath $Media).Path,$report)
 $target=$owned.Game
 # The official patch precondition fails before any elevated patch stage runs.
 $files[3]=Join-Path $PSScriptRoot 'Local\BaselineAssets\cover.png'
 try{
  $engine::Install($files,$target,$report)
  throw 'Expected patch verification failure.'
 }catch{
  if($_.Exception.ToString() -notlike '*patch changed*incomplete installation was removed*'){throw}
  Write-Host 'Unexpected official patch rejected and incomplete installation removed.'
 }
 if(Test-Path -LiteralPath $target){throw 'Patch rollback failed.'}
}catch{
 $_.ToString()|Add-Content -LiteralPath $owned.Log
 throw
}finally{Remove-OwnedInstallRun $owned}
