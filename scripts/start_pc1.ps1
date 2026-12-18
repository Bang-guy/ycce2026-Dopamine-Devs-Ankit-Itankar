param(
    [switch]$Rebuild,
    [int]$Port = 8000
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

Write-Host "Starting SUB-SURFACE PC 1 Central Rescue OS on 0.0.0.0:$Port (Offline LAN mode)..." -ForegroundColor Green
& ".\venv\Scripts\python.exe" -m uvicorn backend.main:app --host 0.0.0.0 --port $Port
