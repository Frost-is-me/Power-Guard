# PowerGuard AI - Windows Quick Start
# Run:  .\start-windows.ps1
# Then open: http://localhost:8000

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir  = Join-Path $ProjectRoot "powerguard-backend"
$EdgeDir     = Join-Path $ProjectRoot "raspberry-pi"
$VenvPython  = Join-Path $BackendDir "venv\Scripts\python.exe"
$VenvUvicorn = Join-Path $BackendDir "venv\Scripts\uvicorn.exe"

$BackendProc = $null
$EdgeProc    = $null

function Stop-PowerGuard {
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue
    }
    if ($EdgeProc -and -not $EdgeProc.HasExited) {
        Stop-Process -Id $EdgeProc.Id -Force -ErrorAction SilentlyContinue
    }
}

Write-Host ""
Write-Host "=== PowerGuard AI - Windows Start ===" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path $VenvPython)) {
    Write-Host "Setting up Python environment..." -ForegroundColor Yellow
    Set-Location $BackendDir
    python -m venv venv
    & (Join-Path $BackendDir "venv\Scripts\pip.exe") install -r requirements.txt -q
    & (Join-Path $BackendDir "venv\Scripts\pip.exe") install -r (Join-Path $ProjectRoot "raspberry-pi\requirements.txt") -q
}

$DistDir = Join-Path $ProjectRoot "powerguard-frontend\dist"
if (-not (Test-Path $DistDir)) {
    Write-Host "Building frontend..." -ForegroundColor Yellow
    Set-Location (Join-Path $ProjectRoot "powerguard-frontend")
    npm install --silent
    npm run build
}

Write-Host "Starting backend on http://localhost:8000 ..." -ForegroundColor Green
Set-Location $BackendDir
$BackendProc = Start-Process -PassThru -NoNewWindow -FilePath $VenvUvicorn -ArgumentList @(
    "app.main:app",
    "--host", "0.0.0.0",
    "--port", "8000"
)

Start-Sleep -Seconds 3

Write-Host "Starting simulated sensor agent..." -ForegroundColor Green
Set-Location $EdgeDir
$EdgeProc = Start-Process -PassThru -NoNewWindow -FilePath $VenvPython -ArgumentList @(
    "edge_agent.py",
    "--simulate"
)

Start-Sleep -Seconds 2

Write-Host ""
Write-Host "PowerGuard is running!" -ForegroundColor Green
Write-Host "  Dashboard:  http://localhost:8000" -ForegroundColor White
Write-Host "  API Docs:   http://localhost:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C to stop" -ForegroundColor Gray
Write-Host ""

try {
    while ($true) {
        Start-Sleep -Seconds 5
        if ($BackendProc.HasExited) {
            Write-Host "Backend stopped unexpectedly. Exit code: $($BackendProc.ExitCode)" -ForegroundColor Red
            break
        }
    }
}
finally {
    Write-Host "Stopping PowerGuard..." -ForegroundColor Yellow
    Stop-PowerGuard
}
