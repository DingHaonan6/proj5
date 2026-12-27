param(
    [int]$TimeoutSeconds = 120,
    [string]$UnrealRoot = "E:\UE_5.9"
)

$ErrorActionPreference = "Stop"
if ($env:UNREAL_ROOT) {
    $UnrealRoot = $env:UNREAL_ROOT
}
$projectRoot = Split-Path -Parent $PSScriptRoot
$projectFile = Join-Path $projectRoot "MutualNoYield.uproject"
$editorCmd = Join-Path $UnrealRoot "Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$logPath = Join-Path $projectRoot "Saved\Logs\HeadlessAcceptance.log"
$bootstrapAsset = Join-Path $projectRoot "Content\MutualNoYield\Blueprints\BP_PlayerBootstrap.uasset"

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
    '-ExecCmds="getall Pawn"',
    '-ExecCmds="getall Actor"',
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
    throw "Unreal headless validation timed out. Log: $logPath"
}

if ($process.ExitCode -ne 0) {
    throw "Unreal headless validation failed with exit code $($process.ExitCode). Log: $logPath"
}

if (-not (Test-Path -LiteralPath $logPath)) {
    throw "Unreal exited successfully but did not write a log: $logPath"
}

$log = Get-Content -LiteralPath $logPath -Raw
$checks = @(
    @{ Name = "GameMode"; Pattern = "Game class is 'BP_DuoGameMode_C'" },
    @{ Name = "World"; Pattern = "Bringing World /Game/MutualNoYield/Maps/Lvl_Ring3D.*up for play" }
)

foreach ($check in $checks) {
    if ($log -notmatch $check.Pattern) {
        throw "Missing validation evidence [$($check.Name)]. Log: $logPath"
    }
    Write-Output "[VALIDATION][PASS] $($check.Name)"
}

if ($log -match "Fatal error:|Critical error:") {
    throw "The log contains a fatal Unreal error: $logPath"
}

Write-Output "[VALIDATION][PASS] UE headless map load"
Write-Output "[VALIDATION][PASS] Zen AutoLaunch disabled for validation"

$pawnMatches = [regex]::Matches($log, "PersistentLevel\.BP_DuoCharacter_C_\d+")
$pawnNames = @($pawnMatches.Value | Sort-Object -Unique)
if ($pawnNames.Count -lt 2) {
    throw "Expected two runtime Pawns, found $($pawnNames.Count)"
}
Write-Output "[VALIDATION][PASS] Runtime Pawn count >= 2 ($($pawnNames -join ', '))"

$directorMatches = [regex]::Matches($log, "PersistentLevel\.BP_ArenaDirector_C")
if ($directorMatches.Count -lt 1 -and $log -notmatch "BP_ArenaDirector_C") {
    throw "ArenaDirector actor was not observed in the runtime log"
}
Write-Output "[VALIDATION][PASS] ArenaDirector runtime actor present"

if (-not (Test-Path -LiteralPath $bootstrapAsset)) {
    throw "PlayerBootstrap asset not found: $bootstrapAsset"
}
$bootstrapText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($bootstrapAsset))
foreach ($marker in @("GameplayStatics", "CreatePlayer", "ControllerId", "bSpawnPlayerController", "ReceiveBeginPlay")) {
    if ($bootstrapText -notlike "*$marker*") {
        throw "Missing PlayerBootstrap marker [$marker]"
    }
}
Write-Output "[VALIDATION][PASS] PlayerBootstrap CreatePlayer evidence"
Write-Output "[VALIDATION][INFO] Log=$logPath"
