$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$dataDirectory=Join-Path $env:TEMP 'madden-contract-benchmark'
New-Item -ItemType Directory -Force $dataDirectory | Out-Null
Invoke-WebRequest 'https://github.com/nflverse/nflverse-data/releases/download/contracts/historical_contracts.parquet' -OutFile (Join-Path $dataDirectory 'historical_contracts.parquet')
foreach ($year in 2023..2025) {
    Invoke-WebRequest "https://github.com/nflverse/nflverse-data/releases/download/snap_counts/snap_counts_$year.csv" -OutFile (Join-Path $dataDirectory "snaps_$year.csv")
}
python benchmark_analysis.py --data $dataDirectory --audit AuditedCapInput.csv --out .
