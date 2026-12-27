param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
$blueprintRoot = Join-Path $ProjectRoot "Content\MutualNoYield\Blueprints"
$mapPath = Join-Path $ProjectRoot "Content\MutualNoYield\Maps\Lvl_Ring3D.umap"
$directorPath = Join-Path $blueprintRoot "BP_ArenaDirector.uasset"
$hudPath = Join-Path $blueprintRoot "BP_ArenaHUD.uasset"
$characterPath = Join-Path $blueprintRoot "BP_DuoCharacter.uasset"
$sweeperPath = Join-Path $blueprintRoot "BP_RotatingSweeper.uasset"
$crouchActionPath = Join-Path $ProjectRoot "Content\MutualNoYield\Input\IA_Crouch.uasset"
$defaultInputContextPath = Join-Path $ProjectRoot "Content\Input\IMC_Default.uasset"

foreach ($path in @($directorPath, $hudPath, $characterPath, $sweeperPath, $mapPath, $crouchActionPath, $defaultInputContextPath)) {
    if (-not (Test-Path -LiteralPath $path)) { throw "Gameplay asset missing: $path" }
}

function Read-AssetText([string]$path) {
    return [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($path))
}
function Require-Marker([string]$text, [string]$marker, [string]$label) {
    if ($text -notlike "*$marker*") { throw "$label missing marker [$marker]" }
}
function Require-AnyMarker([string]$text, [string[]]$markers, [string]$label) {
    foreach ($marker in $markers) {
        if ($text -like "*$marker*") { return $marker }
    }
    throw "$label missing any marker [$($markers -join ', ')]"
}

$director = Read-AssetText $directorPath
$hud = Read-AssetText $hudPath
$character = Read-AssetText $characterPath
$sweeper = Read-AssetText $sweeperPath
$map = Read-AssetText $mapPath
$crouchAction = Read-AssetText $crouchActionPath
$defaultInputContext = Read-AssetText $defaultInputContextPath

foreach ($marker in @("P1Score", "P2Score", "RoundResult", "RoundActive", "RestartRound", "RestartPlayer", "MatchP1Score", "MatchP2Score", "CompletedRounds", "FinalWinner", "MatchState")) {
    Require-Marker $director $marker "ArenaDirector"
}
foreach ($marker in @("ReceiveTick", "DynamicEliminationInstalled", "SelectInt", "SelectString")) {
    Require-Marker $director $marker "ArenaDirector dynamic elimination graph"
}
foreach ($marker in @("RoundActive", "RoundNumber", "RestartPlayer")) {
    Require-Marker $director $marker "ArenaDirector active-round guard"
}
foreach ($marker in @("MatchCompleteLatch", "Greater_DoubleDouble", "CompletedRounds")) {
    Require-Marker $hud $marker "HUD timeout synchronization path"
}
foreach ($marker in @("FinalWinner", "MatchState", "MATCH_COMPLETE")) {
    Require-Marker $hud $marker "HUD final settlement values"
}
foreach ($marker in @("BaseSpeed", "Acceleration", "ReceiveTick", "K2_AddActorLocalRotation", "bSweep")) {
    Require-Marker $sweeper $marker "Sweeper acceleration graph"
}
foreach ($marker in @("OnComponentHit", "LaunchCharacter", "GetPlayerCharacter")) {
    Require-Marker $sweeper $marker "Sweeper push graph"
}
$null = Require-AnyMarker $sweeper @("Multiply_VectorFloat", "SelectFloat") "Sweeper push scaling graph"
foreach ($marker in @("IA_Crouch", "Crouch", "UnCrouch", "bCanCrouch", "NavAgentProps")) {
    Require-Marker $character $marker "Duo crouch input graph"
}
Require-Marker $crouchAction "IA_Crouch" "Duo crouch InputAction asset"
Require-Marker $defaultInputContext "IMC_Default" "Duo default InputMappingContext asset"
foreach ($marker in @("ArenaHub_Core", "ArenaHub_Collar_00", "ArenaHub_Collar_01", "ArenaHub_Collar_02")) {
    Require-Marker $map $marker "Center sweeper hub"
}
$null = Require-AnyMarker $director @("PrintString", "ROUND_OVER", "ROUND_RESULT") "ArenaDirector settlement path"
$null = Require-AnyMarker ($director + $character + $map) @("EliminationHeight", "FallThreshold", "DropThreshold", "KillZ", "P1Eliminated", "P2Eliminated", "Eliminated", "Elimination", "OutOfBounds", "Fell", "Dropped") "drop elimination path"
$null = Require-AnyMarker ($director + $hud) @("Winner", "RoundWinner", "P1Won", "P2Won", "ROUND_OVER", "ROUND_RESULT", "RoundResult") "winner/result path"
$null = Require-AnyMarker ($hud + $director) @("P1Score", "P2Score", "Score", "SetScore", "AddScore") "live score path"
$null = Require-AnyMarker $hud @("RoundResult", "Winner", "ROUND_OVER", "ROUND_RESULT", "Eliminated", "TIMEOUT") "HUD settlement display"

foreach ($marker in @("ArenaDirector", "BP_ArenaDirector")) {
    Require-Marker $map $marker "Ring map"
}
Require-Marker $map "KillZ" "Ring map drop boundary"

Write-Output "[GAMEPLAY][PASS] score variables and live score path"
Write-Output "[GAMEPLAY][PASS] drop elimination marker present"
Write-Output "[GAMEPLAY][PASS] winner/result and restart path present"
Write-Output "[GAMEPLAY][PASS] cross-round cumulative score and final settlement path present"
Write-Output "[GAMEPLAY][PASS] HUD settlement display marker present"
Write-Output "[GAMEPLAY][PASS] sweeper acceleration graph present"
Write-Output "[GAMEPLAY][PASS] sweeper collision push graph present"
Write-Output "[GAMEPLAY][PASS] duo crouch action and CharacterMovement capability present"
Write-Output "[GAMEPLAY][PASS] center sweeper hub present"
Write-Output "[GAMEPLAY][PASS] ArenaDirector placed in Lvl_Ring3D"
Write-Output "[GAMEPLAY][PASS] WorldSettings KillZ drop boundary present"
