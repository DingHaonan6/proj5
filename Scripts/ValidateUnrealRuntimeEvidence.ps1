param(
    [int]$TimeoutSeconds = 60,
    [string]$UnrealRoot = "E:\UE_5.9"
)

$ErrorActionPreference = "Stop"
if ($env:UNREAL_ROOT) {
    $UnrealRoot = $env:UNREAL_ROOT
}

$projectRoot = Split-Path -Parent $PSScriptRoot
$projectFile = Join-Path $projectRoot "MutualNoYield.uproject"
$editorCmd = Join-Path $UnrealRoot "Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$logPath = Join-Path $projectRoot "Saved\Logs\RuntimeEvidence.log"

if (-not (Test-Path -LiteralPath $projectFile)) {
    throw "Project file not found: $projectFile"
}
if (-not (Test-Path -LiteralPath $editorCmd)) {
    throw "UnrealEditor-Cmd.exe not found: $editorCmd"
}

$arguments = @(
    $projectFile,
    "-game",
    "/Game/MutualNoYield/Maps/Lvl_Ring3D",
    "-nullrhi",
    "-unattended",
    "-nop4",
    "-nosplash",
    "-NoSound",
    "-Multiprocess",
    '-ExecCmds="getall PlayerController"',
    "-ExecCmds=quit",
    "-ini:Engine:[Zen]:AutoLaunch=false",
    "-DDC=InstalledNoZenLocalFallback",
    "-DDC-ForceMemoryCache",
    "-abslog=$logPath"
)

$process = Start-Process `
    -FilePath $editorCmd `
    -ArgumentList $arguments `
    -WorkingDirectory $projectRoot `
    -WindowStyle Hidden `
    -PassThru

$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
while (-not $process.HasExited -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
}

if (-not $process.HasExited) {
    Stop-Process -Id $process.Id -Force
    throw "Unreal runtime evidence validation timed out. Log: $logPath"
}
if ($process.ExitCode -ne 0) {
    throw "Unreal runtime evidence validation failed with exit code $($process.ExitCode). Log: $logPath"
}
if (-not (Test-Path -LiteralPath $logPath)) {
    throw "Unreal did not write a runtime evidence log: $logPath"
}

$log = Get-Content -LiteralPath $logPath -Raw
$hudCompileErrorPatterns = @(
    "BP_ArenaHUD.*LogBlueprint: Error",
    "BP_ArenaHUD.*Compiler.*Error",
    "BP_ArenaHUD.*compile.*error"
)
foreach ($pattern in $hudCompileErrorPatterns) {
    if ($log -match $pattern) {
        throw "BP_ArenaHUD has a compile error matching [$pattern]. Log: $logPath"
    }
}
Write-Output "[VALIDATION][PASS] BP_ArenaHUD has no compile error in runtime log"

$controllerMatches = [regex]::Matches($log, "\]\s*\d+\)\s+BP_DuoPlayerController_C\b")
if ($controllerMatches.Count -lt 2) {
    throw "Expected two BP_DuoPlayerController_C actors, found $($controllerMatches.Count). Log: $logPath"
}
Write-Output "[VALIDATION][PASS] PlayerController count = $($controllerMatches.Count)"

$inputMatches = [regex]::Matches($log, "Enhanced Input local player subsystem has initialized")
if ($inputMatches.Count -lt 2) {
    throw "Expected Enhanced Input initialization for both local players, found $($inputMatches.Count). Log: $logPath"
}
Write-Output "[VALIDATION][PASS] Enhanced Input initialized for $($inputMatches.Count) local players"

$contentRoot = Join-Path $projectRoot "Content"
$hudAssets = @(Get-ChildItem -LiteralPath $contentRoot -Recurse -File -ErrorAction SilentlyContinue | Where-Object {
    $_.Name -match "^(WBP_|.*HUD.*)\.uasset$"
})
if ($hudAssets.Count -eq 0) {
    throw "No HUD/WBP asset exists in the current UE slice"
}
$names = ($hudAssets | ForEach-Object { $_.FullName }) -join "; "
Write-Output "[VALIDATION][INFO] HUD/WBP assets present: $names"
$gameModeAsset = Join-Path $contentRoot "MutualNoYield\Blueprints\BP_DuoGameMode.uasset"
if (-not (Test-Path -LiteralPath $gameModeAsset)) {
    throw "Duo GameMode asset missing while validating HUD binding"
}
$gameModeText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($gameModeAsset))
if ($gameModeText -notlike "*BP_ArenaHUD*") {
    throw "BP_DuoGameMode does not reference BP_ArenaHUD"
}
Write-Output "[VALIDATION][PASS] BP_DuoGameMode references BP_ArenaHUD"
if ($log -match "BP_ArenaHUD.*compile error|compile error.*BP_ArenaHUD") {
    throw "Runtime log contains a BP_ArenaHUD compile error"
}
Write-Output "[VALIDATION][PASS] HUD binding has no runtime compile error"

Write-Output "[VALIDATION][INFO] Log=$logPath"

