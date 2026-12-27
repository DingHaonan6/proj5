param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
$blueprintRoot = Join-Path $ProjectRoot "Content\MutualNoYield\Blueprints"
$mapPath = Join-Path $ProjectRoot "Content\MutualNoYield\Maps\Lvl_Ring3D.umap"
$directorPath = Join-Path $blueprintRoot "BP_ArenaDirector.uasset"
$hudPath = Join-Path $blueprintRoot "BP_ArenaHUD.uasset"
$characterPath = Join-Path $blueprintRoot "BP_DuoCharacter.uasset"

foreach ($path in @($directorPath, $hudPath, $characterPath, $mapPath)) {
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
$map = Read-AssetText $mapPath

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
Write-Output "[GAMEPLAY][PASS] ArenaDirector placed in Lvl_Ring3D"
Write-Output "[GAMEPLAY][PASS] WorldSettings KillZ drop boundary present"
