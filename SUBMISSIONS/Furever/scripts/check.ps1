<#
.SYNOPSIS
    Verify the whole project. Run this to confirm a part is complete.

.DESCRIPTION
    Runs every check that must pass before moving to the next part:
      - backend test suite, including the protected invariant tests
      - lint and type checks, backend and frontend
      - the committed Evidence Packet schema is not stale
      - the frontend builds

    Exits non-zero if anything fails.

.EXAMPLE
    .\scripts\check.ps1
#>

$repo = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $repo "backend\.venv\Scripts\python.exe"
$pythonCommand = $venvPython
if (-not (Test-Path $venvPython)) {
    $pythonCommand = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $pythonCommand) {
        throw "No backend Python runtime found. Run scripts\setup.ps1 or install Python."
    }
    Write-Host "backend/.venv was not found; using $pythonCommand for this gate." -ForegroundColor Yellow
}
$failures = @()

function Invoke-Check {
    param([string]$Name, [scriptblock]$Body)

    Write-Host ""
    Write-Host "=== $Name " -NoNewline -ForegroundColor Cyan
    Write-Host ("=" * [Math]::Max(0, 60 - $Name.Length)) -ForegroundColor Cyan
    & $Body
    if ($LASTEXITCODE -ne 0) {
        $script:failures += $Name
        Write-Host "FAILED: $Name" -ForegroundColor Red
    }
}

$caBundle = Join-Path $repo "certs\ca-bundle.pem"
if (Test-Path $caBundle) { $env:SSL_CERT_FILE = $caBundle; $env:NODE_EXTRA_CA_CERTS = $caBundle }

# Fixtures are generated rather than committed - 80+ MB of incompressible noise PNGs. The
# generator is seeded, so regenerating produces byte-identical files.
if (-not (Test-Path "$repo\backend\tests\fixtures\generated\manifest.json")) {
    Write-Host "Generating test fixtures (first run)..." -ForegroundColor DarkGray
    & $pythonCommand "$repo\backend\scripts\generate_fixtures.py"
}

Invoke-Check "Backend tests" {
    # Live Ollama/OSM and GPU/model tests are separate environment checks. The release
    # gate must remain deterministic on a clean target machine without those services.
    Push-Location "$repo\backend"; & $pythonCommand -m pytest -q -m "not gpu and not network and not ollama and not real_models"; Pop-Location
}

Invoke-Check "Quality threshold calibration" {
    # Fails on a false reject, or on a warning emitted for a photo with nothing wrong.
    Push-Location "$repo\backend"; & $pythonCommand scripts\calibrate_thresholds.py; Pop-Location
}

Invoke-Check "Protected invariant tests" {
    # Called out separately so a failure here is impossible to miss. These enforce the
    # architecture's core rules - see PROJECT_STATE.md section 4.5.
    Push-Location "$repo\backend"; & $pythonCommand -m pytest -q -m "protected and not gpu and not network and not ollama and not real_models"; Pop-Location
}

Invoke-Check "Backend lint (ruff)" {
    Push-Location "$repo\backend"; & $pythonCommand -m ruff check app tests scripts; Pop-Location
}

Invoke-Check "Backend types (mypy)" {
    Push-Location "$repo\backend"; & $pythonCommand -m mypy app --ignore-missing-imports; Pop-Location
}

Invoke-Check "Evidence schema is current" {
    Push-Location "$repo\backend"; & $pythonCommand scripts\export_schema.py --check; Pop-Location
}

Invoke-Check "Frontend typecheck" {
    Push-Location "$repo\frontend"; npm run typecheck; Pop-Location
}

Invoke-Check "Frontend build" {
    Push-Location "$repo\frontend"; npm run build; Pop-Location
}

Write-Host ""
Write-Host ("=" * 66) -ForegroundColor Cyan
if ($failures.Count -eq 0) {
    Write-Host "All checks passed." -ForegroundColor Green
    exit 0
} else {
    Write-Host "Failed: $($failures -join ', ')" -ForegroundColor Red
    exit 1
}
