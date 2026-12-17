# Builds a standalone double-click-run Windows desktop executable (CodeAgent.exe)
$ErrorActionPreference = "Stop"

Write-Host "Building CodeAgent.exe with PyInstaller..." -ForegroundColor Cyan

python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name CodeAgent `
    --paths . `
    src/main.py

if ($LASTEXITCODE -ne 0) {
    Write-Error "PyInstaller build failed with exit code $LASTEXITCODE"
}

Write-Host "Build succeeded: dist\CodeAgent.exe" -ForegroundColor Green
