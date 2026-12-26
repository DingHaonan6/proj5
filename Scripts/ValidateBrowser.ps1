$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

Push-Location $projectRoot
try {
    Write-Output "[VALIDATION] PowerShell syntax"
    Get-ChildItem -LiteralPath (Join-Path $projectRoot "Scripts") -Filter "*.ps1" -File | ForEach-Object {
        $tokens = $null
        $parseErrors = $null
        [System.Management.Automation.Language.Parser]::ParseFile(
            $_.FullName,
            [ref]$tokens,
            [ref]$parseErrors
        ) | Out-Null
        if ($parseErrors.Count -gt 0) {
            throw "PowerShell syntax check failed: $($_.FullName)"
        }
    }

    Write-Output "[VALIDATION] JavaScript syntax"
    node --check game.js
    node --check Scripts/serve.mjs
    node --check Scripts/ValidateBrowserHeadless.mjs
    node --check Scripts/ValidateBrowserHttp.mjs

    Write-Output "[VALIDATION] Browser headless smoke"
    node Scripts/ValidateBrowserHeadless.mjs

    Write-Output "[VALIDATION] Static server HTTP smoke"
    node Scripts/ValidateBrowserHttp.mjs

    Write-Output "[VALIDATION][PASS] Browser checks"
} finally {
    Pop-Location
}
