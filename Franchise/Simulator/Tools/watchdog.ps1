param([Parameter(Mandatory=$true)][string]$Run)
$ErrorActionPreference='Stop'
$root=Join-Path (Split-Path -Parent $PSScriptRoot) 'Run Data\Runs'
if ($Run -notmatch '^Run-[A-Za-z0-9-]+$') { throw 'Use a specific Run-* directory name.' }
$folder=Join-Path $root $Run
$statePath=Join-Path $folder 'state.json'
if (-not (Test-Path -LiteralPath $statePath)) { [pscustomobject]@{run=$Run;status='not-started';completed=0} | ConvertTo-Json -Compress; exit }
$state=Get-Content -Raw -LiteralPath $statePath | ConvertFrom-Json
$cfg=Get-Content -Raw -LiteralPath (Join-Path $folder 'run.json') | ConvertFrom-Json
$archive=Join-Path $cfg.archive_root $Run
$age=[math]::Round(((Get-Date) - (Get-Item -LiteralPath $statePath).LastWriteTime).TotalSeconds,1)
$completed=0
for($i=0;$i -lt $cfg.seasons;$i++) {
  $year=$cfg.display_base+$cfg.first_year+$i
  $valid=$true
  foreach($kind in @('Reg','Post')) {
     $name="$kind$year"
     $fra=Join-Path $archive "$name.fra"
     $ledger=Join-Path $archive "Progression\$name.fra.progression"
     if(-not $state.checkpoint_hashes.$name -or -not (Test-Path -LiteralPath $fra -PathType Leaf) -or (Get-Item -LiteralPath $fra).Length -le 0) {$valid=$false;break}
     if($cfg.progression_ledger_version -and (-not (Test-Path -LiteralPath $ledger -PathType Leaf) -or (Get-Item -LiteralPath $ledger).Length -le 0)) {$valid=$false;break}
  }
  if(-not $valid){break};$completed++
}
$game=Get-CimInstance Win32_Process -Filter "Name='mainapp.exe'" | Where-Object {$_.ExecutablePath -eq (Join-Path $cfg.game 'mainapp.exe')}
$driver=Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {$_.CommandLine -and ($_.CommandLine.Contains('full_simulator.py') -or $_.CommandLine.Contains('career_simulator.py')) -and $_.CommandLine.Contains($folder)}
$pause=Get-ChildItem -LiteralPath $folder -Filter 'pause-*.json' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$status=if($state.step -eq 'complete' -and $completed -eq $cfg.seasons){'complete'}elseif(-not $game){'game-exited'}elseif(-not $driver){'driver-exited-or-paused'}elseif($age -gt 480){'stale'}else{'running'}
[pscustomobject]@{run=$Run;status=$status;completed=$completed;requested=$cfg.seasons;season=$cfg.display_base+$state.year;step=$state.step;cursor=$state.cursor;armed=$state.armed;secondsSinceJournal=$age;gamePid=@($game|ForEach-Object ProcessId);driverPid=@($driver|ForEach-Object ProcessId);lastPause=if($pause){$pause.Name}else{$null}} | ConvertTo-Json -Compress -Depth 4