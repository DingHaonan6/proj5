param(
    [ValidateSet("status", "serve", "browser", "ue", "check")]
    [string]$Task = "status",
    [int]$TimeoutSeconds = 120
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$browserValidator = Join-Path $PSScriptRoot "ValidateBrowser.ps1"
$unrealValidator = Join-Path $PSScriptRoot "ValidateUnrealHeadless.ps1"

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
