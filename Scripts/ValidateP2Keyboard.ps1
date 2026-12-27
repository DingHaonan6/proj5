$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$context = Join-Path $root "Content\MutualNoYield\Input\IMC_P2Keyboard.uasset"
$actions = @("IA_P2_Up", "IA_P2_Down", "IA_P2_Left", "IA_P2_Right", "IA_P2_Jump", "IA_P2_Crouch")
if (-not (Test-Path -LiteralPath $context)) { throw "Missing P2 mapping context: $context" }
foreach ($action in $actions) {
  $path = Join-Path $root ("Content\MutualNoYield\Input\P2\" + $action + ".uasset")
  if (-not (Test-Path -LiteralPath $path)) { throw "Missing P2 action: $path" }
}
$contract = Join-Path $root "Scripts\P2KeyboardInputContract.txt"
if (-not (Test-Path -LiteralPath $contract)) { throw "Missing P2 input contract" }
$text = Get-Content -LiteralPath $contract -Raw
foreach ($marker in @("LocalPlayerIndex=1", "ControllerId=1", "IMC_P2Keyboard", "Up=Up", "Down=Down", "Left=Left", "Right=Right", "Jump=Enter", "Crouch=RightShift", "IMC_Default delivery")) {
  if ($text -notlike "*$marker*") { throw "P2 contract missing marker: $marker" }
}
Write-Output "[VALIDATION][PASS] P2 keyboard assets and local duo mapping contract present"
