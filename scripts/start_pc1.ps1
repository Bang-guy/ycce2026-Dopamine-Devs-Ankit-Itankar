param(
    [switch]$Rebuild,
    [switch]$WithStructural,
    [int]$Port = 8000,
    [int]$StructuralPort = 8002
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

if ($Rebuild -or -not (Test-Path "frontend\dist\index.html")) {
    Write-Host "Building frontend PWA bundle..." -ForegroundColor Cyan
    Push-Location frontend
    npm run build
    Pop-Location
}

$structuralProc = $null
if ($WithStructural) {
    $env:PC3_MODE = "remote"
    $env:PC3_BASE_URL = "http://127.0.0.1:$StructuralPort"
    Write-Host "Starting Structural Intelligence Engine on 0.0.0.0:$StructuralPort..." -ForegroundColor Yellow
    $structuralProc = Start-Process -FilePath ".\venv\Scripts\python.exe" `
        -ArgumentList "-m uvicorn engines.structural.api:app --host 0.0.0.0 --port $StructuralPort" `
        -PassThru -NoNewWindow
}

try {
    Write-Host "Starting SUB-SURFACE PC 1 Central Rescue OS on 0.0.0.0:$Port (Offline LAN mode)..." -ForegroundColor Green
    & ".\venv\Scripts\python.exe" -m uvicorn backend.main:app --host 0.0.0.0 --port $Port
} finally {
    if ($structuralProc -and -not $structuralProc.HasExited) {
        Stop-Process -Id $structuralProc.Id -Force -ErrorAction SilentlyContinue
    }
}
