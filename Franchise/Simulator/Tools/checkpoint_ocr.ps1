$ErrorActionPreference = 'Stop'
# The simulator's JSON-lines pipe is UTF-8, independent of the console code page.
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.DataWriter, Windows.Storage.Streams, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Media.Ocr, ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 1 -and
  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
function Await-Result($operation, [Type]$type) {
  $task = $asTask.MakeGenericMethod($type).Invoke($null, @($operation))
  $task.GetAwaiter().GetResult()
}
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) { throw 'No Windows OCR language is installed' }
while ($line = [Console]::ReadLine()) {
  try {
    $stream = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
    try {
      $writer = [Windows.Storage.Streams.DataWriter]::new($stream)
      try {
        $writer.WriteBytes([Convert]::FromBase64String($line))
        $null = Await-Result ($writer.StoreAsync()) ([uint32])
        $null = $writer.DetachStream()
      } finally { $writer.Dispose() }
      $stream.Seek(0)
      $decoder = Await-Result ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
      $bitmap = Await-Result ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
      try {
        $result = Await-Result ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        $rows = @()
        foreach ($row in $result.Lines) {
          $rows += ,@{text=$row.Text; words=@(foreach ($word in $row.Words) {
            $r=$word.BoundingRect; @{text=$word.Text;x=$r.X;y=$r.Y;w=$r.Width;h=$r.Height}
          })}
        }
        [Console]::WriteLine((ConvertTo-Json -InputObject $rows -Compress -Depth 5))
      } finally { $bitmap.Dispose() }
    } finally { $stream.Dispose() }
  } catch {
    [Console]::WriteLine((ConvertTo-Json -InputObject @{error=$_.Exception.Message} -Compress))
  }
}
