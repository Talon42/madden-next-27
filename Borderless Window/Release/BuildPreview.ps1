param([ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9._-]{0,47}$')][string]$Version='preview')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$native=Join-Path $root 'Native Display'
$release=Join-Path $root 'Local\Releases'
$zip=Join-Path $release "Madden05-Borderless-$Version.zip"
$files=[ordered]@{
    'd3d9.dll'=(Join-Path $native 'bin\d3d9.dll')
    'Madden 05 Display Settings.exe'=(Join-Path $native 'bin\Madden 05 Display Settings.exe')
    'MaddenDisplay.ini'=(Join-Path $PSScriptRoot 'MaddenDisplay.ini')
    'Readme.txt'=(Join-Path $PSScriptRoot 'Readme.txt')
    'Detours-LICENSE.md'=(Join-Path $native 'Detours-LICENSE.md')
}
foreach($path in $files.Values){
 if(-not (Test-Path -LiteralPath $path -PathType Leaf)){throw "Required release input missing: $path. Run BuildNative.cmd first."}
}
if(Test-Path -LiteralPath $zip){throw "Release already exists: $zip. Choose a different -Version."}
New-Item -ItemType Directory -Path $release -Force|Out-Null
$work=Join-Path $release ('.pack-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work|Out-Null
try{
 $inputs=@(foreach($name in $files.Keys){
    $dest=Join-Path $work $name
    Copy-Item -LiteralPath $files[$name] -Destination $dest
    $dest
 })
 $pending=Join-Path $work 'preview.zip'
 Compress-Archive -LiteralPath $inputs -DestinationPath $pending -CompressionLevel Optimal
 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $archive=[IO.Compression.ZipFile]::OpenRead($pending)
 try{
    $names=@($archive.Entries|ForEach-Object FullName)
    if(Compare-Object ($files.Keys|Sort-Object) ($names|Sort-Object)){throw 'Archive entries did not match the release allowlist.'}
    foreach($entry in $archive.Entries){
       $stream=$entry.Open()
       try{$actual=(Get-FileHash -Algorithm SHA256 -InputStream $stream).Hash}
       finally{$stream.Dispose()}
       if($actual -ne (Get-FileHash -Algorithm SHA256 -LiteralPath $files[$entry.FullName]).Hash){
          throw "Archive bytes did not match the source for $($entry.FullName)."
       }
    }
 }finally{$archive.Dispose()}
 Move-Item -LiteralPath $pending -Destination $zip
 Write-Output $zip
}finally{
 foreach($name in @($files.Keys)+@('preview.zip')){
    $path=Join-Path $work $name
    if(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path -Force}
 }
 Remove-Item -LiteralPath $work
}
