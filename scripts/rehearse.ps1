$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$tempDb = Join-Path ([System.IO.Path]::GetTempPath()) ("furever-rehearsal-" + [guid]::NewGuid().ToString("N") + ".db")
$oldDatabaseUrl = $env:IVP_DATABASE_URL
$backendPython = Join-Path $repo "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $backendPython)) {
    $backendPython = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $backendPython) { throw "No backend Python runtime found. Run scripts\setup.ps1 or install Python." }
    Write-Host "backend/.venv was not found; using $backendPython for rehearsal." -ForegroundColor Yellow
}

try {
    $env:IVP_DATABASE_URL = "sqlite:///" + ($tempDb -replace "\\", "/")
    Push-Location (Join-Path $repo "backend")
    & $backendPython -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw "Alembic clean-install rehearsal failed." }
    Pop-Location

    Push-Location (Join-Path $repo "frontend")
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend production build failed." }
    Pop-Location
    Write-Output "Furever deployment rehearsal passed: clean migrations and frontend build."
}
finally {
    if ($null -eq $oldDatabaseUrl) { Remove-Item Env:IVP_DATABASE_URL -ErrorAction SilentlyContinue }
    else { $env:IVP_DATABASE_URL = $oldDatabaseUrl }
    if (Test-Path -LiteralPath $tempDb) { Remove-Item -LiteralPath $tempDb -Force }
}
