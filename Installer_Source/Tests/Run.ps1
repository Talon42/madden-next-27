[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$d=Split-Path -Parent $PSScriptRoot
$compiler=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$out=Join-Path $d 'Test Outputs\Synthetic'
New-Item -ItemType Directory -Path $out -Force|Out-Null
$env:TEMP=$out
$env:TMP=$out
Push-Location -LiteralPath $d
try{
 $files=@('ModPlanner.cs','ModOperations.cs','Tests\ModEngineTests.cs')
 if(Test-Path -LiteralPath 'EaBigArchive.cs'){$files+='EaBigArchive.cs'}
 & $compiler /nologo /main:ModEngineTests "/out:$out\ModEngineTests.exe" /r:System.Web.Extensions.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll @files
 if($LASTEXITCODE){throw 'Synthetic test compilation failed.'}
 & $compiler /nologo /main:ModPlannerTests "/out:$out\ModPlannerTests.exe" /r:System.Web.Extensions.dll ModPlanner.cs Tests\ModPlannerTests.cs
 if($LASTEXITCODE){throw 'Planner test compilation failed.'}
 & "$out\ModPlannerTests.exe"
 if($LASTEXITCODE){throw 'Planner tests failed.'}
 & "$out\ModEngineTests.exe"
 if($LASTEXITCODE){throw 'Synthetic mod engine tests failed.'}
 & $compiler /nologo /target:exe /main:FirstLaunchTests "/out:$out\FirstLaunchTests.exe" /r:System.Web.Extensions.dll Player.cs XidiRuntime.cs Tests\FirstLaunchTests.cs
 if($LASTEXITCODE){throw 'First-launch test compilation failed.'}
 & "$out\FirstLaunchTests.exe"
 if($LASTEXITCODE){throw 'First-launch tests failed.'}
}finally{Pop-Location}
& (Join-Path $PSScriptRoot 'TestWorkspace.Tests.ps1')
