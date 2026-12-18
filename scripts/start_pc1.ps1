param(
    [switch]$Rebuild,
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

$env:PC3_MODE = "local"
$env:PC3_BASE_URL = "http://127.0.0.1:$StructuralPort"
$env:PC3_AUTO_START = "true"

Write-Host "Starting SUB-SURFACE PC 1 Central Rescue OS on 0.0.0.0:$Port (auto-managing local Structural Engine on 127.0.0.1:$StructuralPort)..." -ForegroundColor Green
& ".\venv\Scripts\python.exe" -m uvicorn backend.main:app --host 0.0.0.0 --port $Port
