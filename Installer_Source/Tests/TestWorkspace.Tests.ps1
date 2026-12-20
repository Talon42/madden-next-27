[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$source=Split-Path -Parent $PSScriptRoot
$fixtureRoot=Join-Path $source 'Test Outputs\Synthetic'
New-Item -ItemType Directory -Path $fixtureRoot -Force|Out-Null
$fixture=Join-Path $fixtureRoot ('Madden-Workspace-Tests-'+[guid]::NewGuid().ToString('N'))
$fake=Join-Path $fixture 'Mods\Installer_Source'
$build=Join-Path $fake 'Build Outputs'
New-Item -ItemType Directory -Path $build -Force|Out-Null
foreach($name in 'TestWorkspace.ps1','LiveTest.ps1'){Copy-Item -LiteralPath (Join-Path $source $name) -Destination $fake}
. (Join-Path $fake 'TestWorkspace.ps1')
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$mock=Join-Path $fixture 'Mock.cs'
@"
using System;
using System.IO;
class Mock {
 public static int Main(string[] a) {
  string dest=a[Array.IndexOf(a,"--dest")+1];
  if(a[0]=="install"){
   Directory.CreateDirectory(dest);
   File.WriteAllText(Path.Combine(dest,"madden05-build.json"),"{}");
   Console.WriteLine("installed synthetic fixture");
  }
  if(a[0]=="verify" && Environment.GetEnvironmentVariable("MADDEN_TEST_FIXTURE_FAIL")=="1")return 17;
  return 0;
 }
}
"@|Set-Content -LiteralPath $mock -Encoding ascii
& $csc /nologo "/out:$build\Madden05ModTool.exe" $mock
if($LASTEXITCODE){throw 'Fixture build failed'}
$live=Join-Path $fake 'LiveTest.ps1'
$scratch=Join-Path $fixture '_Installer Test Scratch'
$logs=Join-Path $fake 'Test Outputs\Integration\Logs'
& $live -Media ignored -Profile VanillaPortable
if(Test-Path -LiteralPath $scratch){throw 'Success left a generated scratch parent behind'}
if(@(Get-ChildItem -LiteralPath $logs -Filter '*.receipt.json').Count -ne 1){throw 'Success failed to preserve its receipt'}
$prior=$env:MADDEN_TEST_FIXTURE_FAIL
try {
 $env:MADDEN_TEST_FIXTURE_FAIL='1'
 try{
  & $live -Media ignored -Profile VanillaPortable
  throw 'Expected the failed verification to propagate'
 }catch{if($_.Exception.Message -ne 'Integrated installation verification failed.'){throw}}
 if(Test-Path -LiteralPath $scratch){throw 'Failure left a generated scratch parent behind'}
}finally{$env:MADDEN_TEST_FIXTURE_FAIL=$prior}
try{
 & $live -Media ignored -Profile VanillaPortable -Destination (Join-Path $fake 'MustNotCreate')
 throw 'Inside destination should be rejected'
}catch{if($_.Exception.Message -notlike 'A full test install is not allowed*'){throw}}
$explicit=Join-Path $fixture 'CallerOwned'
& $live -Media ignored -Profile VanillaPortable -Destination $explicit
if(!(Test-Path -LiteralPath (Join-Path $explicit 'madden05-build.json'))){throw 'Caller-owned external path was removed'}
$run=New-OwnedInstallRun $fake 'OwnerGuard'
$marker=Join-Path $run.Run '.madden-test-owner'
Set-Content -LiteralPath $marker -Value 'wrong'
try{Remove-OwnedInstallRun $run;throw 'Bad marker should be rejected'}catch{if($_.Exception.Message -ne 'Ownership marker mismatch'){throw}}
Set-Content -LiteralPath $marker -Value $run.Id
$sibling=New-OwnedInstallRun $fake 'Sibling'
$sentinel=Join-Path $scratch 'keep.txt'
Set-Content -LiteralPath $sentinel -Value 'caller-owned'
Remove-OwnedInstallRun $run
if(!(Test-Path -LiteralPath $sibling.Run)){throw 'Sibling installer test run was removed'}
Remove-OwnedInstallRun $sibling
if(!(Test-Path -LiteralPath $sentinel)){throw 'Caller-owned file in scratch parent was removed'}
Remove-Item -LiteralPath $sentinel
Remove-EmptyInstallerScratch $scratch
if(Test-Path -LiteralPath $scratch){throw 'Empty scratch parent was not removed'}
Assert-PlainTree $fixture
$confirmed=(Resolve-Path -LiteralPath $fixture).ProviderPath
Assert-Inside $fixtureRoot $confirmed
if($confirmed -ne [IO.Path]::GetFullPath($fixture) -or [IO.Path]::GetFileName($confirmed) -notmatch '^Madden-Workspace-Tests-[a-f0-9]{32}$'){
 throw 'Synthetic fixture cleanup path mismatch'
}
Remove-Item -LiteralPath $confirmed -Recurse -Force
'PASS: empty scratch parent removed after success and failure; receipts, sibling runs and caller-owned paths preserved; unsafe cleanup rejected.'