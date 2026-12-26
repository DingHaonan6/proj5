$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$previewPath = Join-Path $projectRoot "Media\ArenaPreview.png"
if (-not (Test-Path -LiteralPath $previewPath)) {
    throw "Preview image is missing: $previewPath"
}

Add-Type -AssemblyName System.Drawing
$image = [System.Drawing.Bitmap]::FromFile($previewPath)
try {
    $samples = @(
        $image.GetPixel(10, 10),
        $image.GetPixel([Math]::Floor($image.Width / 2), [Math]::Floor($image.Height / 2)),
        $image.GetPixel($image.Width - 10, $image.Height - 10)
    )
    foreach ($sample in $samples) {
        if ($sample.A -ne 255) {
            throw "Preview PNG contains transparent pixels"
        }
    }
    Write-Output "[VALIDATION][PASS] Preview PNG is opaque ($($image.Width)x$($image.Height))"
} finally {
    $image.Dispose()
}
