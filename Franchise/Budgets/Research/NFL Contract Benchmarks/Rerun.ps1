param(
    [Parameter(Mandatory=$true)][string]$Work,
    [string]$Python='python'
)
$ErrorActionPreference='Stop'
# All downloaded research and generated reports stay beneath the Madden root.
$root=Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))))
$rootFull=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
$target=[IO.Path]::GetFullPath($Work)
if(!$target.StartsWith($rootFull,[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $target)){
    throw 'Work must be a new directory beneath the Madden project root.'
}
$owner=Split-Path -Parent $target
while($owner -and $owner.TrimEnd('\') -ne $rootFull.TrimEnd('\')){
    if(Test-Path -LiteralPath $owner){
        $entry=Get-Item -LiteralPath $owner -Force
        if($entry.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)){throw 'Do not write through a reparse point.'}
    }
    $owner=Split-Path -Parent $owner
}
$data=Join-Path $target 'Inputs'
$out=Join-Path $target 'Benchmark'
New-Item -Path $data -ItemType Directory -Force | Out-Null
Invoke-WebRequest 'https://github.com/nflverse/nflverse-data/releases/download/contracts/historical_contracts.parquet' -OutFile (Join-Path $data 'historical_contracts.parquet')
foreach($year in 2023..2025){
    Invoke-WebRequest "https://github.com/nflverse/nflverse-data/releases/download/snap_counts/snap_counts_$year.csv" -OutFile (Join-Path $data "snaps_$year.csv")
}
& $Python -B (Join-Path $PSScriptRoot 'benchmark_analysis.py') --data $data --audit (Join-Path $PSScriptRoot 'AuditedCapInput.csv') --out $out
if($LASTEXITCODE){throw "Benchmark generation failed: $LASTEXITCODE"}
Write-Output "Research output: $out"
