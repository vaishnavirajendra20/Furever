<#
.SYNOPSIS
    Set up the project from a clean checkout.

.DESCRIPTION
    Builds the CA bundle, creates the Python 3.12 environment, installs PyTorch with CUDA
    and the backend dependencies, installs frontend packages, applies migrations and
    measures the GPU baseline.

    Safe to re-run.

.EXAMPLE
    .\scripts\setup.ps1
#>

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot

Write-Host "=== 1/6  Certificate bundle ===" -ForegroundColor Cyan
& (Join-Path $PSScriptRoot "setup_certs.ps1")
$caBundle = Join-Path $repo "certs\ca-bundle.pem"
$env:PIP_CERT = $caBundle
$env:SSL_CERT_FILE = $caBundle
$env:NODE_EXTRA_CA_CERTS = $caBundle

Write-Host "`n=== 2/6  Python environment ===" -ForegroundColor Cyan
$venvPython = Join-Path $repo "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    # 3.12 specifically: 3.13 outpaces parts of the CV ecosystem, and the 3.11 on this
    # machine is the sandboxed Microsoft Store build, which breaks virtualenvs.
    $py312 = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
    if (-not (Test-Path $py312)) {
        Write-Host "Python 3.12 not found at $py312" -ForegroundColor Red
        Write-Host "Install it from python.org (not the Microsoft Store)." -ForegroundColor Yellow
        exit 1
    }
    & $py312 -m venv (Join-Path $repo "backend\.venv")
}
& $venvPython -m pip install --upgrade pip --quiet
& $venvPython -m pip config set global.cert $caBundle | Out-Null

Write-Host "`n=== 3/6  PyTorch with CUDA (large download) ===" -ForegroundColor Cyan
& $venvPython -c "import torch" 2>$null
if ($LASTEXITCODE -ne 0) {
    & $venvPython -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126
} else {
    Write-Host "torch already installed - skipping" -ForegroundColor DarkGray
}

Write-Host "`n=== 4/6  Backend dependencies ===" -ForegroundColor Cyan
Push-Location (Join-Path $repo "backend")
& $venvPython -m pip install --quiet -e ".[dev]"
& "$repo\backend\.venv\Scripts\alembic.exe" upgrade head
Pop-Location

Write-Host "`n=== 5/6  Frontend dependencies ===" -ForegroundColor Cyan
Push-Location (Join-Path $repo "frontend")
npm install
Pop-Location

Write-Host "`n=== 6/6  GPU baseline ===" -ForegroundColor Cyan
& $venvPython (Join-Path $repo "backend\scripts\vram_benchmark.py")

Write-Host "`nSetup complete." -ForegroundColor Green
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    Write-Host "Ollama is not installed. Install it before Part 8:" -ForegroundColor Yellow
    Write-Host "  winget install Ollama.Ollama" -ForegroundColor DarkGray
}
Write-Host "Start the stack with: .\scripts\dev.ps1" -ForegroundColor Cyan
