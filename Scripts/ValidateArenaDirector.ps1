param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot)
)
$ErrorActionPreference = "Stop"
$assetPath = Join-Path $ProjectRoot "Content\MutualNoYield\Blueprints\BP_ArenaDirector.uasset"
$mapPath = Join-Path $ProjectRoot "Content\MutualNoYield\Maps\Lvl_Ring3D.umap"
if (-not (Test-Path -LiteralPath $assetPath)) { throw "ArenaDirector asset missing: $assetPath" }
if (-not (Test-Path -LiteralPath $mapPath)) { throw "Ring map missing: $mapPath" }
$assetText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($assetPath))
$mapText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($mapPath))
foreach ($marker in @(
    "RoundState", "RoundTimeRemaining", "P1Score", "P2Score", "RoundActive",
    "RoundNumber", "RoundResult", "CountdownDuration", "RoundDuration",
    "K2Node_VariableSet", "KismetSystemLibrary", "Delay", "ReceiveBeginPlay",
    "ROUND_COUNTDOWN", "ROUND_ACTIVE", "ROUND_OVER_TIMEOUT", "ROUND_OVER_ELIMINATION", "P1Eliminated", "P2Eliminated", "EliminationHeight", "EliminationWinner", "EliminationReason", "DynamicEliminationInstalled", "ReceiveTick", "SelectInt", "SelectString", "RestartRound", "RestartPlayer", "MatchP1Score", "MatchP2Score", "CompletedRounds", "FinalWinner", "MatchState"
)) {
    if ($assetText -notlike "*$marker*") { throw "ArenaDirector missing marker [$marker]" }
}
foreach ($marker in @("ArenaDirector", "BP_ArenaDirector")) {
    if ($mapText -notlike "*$marker*") { throw "Ring map missing director marker [$marker]" }
}
Write-Output "[DIRECTOR][PASS] public round state vars"
Write-Output "[DIRECTOR][PASS] set-variable + delay chain"
Write-Output "[DIRECTOR][PASS] ArenaDirector placed in Lvl_Ring3D"
