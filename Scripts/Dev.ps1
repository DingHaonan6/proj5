param(
    [ValidateSet("status", "serve", "browser", "ue", "visual", "demo", "check")]
    [string]$Task = "status",
    [int]$TimeoutSeconds = 120
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$browserValidator = Join-Path $PSScriptRoot "ValidateBrowser.ps1"
$unrealValidator = Join-Path $PSScriptRoot "ValidateUnrealHeadless.ps1"
$visualValidator = Join-Path $PSScriptRoot "ValidateVisualState.py"
$previewAlphaValidator = Join-Path $PSScriptRoot "ValidatePreviewAlpha.ps1"

function Invoke-UnrealPythonScript {
    param([string]$ScriptPath, [string]$LogName, [string]$SuccessMarker)
    if ($env:UNREAL_ROOT) {
        $editor = Join-Path $env:UNREAL_ROOT "Engine\Binaries\Win64\UnrealEditor.exe"
    } else {
        $editor = "E:\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
    }
    if (-not (Test-Path -LiteralPath $editor)) {
        throw "UnrealEditor.exe not found: $editor"
    }
    $logPath = Join-Path $projectRoot ("Saved\Logs\" + $LogName)
    Remove-Item -LiteralPath $logPath -Force -ErrorAction SilentlyContinue
    & $editor (Join-Path $projectRoot "MutualNoYield.uproject") `
        "-unattended" "-nop4" "-nosplash" "-NoSound" "-Multiprocess" `
        "-ini:Engine:[Zen]:AutoLaunch=false" "-DDC=InstalledNoZenLocalFallback" `
        "-DDC-ForceMemoryCache" "-ExecutePythonScript=$ScriptPath" "-ExecCmds=quit" `
        "-abslog=$logPath"
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-Path -LiteralPath $logPath) {
            $log = Get-Content -LiteralPath $logPath -Raw -ErrorAction SilentlyContinue
            if ($log.Contains($SuccessMarker)) {
                return
            }
            if ($log -like "*LogEditorPythonExecuter: Error: Python script executed with errors*") {
                throw "Unreal Python script failed: $ScriptPath"
            }
        }
        Start-Sleep -Seconds 1
    }
    throw "Unreal Python script timed out without success marker: $ScriptPath"
}

Push-Location $projectRoot
try {
    switch ($Task) {
        "status" {
            Write-Output "[DEV] branch"
            git branch --show-current
            Write-Output "[DEV] worktree"
            git status --short
            Write-Output "[DEV] latest commit"
            git log -1 --oneline
            break
        }

        "serve" {
            Write-Output "[DEV] browser server http://localhost:5173"
            node (Join-Path $PSScriptRoot "serve.mjs")
            break
        }

        "browser" {
            & $browserValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            break
        }

        "ue" {
            & $unrealValidator -TimeoutSeconds $TimeoutSeconds
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            break
        }

        "visual" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "ApplyArenaVisuals.py") "DevApplyArenaVisuals.log" "[MutualNoYield][VISUALS] arena materials, lights, and backdrop saved"
            Invoke-UnrealPythonScript $visualValidator "DevValidateVisualState.log" "[MutualNoYield][VISUAL][PASS]"
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "CaptureArenaPreview.py") "DevCaptureArenaPreview.log" "[MutualNoYield][CAPTURE] exported"
            Copy-Item (Join-Path $projectRoot "Saved\ArenaPreview.png") (Join-Path $projectRoot "Media\ArenaPreview.png") -Force
            & $previewAlphaValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            break
        }

        "demo" {
            & $PSCommandPath -Task visual -TimeoutSeconds $TimeoutSeconds
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            & $PSCommandPath -Task browser -TimeoutSeconds $TimeoutSeconds
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            & $PSCommandPath -Task ue -TimeoutSeconds $TimeoutSeconds
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            Write-Output "[DEV][PASS] complete demo checks"
            break
        }

        "check" {
            & $browserValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }

            if ($env:UNREAL_ROOT) {
                $editorCmd = Join-Path $env:UNREAL_ROOT "Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
            } else {
                $editorCmd = "E:\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
            }

            if (Test-Path -LiteralPath $editorCmd) {
                & $unrealValidator -TimeoutSeconds $TimeoutSeconds
                if ($LASTEXITCODE -ne 0) {
                    exit $LASTEXITCODE
                }
            } else {
                Write-Warning "UE5.9 not found. Browser checks passed, UE checks skipped."
            }
            break
        }
    }
} finally {
    Pop-Location
}
