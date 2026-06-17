# PowerGuard AI - Windows Test / Simulation Mode
# Run:  .\start-test.ps1
# Then open: http://localhost:8000

$env:POWERGUARD_MODE = "test"
Write-Host "Starting PowerGuard AI in TEST / SIMULATION mode (Claude API calls will be simulated)..." -ForegroundColor Yellow

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
& (Join-Path $ScriptDir "start-windows.ps1")
