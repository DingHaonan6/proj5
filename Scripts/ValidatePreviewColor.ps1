param([string]$ImagePath = "")

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($ImagePath)) {
    $ImagePath = Join-Path $projectRoot "Media\ArenaPreview.png"
}
if (-not (Test-Path -LiteralPath $ImagePath)) {
    throw "Preview image not found: $ImagePath"
}

Add-Type -AssemblyName System.Drawing
$bitmap = [System.Drawing.Bitmap]::FromFile((Resolve-Path -LiteralPath $ImagePath))
try {
    $red = 0
    $yellow = 0
    $cyan = 0
    for ($x = 0; $x -lt $bitmap.Width; $x += 4) {
        for ($y = 0; $y -lt $bitmap.Height; $y += 4) {
            $pixel = $bitmap.GetPixel($x, $y)
            if ($pixel.R -gt 150 -and $pixel.G -lt 100 -and $pixel.B -lt 120) { $red++ }
            if ($pixel.R -gt 130 -and $pixel.G -gt 110 -and $pixel.B -lt 120) { $yellow++ }
            if ($pixel.G -gt 100 -and $pixel.B -gt 120 -and $pixel.R -lt 100) { $cyan++ }
        }
    }
} finally {
    $bitmap.Dispose()
}

if ($red -lt 500 -or $yellow -lt 100 -or $cyan -lt 1000) {
    throw "Preview color check failed. red=$red yellow=$yellow cyan=$cyan"
}
Write-Output "[VALIDATION][PASS] Preview color sample red=$red yellow=$yellow cyan=$cyan"
