[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Media)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'TestWorkspace.ps1')
$build=Join-Path $PSScriptRoot 'Build Outputs'
$owned=New-OwnedInstallRun $PSScriptRoot 'Rollback'
try {
 $a=[Reflection.Assembly]::LoadFrom((Join-Path $build 'MaddenNext27_Installer.exe'))
 $engine=$a.GetType('Setup')
 $report=[Action[string,int]]{param($s,$i) $s | Tee-Object -FilePath $owned.Log -Append | Write-Host}
 $files=$engine::Find((Resolve-Path -LiteralPath $Media).Path,$report)
 $target=$owned.Game
 # Substitute the wrong disc after successful discovery; the elevated patch must not run.
 $files[0]=$files[1]
 try{
  $engine::Install($files,$target,$report)
  throw 'Expected disc verification failure.'
 }catch{
  if($_.Exception.ToString() -notlike '*Disc changed*incomplete installation was removed*'){throw}
  Write-Host 'Unexpected disc rejected and incomplete installation removed.'
 }
 if(Test-Path -LiteralPath $target){throw 'Disc rollback failed.'}
}catch{
 $_.ToString()|Add-Content -LiteralPath $owned.Log
 throw
}finally{Remove-OwnedInstallRun $owned}
