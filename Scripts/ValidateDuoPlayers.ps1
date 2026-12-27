param(
    [string]$ProjectRoot = ""
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($ProjectRoot)) {
    $ProjectRoot = Split-Path -Parent $PSScriptRoot
}

$configPath = Join-Path $ProjectRoot "Config\DefaultEngine.ini"
$config = Get-Content -LiteralPath $configPath -Raw
if ($config -notmatch "GlobalDefaultGameMode=/Game/MutualNoYield/Blueprints/BP_DuoGameMode\.BP_DuoGameMode_C") {
    throw "DefaultEngine.ini is not configured for BP_DuoGameMode"
}
if ($config -notmatch "bUseSplitscreen=True") {
    throw "Split screen is disabled"
}
Write-Output "[VALIDATION][PASS] project default uses BP_DuoGameMode with split screen"

$assets = @(
    "Content\MutualNoYield\Blueprints\BP_DuoCharacter.uasset",
    "Content\MutualNoYield\Blueprints\BP_DuoPlayerController.uasset",
    "Content\MutualNoYield\Blueprints\BP_DuoGameMode.uasset",
    "Content\MutualNoYield\Blueprints\BP_PlayerBootstrap.uasset"
)
foreach ($relativePath in $assets) {
    $path = Join-Path $ProjectRoot $relativePath
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Missing duo asset $relativePath"
    }
}
Write-Output "[VALIDATION][PASS] duo character, controller, game mode and bootstrap assets exist"

$mapPath = Join-Path $ProjectRoot "Content\MutualNoYield\Maps\Lvl_Ring3D.umap"
$mapText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($mapPath))
if ($mapText -notlike "*BP_DuoGameMode*") {
    throw "Lvl_Ring3D does not reference BP_DuoGameMode"
}
Write-Output "[VALIDATION][PASS] ring map uses BP_DuoGameMode"

$gameModePath = Join-Path $ProjectRoot "Content\MutualNoYield\Blueprints\BP_DuoGameMode.uasset"
$gameModeText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($gameModePath))
if ($gameModeText -notlike "*BP_ArenaHUD*") {
    throw "BP_DuoGameMode does not reference BP_ArenaHUD"
}
Write-Output "[VALIDATION][PASS] BP_DuoGameMode references BP_ArenaHUD"
