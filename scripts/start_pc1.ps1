param(
    [switch]$Rebuild,
    [int]$Port = 8000,
    [int]$LifePort = 8001,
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

$env:PC2_MODE = "local"
$env:PC2_BASE_URL = "http://127.0.0.1:$LifePort"
$env:PC2_AUTO_START = "true"
$env:PC3_MODE = "local"
$env:PC3_BASE_URL = "http://127.0.0.1:$StructuralPort"
$env:PC3_AUTO_START = "true"

Write-Host "Starting SUB-SURFACE PC 1 Central Rescue OS on 0.0.0.0:$Port (auto-managing local Life Detection :$LifePort & Structural Engine :$StructuralPort)..." -ForegroundColor Green
& ".\venv\Scripts\python.exe" -m uvicorn backend.main:app --host 0.0.0.0 --port $Port
