[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Media)
$ErrorActionPreference='Stop'
$build=Join-Path $PSScriptRoot 'Local\Build'
$test=Join-Path $PSScriptRoot 'Local\Integration'
New-Item -ItemType Directory -Path $test -Force|Out-Null
$a=[Reflection.Assembly]::LoadFrom((Join-Path $build 'Madden05Setup.exe'))
$engine=$a.GetType('Setup')
$report=[Action[string,int]]{param($s,$i) Write-Host $s}
$files=$engine::Find((Resolve-Path -LiteralPath $Media).Path,$report)
$target=$engine::Destination($test,('Rollback-'+(Get-Date -Format 'yyyyMMdd-HHmmss')))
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
