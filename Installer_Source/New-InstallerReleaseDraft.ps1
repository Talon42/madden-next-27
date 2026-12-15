[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][ValidatePattern('\A(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){3}\z')]
    [string]$Version,
    [ValidatePattern('\A[0-9a-fA-F]{64}\z')][string]$ApprovedSha256,
    [ValidatePattern('\A[0-9a-fA-F]{40}\z')][string]$SourceCommit,
    [string[]]$Change,
    [switch]$CreateDraft
)
$ErrorActionPreference='Stop'
$repo='Talon42/madden-next-27'
$url="https://github.com/$repo.git"
$name='MaddenNext27_Installer.exe'
$tag="v$Version"
$repoRoot=Split-Path -Parent $PSScriptRoot
$nl=[Environment]::NewLine

if($CreateDraft -and (!$ApprovedSha256 -or !$SourceCommit -or !$Change)){
    throw 'Draft creation requires an explicitly approved version and SHA-256, its source commit, and release notes.'
}
$notes=@()
foreach($line in $Change){
    if($line -notmatch '\A([A-Za-z][A-Za-z0-9 &/-]{0,39})\s+\|\s+([^\r\n<>]{1,200})\z'){
        throw 'Use one "Area | Player-facing change" item per change.'
    }
    $notes+=('- **{0}** | {1}' -f $Matches[1].Trim(),$Matches[2].Trim())
}

. (Join-Path $PSScriptRoot 'TestWorkspace.ps1')
$folder=Join-Path $PSScriptRoot "Local\Releases\MaddenInstaller_$Version"
$path=Join-Path $folder $name
$cli=Join-Path $PSScriptRoot 'Local\Build\Madden05ModTool.exe'
foreach($check in @($path,$cli)){
    Assert-RealPathChain $check
    if(!(Test-Path -LiteralPath $check -PathType Leaf)){throw "Required local file not found: $check"}
}

# Hold the exact approved bytes read-only until the upload and verification finish.
$lease=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
try {
    $sha=(Get-FileHash -InputStream $lease -Algorithm SHA256).Hash
    if($ApprovedSha256 -and $sha -ne $ApprovedSha256){throw 'The installer does not match the approved SHA-256.'}
    $result=@(& $cli verify-bundle --setup $path)
    if($LASTEXITCODE){throw 'Installer bundle verification failed.'}
    if(($result -join $nl) -notmatch ('(?m)^Installer v'+[regex]::Escape($Version)+':')){
        throw 'The installer embedded version does not match the requested release.'
    }
    $result|Write-Output
    Write-Output "Repository: $repo"
    Write-Output "Draft: $tag"
    Write-Output "Only asset: $path"
    Write-Output "SHA-256: $sha"
    $notes|Write-Output

    if(!$CreateDraft){Write-Output 'Plan only; no release, tag or upload was created.';return}
    if(!$PSCmdlet.ShouldProcess("$repo $tag","Create a draft with the one approved installer")){return}

    $origin=& git -C $repoRoot remote get-url --push origin
    if($LASTEXITCODE -or "$origin".Trim() -cne $url){throw 'Git origin does not match the release repository.'}
    & git -C $repoRoot fetch $url main
    if($LASTEXITCODE){throw 'Could not verify GitHub main.'}
    & git -C $repoRoot merge-base --is-ancestor $SourceCommit FETCH_HEAD
    if($LASTEXITCODE){throw 'The selected source commit is not on GitHub main.'}
    $declared=@(& git -C $repoRoot show "$($SourceCommit):Installer_Source/InstallerReleaseVersion.txt")
    if($LASTEXITCODE -or ($declared -join $nl).Trim() -cne $Version){
        throw 'The source commit does not declare the approved installer version.'
    }
    $existingTag=@(& git -C $repoRoot ls-remote --tags $url "refs/tags/$tag")
    if($LASTEXITCODE -or $existingTag.Count){throw 'Remote tag lookup failed or the version is already tagged. Nothing was overwritten.'}
    $gh=(Get-Command gh -CommandType Application -ErrorAction Stop).Source
    # Filter in PowerShell, avoiding native argument quoting differences in jq.
    $existing=@(& $gh api --paginate "repos/$repo/releases?per_page=100" --jq '.[].tag_name')
    if($LASTEXITCODE -or $existing -contains $tag){throw 'Release lookup failed or a release/draft already uses this version. Nothing was overwritten.'}

    $file=[IO.Path]::GetTempFileName()
    try{
        [IO.File]::WriteAllText($file,($notes -join $nl)+$nl,[Text.UTF8Encoding]::new($false))
        & $gh release create $tag $path --repo $repo --draft --latest=false --target $SourceCommit --title "Madden NEXT 27 | PC Edition v$Version" --notes-file $file
        if($LASTEXITCODE){throw 'Draft creation or upload failed. Inspect GitHub for an incomplete draft before retrying.'}
    }finally{
        Remove-Item -LiteralPath $file -Force
    }

    $state=(& $gh release view $tag --repo $repo --json isDraft,assets,databaseId,url,tagName) | ConvertFrom-Json
    if($LASTEXITCODE -or !$state.isDraft -or $state.tagName -cne $tag -or @($state.assets).Count -ne 1 -or $state.assets[0].name -cne $name){
        throw 'The GitHub draft or its single-file asset list could not be verified.'
    }
    $asset=(& $gh api "repos/$repo/releases/$($state.databaseId)/assets") | ConvertFrom-Json
    if($LASTEXITCODE -or @($asset).Count -ne 1 -or $asset.name -cne $name -or $asset.size -ne $lease.Length -or $asset.digest -ne "sha256:$sha"){
        throw 'The uploaded asset did not match the approved bytes, or GitHub did not return its SHA-256. Inspect the draft; nothing was published.'
    }
    Write-Output "Verified GitHub draft: $($state.url)"
}finally{
    $lease.Dispose()
}
