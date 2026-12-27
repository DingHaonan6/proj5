param(
    [ValidateSet("status", "serve", "browser", "ue", "duo", "crouch", "p2_keyboard", "hud", "gameplay", "duo_capture", "polish", "material_usage", "prepare", "materials", "unlit", "geometry", "apply", "visual", "arena_visual", "apply_capture", "capture_once", "capture", "demo", "check", "director", "install_demo")]
    [string]$Task = "status",
    [int]$TimeoutSeconds = 120
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$browserValidator = Join-Path $PSScriptRoot "ValidateBrowser.ps1"
$unrealValidator = Join-Path $PSScriptRoot "ValidateUnrealHeadless.ps1"
$visualValidator = Join-Path $PSScriptRoot "ValidateVisualState.py"
$previewAlphaValidator = Join-Path $PSScriptRoot "ValidatePreviewAlpha.ps1"
$previewColorValidator = Join-Path $PSScriptRoot "ValidatePreviewColor.ps1"
$previewQualityValidator = Join-Path $PSScriptRoot "ValidatePreviewQuality.ps1"
$playableArenaValidator = Join-Path $PSScriptRoot "ValidatePlayableArena.py"
$duoValidator = Join-Path $PSScriptRoot "ValidateDuoPlayers.ps1"
$gameplayValidator = Join-Path $PSScriptRoot "ValidateGameplayRound.ps1"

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
        "-ini:Engine:[Zen]:AutoLaunch=false" "-DDC=InstalledNoZenLocalFallback" "-DDC-ForceMemoryCache" `
        "-ExecutePythonScript=$ScriptPath" "-ExecCmds=quit" `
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

        "duo" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "ConfigureDuoPlayers.py") "DevConfigureDuoPlayers.log" "[MutualNoYield][DUO] two-player assets installed"
            & $duoValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            Write-Output "[DEV][PASS] installed UE duo player assets"
            break
        }

        "crouch" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "InstallDuoCrouch.py") "DevInstallDuoCrouch.log" "[MutualNoYield][CROUCH] crouch installed"
            Write-Output "[DEV][PASS] installed UE duo crouch input"
            break
        }

        "p2_keyboard" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "InstallP2Keyboard.py") "DevInstallP2Keyboard.log" "[MutualNoYield][P2_INPUT] P2 keyboard assets installed"
            Write-Output "[DEV][PASS] installed isolated P2 keyboard assets"
            break
        }

        "hud" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "CreateArenaHUD.py") "DevCreateArenaHUD.log" "[MutualNoYield][HUD] HUD installed"
            Write-Output "[DEV][PASS] installed UE arena HUD"
            break
        }

        "gameplay" {
            & $gameplayValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            Write-Output "[DEV][PASS] gameplay round checks"
            break
        }

        "director" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "InstallArenaDirector.py") "DevInstallArenaDirector.log" "[MutualNoYield][DIRECTOR] ArenaDirector installed"
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "InstallEliminationKillZ.py") "DevInstallEliminationKillZ.log" "[MutualNoYield][ELIMINATION] KillZ and elimination state contract installed"
            & (Join-Path $PSScriptRoot "ValidateArenaDirector.ps1")
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            Write-Output "[DEV][PASS] installed arena director"
            break
        }

        "install_demo" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "InstallPlayableDemo.py") "DevInstallPlayableDemo.log" "[MutualNoYield][INSTALL] complete playable demo installed"
            Write-Output "[DEV][PASS] installed UE playable demo in one editor session"
            break
        }

        "duo_capture" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "CaptureDuoPreview.py") "DevCaptureDuoPreview.log" "[MutualNoYield][DUO_CAPTURE] exported"
            Copy-Item (Join-Path $projectRoot "Saved\DuoPreview.png") (Join-Path $projectRoot "Media\DuoPreview.png") -Force
            Write-Output "[DEV][PASS] captured UE duo character preview"
            break
        }

        "polish" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "PolishDuoCharacter.py") "DevPolishDuoCharacter.log" "[MutualNoYield][POLISH] saved polished DuoAccentShell"
            Write-Output "[DEV][PASS] polished duo character silhouette"
            break
        }

        "material_usage" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "SetSkeletalMaterialUsage.py") "DevSetSkeletalMaterialUsage.log" "[MutualNoYield][MATERIAL_USAGE] done"
            Write-Output "[DEV][PASS] enabled skeletal mesh material usage"
            break
        }

        "prepare" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "FinalizePlayableArena.py") "DevFinalizePlayableArena.log" "[MutualNoYield] Final playable arena geometry installed"
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "InstallThirdSweeper.py") "DevInstallThirdSweeper.log" "[MutualNoYield][SWEEPERS] mid sweeper installed"
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "AddArenaSignage.py") "DevAddArenaSignage.log" "[SIGNAGE] done"
            Write-Output "[DEV][PASS] prepared saved arena"
            break
        }

        "materials" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "AssignArenaMaterials.py") "DevAssignArenaMaterials.log" "[MutualNoYield][MATERIALS] preview materials assigned"
            Write-Output "[DEV][PASS] assigned preview materials"
            break
        }

        "unlit" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "CreateArenaUnlitMaterials.py") "DevCreateArenaUnlitMaterials.log" "[MutualNoYield][UNLIT] stable color materials assigned"
            Write-Output "[DEV][PASS] assigned stable color materials"
            break
        }

        "geometry" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "SetSweeperGeometry.py") "DevSetSweeperGeometry.log" "[MutualNoYield][GEOMETRY] sweepers centered and contained"
            Write-Output "[DEV][PASS] centered sweeper geometry"
            break
        }

        "apply" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "ApplyArenaVisuals.py") "DevApplyArenaVisuals.log" "[MutualNoYield][VISUALS] arena materials, lights, and backdrop saved"
            Write-Output "[DEV][PASS] applied saved arena visuals"
            break
        }

        "visual" {
            Invoke-UnrealPythonScript $visualValidator "DevValidateVisualState.log" "[MutualNoYield][VISUAL][PASS]"
            Invoke-UnrealPythonScript $playableArenaValidator "DevValidatePlayableArena.log" "[MutualNoYield][VALIDATION][PASS] platform, spawns and sweepers are inside the playable arena"
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "CaptureArenaPreview.py") "DevCaptureArenaPreviewWarmup.log" "[MutualNoYield][CAPTURE] exported"
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "CaptureArenaPreview.py") "DevCaptureArenaPreview.log" "[MutualNoYield][CAPTURE] exported"
            Copy-Item (Join-Path $projectRoot "Saved\ArenaPreview.png") (Join-Path $projectRoot "Media\ArenaPreview.png") -Force
            & $previewAlphaValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            & $previewColorValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            & $previewQualityValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            break
        }

        "arena_visual" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "ValidateArenaAndVisual.py") "DevValidateArenaAndVisual.log" "[MutualNoYield][VISUAL][PASS]"
            Write-Output "[DEV][PASS] arena geometry and visual state"
            break
        }

        "capture_once" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "CaptureArenaPreview.py") "DevCaptureArenaPreviewOnce.log" "[MutualNoYield][CAPTURE] exported"
            Copy-Item (Join-Path $projectRoot "Saved\ArenaPreview.png") (Join-Path $projectRoot "Media\ArenaPreview.png") -Force
            Write-Output "[DEV][PASS] captured one latest arena preview"
            break
        }

        "apply_capture" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "ApplyAndCapture.py") "DevApplyAndCapture.log" "[MutualNoYield][CAPTURE] exported"
            Copy-Item (Join-Path $projectRoot "Saved\ArenaPreview.png") (Join-Path $projectRoot "Media\ArenaPreview.png") -Force
            Write-Output "[DEV][PASS] applied lit visuals and captured one preview"
            break
        }

        "capture" {
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "CaptureArenaPreview.py") "DevCaptureArenaPreviewWarmup.log" "[MutualNoYield][CAPTURE] exported"
            Invoke-UnrealPythonScript (Join-Path $PSScriptRoot "CaptureArenaPreview.py") "DevCaptureArenaPreview.log" "[MutualNoYield][CAPTURE] exported"
            Copy-Item (Join-Path $projectRoot "Saved\ArenaPreview.png") (Join-Path $projectRoot "Media\ArenaPreview.png") -Force
            & $previewAlphaValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            & $previewColorValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            & $previewQualityValidator
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            break
        }

        "demo" {
            & $PSCommandPath -Task install_demo -TimeoutSeconds $TimeoutSeconds
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
            & $PSCommandPath -Task gameplay -TimeoutSeconds $TimeoutSeconds
            if ($LASTEXITCODE -ne 0) {
                exit $LASTEXITCODE
            }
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
