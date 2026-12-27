param(
    [string[]]$ImagePaths = @()
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
if ($ImagePaths.Count -eq 0) {
    $ImagePaths = @(
        (Join-Path $projectRoot "Media\ArenaPreview.png"),
        (Join-Path $projectRoot "Media\DuoPreview.png")
    )
}

Add-Type -AssemblyName System.Drawing

function Test-PreviewImage {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        throw "Preview image not found: $Path"
    }

    $bitmap = [System.Drawing.Bitmap]::FromFile((Resolve-Path -LiteralPath $Path))
    try {
        if ($bitmap.Width -lt 640 -or $bitmap.Height -lt 360) {
            throw "Preview image is too small: $($bitmap.Width)x$($bitmap.Height)"
        }
        $aspect = [double]$bitmap.Width / [double]$bitmap.Height
        if ([Math]::Abs($aspect - (16.0 / 9.0)) -gt 0.04) {
            throw "Preview image aspect ratio is not 16:9: $($bitmap.Width)x$($bitmap.Height)"
        }

        $sampleCount = 0
        $opaqueCount = 0
        $brightCount = 0
        $saturatedCount = 0
        $redCount = 0
        $yellowCount = 0
        $cyanCount = 0
        $blueCount = 0
        $purpleCount = 0
        $bandRedCount = 0
        $bandBlueCount = 0

        # Sampling keeps the gate quick while still covering the full frame.
        for ($x = 0; $x -lt $bitmap.Width; $x += 4) {
            for ($y = 0; $y -lt $bitmap.Height; $y += 4) {
                $pixel = $bitmap.GetPixel($x, $y)
                $sampleCount++
                if ($pixel.A -eq 255) { $opaqueCount++ }

                $maxChannel = [Math]::Max($pixel.R, [Math]::Max($pixel.G, $pixel.B))
                $minChannel = [Math]::Min($pixel.R, [Math]::Min($pixel.G, $pixel.B))
                if ($maxChannel -gt 35) { $brightCount++ }
                if (($maxChannel - $minChannel) -gt 55 -and $maxChannel -gt 70) { $saturatedCount++ }

                if ($pixel.R -gt 150 -and $pixel.G -lt 100 -and $pixel.B -lt 125) {
                    $redCount++
                    if ($y -ge ($bitmap.Height * 0.30) -and $y -le ($bitmap.Height * 0.78)) { $bandRedCount++ }
                }
                if ($pixel.R -gt 130 -and $pixel.G -gt 110 -and $pixel.B -lt 125) { $yellowCount++ }
                if ($pixel.G -gt 100 -and $pixel.B -gt 120 -and $pixel.R -lt 110) { $cyanCount++ }
                if ($pixel.B -gt 120 -and $pixel.R -lt 90 -and $pixel.G -lt 140) {
                    $blueCount++
                    if ($y -ge ($bitmap.Height * 0.30) -and $y -le ($bitmap.Height * 0.78)) { $bandBlueCount++ }
                }
                if ($pixel.R -gt 80 -and $pixel.B -gt 100 -and $pixel.G -lt 80) { $purpleCount++ }
            }
        }

        if ($opaqueCount -ne $sampleCount) {
            throw "Preview contains transparent samples: $Path"
        }
        if (($brightCount / [double]$sampleCount) -lt 0.12) {
            throw "Preview is too dark or black: $Path"
        }
        if (($saturatedCount / [double]$sampleCount) -lt 0.08) {
            throw "Preview has insufficient color contrast: $Path"
        }

        $name = [System.IO.Path]::GetFileName($Path)
        if ($name -eq "ArenaPreview.png") {
            if ($redCount -lt 200 -or $yellowCount -lt 100 -or $cyanCount -lt 1000 -or $purpleCount -lt 100) {
                throw "Arena preview color coverage failed: red=$redCount yellow=$yellowCount cyan=$cyanCount purple=$purpleCount"
            }
        } elseif ($name -eq "DuoPreview.png") {
            if ($redCount -lt 100 -or $blueCount -lt 100 -or $cyanCount -lt 1000) {
                throw "Duo preview color coverage failed: red=$redCount blue=$blueCount cyan=$cyanCount"
            }
            if ($bandRedCount -lt 40 -or $bandBlueCount -lt 40) {
                throw "Duo preview player color band is missing: red=$bandRedCount blue=$bandBlueCount"
            }
        }

        Write-Output "[VALIDATION][PASS] Preview quality $name $($bitmap.Width)x$($bitmap.Height) bright=$brightCount saturated=$saturatedCount red=$redCount blue=$blueCount cyan=$cyanCount"
    } finally {
        $bitmap.Dispose()
    }
}

foreach ($imagePath in $ImagePaths) {
    Test-PreviewImage $imagePath
}
