# PowerGuard AI - Windows Live AI Mode (Real Claude 3.5 Sonnet calls)
# Run:  .\start-ai.ps1
# Then open: http://localhost:8000

$env:POWERGUARD_MODE = "real"
Write-Host "Starting PowerGuard AI in LIVE AI mode (using actual Claude API)..." -ForegroundColor Green

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
& (Join-Path $ScriptDir "start-windows.ps1")
