
# Shared lifecycle for generated installer test fixtures. Never remove a caller-owned path.
function Assert-RealPathChain([string]$Path) {
    $cur=[IO.Path]::GetFullPath($Path)
    while($cur) {
        if(Test-Path -LiteralPath $cur) {
            $item=Get-Item -LiteralPath $cur -Force
            if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Refusing a linked test path: $cur"}
        }
        $cur=[IO.Path]::GetDirectoryName($cur)
    }
}
function Assert-Inside([string]$Root,[string]$Path) {
    $r=[IO.Path]::GetFullPath($Root).TrimEnd('\')+'\'
    $p=[IO.Path]::GetFullPath($Path)
    if(!$p.StartsWith($r,[StringComparison]::OrdinalIgnoreCase)){throw "Not inside test root: $p"}
}
function New-OwnedInstallRun([string]$SourceRoot,[string]$Kind) {
    $project=Split-Path -Parent (Split-Path -Parent $SourceRoot)
    $scratch=Join-Path $project '_Installer Test Scratch'
    $logs=Join-Path $SourceRoot 'Test Outputs\Integration\Logs'
    Assert-RealPathChain $scratch
    Assert-RealPathChain $logs
    New-Item -ItemType Directory -Path $scratch,$logs -Force|Out-Null
    $id=[guid]::NewGuid().ToString('N')
    $run=Join-Path $scratch "run-$id"
    Assert-Inside $scratch $run
    [IO.Directory]::CreateDirectory($run)|Out-Null
    Set-Content -LiteralPath (Join-Path $run '.madden-test-owner') -Value $id -Encoding ascii
    $prefix=Join-Path $logs ('{0}-{1}-{2}' -f $Kind,(Get-Date -Format 'yyyyMMdd-HHmmss'),$id.Substring(0,8))
    [pscustomobject]@{Root=$scratch;Run=$run;Id=$id;Game=(Join-Path $run 'Game');Log=($prefix+'.log');Receipt=($prefix+'.receipt.json')}
}
function Assert-PlainTree([string]$Path) {
    Assert-RealPathChain $Path
    $dirs=New-Object 'Collections.Generic.Stack[string]'
    $dirs.Push($Path)
    while($dirs.Count) {
        foreach($entry in Get-ChildItem -LiteralPath ($dirs.Pop()) -Force -ErrorAction Stop) {
            if($entry.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Refusing to clean a tree containing a link: $($entry.FullName)"}
            if($entry.PSIsContainer){$dirs.Push($entry.FullName)}
        }
    }
}
function Assert-TestDestinationOutsideSource([string]$SourceRoot,[string]$Destination) {
    $p=[IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination))
    $r=[IO.Path]::GetFullPath($SourceRoot).TrimEnd('\')
    if($p.Equals($r,[StringComparison]::OrdinalIgnoreCase) -or $p.StartsWith($r+'\',[StringComparison]::OrdinalIgnoreCase)){
        throw 'A full test install is not allowed inside Installer_Source. Omit -Destination for an automatically cleaned test copy.'
    }
    Assert-RealPathChain $p
    $p
}
function Remove-EmptyInstallerScratch([string]$Path) {
    $full=[IO.Path]::GetFullPath($Path)
    if([IO.Path]::GetFileName($full) -cne '_Installer Test Scratch'){throw 'Unexpected installer scratch folder name'}
    Assert-RealPathChain $full
    if(!(Test-Path -LiteralPath $full -PathType Container)){return}
    $resolved=(Resolve-Path -LiteralPath $full -ErrorAction Stop).ProviderPath
    if($resolved -ne $full){throw 'Installer scratch path mismatch'}
    # Never recurse on the shared parent. A sibling run or user file is not ours.
    if(Get-ChildItem -LiteralPath $resolved -Force -ErrorAction Stop | Select-Object -First 1){return}
    try { [IO.Directory]::Delete($resolved,$false) }
    catch [IO.IOException] {
        # Tolerate another run creating a child or removing the parent first.
        if([IO.Directory]::Exists($resolved) -and !(Get-ChildItem -LiteralPath $resolved -Force -ErrorAction Stop | Select-Object -First 1)){throw}
    }
}
function Remove-OwnedInstallRun($Owned) {
    Assert-Inside $Owned.Root $Owned.Run
    $checked=(Resolve-Path -LiteralPath $Owned.Run -ErrorAction Stop).ProviderPath
    if([IO.Path]::GetDirectoryName($checked) -ne $Owned.Root -or [IO.Path]::GetFileName($checked) -ne "run-$($Owned.Id)"){throw 'Ownership path mismatch'}
    Assert-PlainTree $checked
    $marker=Join-Path $checked '.madden-test-owner'
    if(!(Test-Path -LiteralPath $marker -PathType Leaf) -or (Get-Content -LiteralPath $marker -Raw).Trim() -ne $Owned.Id){throw 'Ownership marker mismatch'}
    Remove-Item -LiteralPath $checked -Recurse -Force -ErrorAction Stop
    Remove-EmptyInstallerScratch $Owned.Root
}
