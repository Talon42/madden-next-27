param([string]$TestGame='F:\Madden 05\MaddenNext27')
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$db=Join-Path $repo 'Database'
$receipt=Get-Content -LiteralPath (Join-Path $db 'Build Data\Staged\receipt.json') -Raw | ConvertFrom-Json
$expected=$receipt.finance.gameplaySha256
if($expected -notmatch '\A[0-9a-fA-F]{64}\z'){throw 'No valid runtime pin in Database stage receipt.'}
foreach($p in @((Join-Path $db 'Build Data\ReleaseRuntime\MaddenMods.dll'),(Join-Path $TestGame 'MaddenMods.dll'))){
 if(!(Test-Path -LiteralPath $p -PathType Leaf)){throw "Missing runtime: $p"}
 $actual=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash
 [pscustomobject]@{Path=$p; SHA256=$actual; StageMatch=($actual -eq $expected)}
}
