param([string]$Media,[string]$BuildDirectory=(Join-Path $PSScriptRoot 'Build Outputs'),[switch]$PreviewOnly)
$ErrorActionPreference='Stop'
$test=Join-Path $PSScriptRoot 'Test Outputs\Integration'
New-Item -ItemType Directory -Path $test -Force|Out-Null
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$a=[Reflection.Assembly]::LoadFrom((Join-Path $BuildDirectory 'MaddenNext27_Installer.exe'))
$w=[Activator]::CreateInstance($a.GetType('Window'))
try {
 $bitmap=[Drawing.Bitmap]::new($w.ClientSize.Width,$w.ClientSize.Height)
 try {
   $w.DrawToBitmap($bitmap,[Drawing.Rectangle]::new(0,0,$bitmap.Width,$bitmap.Height))
   $bitmap.Save((Join-Path $test 'Installer-preview.png'))
 }finally{$bitmap.Dispose()}
}finally{$w.Dispose()}
if($PreviewOnly){return}
if(!$Media){throw 'Specify -Media with the complete owned retail source folder, or use -PreviewOnly.'}
. (Join-Path $PSScriptRoot 'TestWorkspace.ps1')
$owned=New-OwnedInstallRun $PSScriptRoot 'Extract'
try {
 $engine=$a.GetType('Setup')
 $report=[Action[string,int]]{param($msg,$pct) "$pct% $msg" | Tee-Object -FilePath $owned.Log -Append | Write-Host}
 $files=$engine::Find((Resolve-Path -LiteralPath $Media).Path,$report)
 $target=$owned.Game
 New-Item -ItemType Directory -Path $target|Out-Null
 $engine::Extract($files,$target,$report)
 $missing=Get-Content -LiteralPath (Join-Path $target 'common_filelist.txt')|Where-Object {
  !(Test-Path -LiteralPath (Join-Path $target ($_.Substring(4).Replace('*.* /s',''))))
 }
 if($missing){throw "Missing extracted files: $missing"}
 Get-FileHash -LiteralPath (Join-Path $target 'mainapp.exe'),(Join-Path $target 'patch.exe') | Tee-Object -FilePath $owned.Log -Append
}catch{
 $_.ToString()|Add-Content -LiteralPath $owned.Log
 throw
}finally{Remove-OwnedInstallRun $owned}
