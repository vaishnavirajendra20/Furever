<#
.SYNOPSIS
    Start the whole stack for local development.

.DESCRIPTION
    Launches the FastAPI backend and the Vite frontend in separate windows, and starts
    Ollama if it is installed. Each runs in its own window so you can read its logs and
    stop it with Ctrl+C independently.

.EXAMPLE
    .\scripts\dev.ps1
#>

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $repo "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "The Python environment is missing. Run scripts\setup.ps1 first." -ForegroundColor Red
    exit 1
}

# The CA bundle works around Norton's TLS interception - see docs/ARCHITECTURE.md.
$caBundle = Join-Path $repo "certs\ca-bundle.pem"
if (Test-Path $caBundle) {
    $env:SSL_CERT_FILE = $caBundle
    $env:REQUESTS_CA_BUNDLE = $caBundle
    $env:NODE_EXTRA_CA_CERTS = $caBundle
}

Write-Host "Starting the stack..." -ForegroundColor Cyan

# A pull can add a migration after the local checkout's database was created. Apply the
# tracked schema before starting the API so the first photo upload does not fail with an
# opaque 500 because the local registry tables are stale.
Write-Host "  Database    applying migrations" -ForegroundColor Cyan
Push-Location (Join-Path $repo "backend")
try {
    & $venvPython -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "Database migration failed. The backend was not started."
    }
} finally {
    Pop-Location
}
Write-Host "  Database    schema is current" -ForegroundColor Green

# --- Ollama --------------------------------------------------------------------------
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    $running = $null
    try {
        $running = Invoke-WebRequest -Uri "http://127.0.0.1:11434/api/tags" -UseBasicParsing -TimeoutSec 3
    } catch { }

    if ($running) {
        Write-Host "  Ollama      already running on :11434" -ForegroundColor Green
    } else {
        Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Minimized
        Write-Host "  Ollama      started on :11434" -ForegroundColor Green
    }
} else {
    Write-Host "  Ollama      NOT INSTALLED - the LLM parts (8-9) will not work" -ForegroundColor Yellow
    Write-Host "              Install it: winget install Ollama.Ollama" -ForegroundColor DarkGray
}

# --- Backend -------------------------------------------------------------------------
Start-Process -FilePath "powershell" -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$repo\backend'; & '$venvPython' -m uvicorn app.main:app --reload --port 8000"
)
Write-Host "  Backend     http://127.0.0.1:8000  (docs at /docs)" -ForegroundColor Green

# --- Frontend ------------------------------------------------------------------------
Start-Process -FilePath "powershell" -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$repo\frontend'; npm run dev"
)
Write-Host "  Frontend    http://localhost:5173" -ForegroundColor Green

Write-Host ""
Write-Host "Open http://localhost:5173 - the System status panel shows whether each" -ForegroundColor Cyan
Write-Host "dependency is working." -ForegroundColor Cyan
