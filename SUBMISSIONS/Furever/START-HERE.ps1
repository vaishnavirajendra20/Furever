param([string]$ModelSource = '')

# Run from PowerShell: powershell -NoProfile -ExecutionPolicy Bypass -File .\START-HERE.ps1
# Installs local prerequisites/dependencies, then starts the application.
$ErrorActionPreference = 'Stop'
$repo = $PSScriptRoot

function Invoke-Native {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed (exit $LASTEXITCODE). Fix the error above and rerun START-HERE.ps1." }
}

function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Install-Prerequisite {
    param([string]$Package)
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "Windows App Installer/winget is missing. Install it, then rerun this command. Required package: $Package"
    }
    Write-Host "Installing $Package. Windows may request installation permission." -ForegroundColor Cyan
    Invoke-Native 'winget' @('install', '--id', $Package, '--exact', '--source', 'winget', '--accept-package-agreements', '--accept-source-agreements', '--disable-interactivity')
    Refresh-Path
}

function Find-Python312 {
    $candidates = @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe")
    $command = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($command) { $candidates += $command.Source }
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        $found = & $launcher.Source -3.12 -c 'import sys; print(sys.executable)' 2>$null
        if ($LASTEXITCODE -eq 0 -and $found) { $candidates += [string]$found }
    }
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) {
            & $candidate -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3,12) else 1)' 2>$null
            if ($LASTEXITCODE -eq 0) { return $candidate }
        }
    }
    return $null
}

function Test-Node {
    if (-not (Get-Command node.exe -ErrorAction SilentlyContinue)) { return $false }
    $nodeVersion = & node.exe -p process.versions.node
    if ($LASTEXITCODE -ne 0) { return $false }
    try { return ([version]([string]$nodeVersion).Trim()) -ge [version]'22.12.0' }
    catch { return $false }
}

function Find-Ollama {
    $command = Get-Command ollama.exe -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    $candidate = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
    if (Test-Path -LiteralPath $candidate) { return $candidate }
    return $null
}

function Wait-Service {
    param([string]$Url, [int]$Seconds = 90)
    $deadline = [DateTime]::UtcNow.AddSeconds($Seconds)
    while ([DateTime]::UtcNow -lt $deadline) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 3
            if ($response.StatusCode -eq 200) { return }
        } catch { }
        Start-Sleep -Seconds 1
    }
    throw "Could not reach $Url. Check the service window and rerun after resolving its error."
}

try {
    if (-not (Test-Path (Join-Path $repo 'backend\pyproject.toml'))) { throw 'Keep this file inside the extracted Furever folder.' }
    Set-Location -LiteralPath $repo
    Write-Host 'Furever setup: internet access and several large downloads may be needed.' -ForegroundColor Cyan

    Write-Progress -Activity 'Furever setup' -Status '1/7 - Prerequisites' -PercentComplete 5
    $python312 = Find-Python312
    if (-not $python312) { Install-Prerequisite 'Python.Python.3.12'; $python312 = Find-Python312 }
    if (-not $python312) { throw 'Python 3.12 could not be located after installation. Reopen PowerShell and rerun.' }
    if (-not (Test-Node)) { Install-Prerequisite 'OpenJS.NodeJS.LTS' }
    if (-not (Test-Node)) { throw 'Node 22.12 or newer could not be located. Reopen PowerShell and rerun.' }
    $ollama = Find-Ollama
    if (-not $ollama) { Install-Prerequisite 'Ollama.Ollama'; $ollama = Find-Ollama }
    if (-not $ollama) { throw 'Ollama could not be located after installation. Reopen PowerShell and rerun.' }

    Write-Progress -Activity 'Furever setup' -Status '2/7 - Python environment' -PercentComplete 15
    $python = Join-Path $repo 'backend\.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) { Invoke-Native $python312 @('-m', 'venv', (Join-Path $repo 'backend\.venv')) }
    Invoke-Native $python @('-m', 'pip', 'install', '--upgrade', 'pip')

    Write-Progress -Activity 'Furever setup' -Status '3/7 - Vision runtime (large download)' -PercentComplete 25
    & $python -c 'import torch, torchvision' 2>$null
    if ($LASTEXITCODE -ne 0) {
        $index = 'https://download.pytorch.org/whl/cpu'
        if (Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue) { $index = 'https://download.pytorch.org/whl/cu126' }
        Invoke-Native $python @('-m', 'pip', 'install', 'torch', 'torchvision', '--index-url', $index)
    }
    Invoke-Native $python @('-c', "import torch; print('CUDA available:', torch.cuda.is_available()); print('CPU inference can be slow; this PC still needs a model smoke test.')")

    Write-Progress -Activity 'Furever setup' -Status '4/7 - Backend and database' -PercentComplete 40
    Push-Location (Join-Path $repo 'backend')
    try {
        Invoke-Native $python @('-m', 'pip', 'install', '-e', '.[dev]')
        Invoke-Native $python @('-m', 'pip', 'check')
        Invoke-Native $python @('-m', 'alembic', 'upgrade', 'head')
    } finally { Pop-Location }

    Write-Progress -Activity 'Furever setup' -Status '5/7 - Website dependencies and build' -PercentComplete 55
    Push-Location (Join-Path $repo 'frontend')
    try {
        Invoke-Native 'npm.cmd' @('ci')
        Invoke-Native 'npm.cmd' @('run', 'typecheck')
        Invoke-Native 'npm.cmd' @('run', 'build')
    } finally { Pop-Location }

    Write-Progress -Activity 'Furever setup' -Status '6/7 - Local AI models (large downloads)' -PercentComplete 70
    try { $null = Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3 }
    catch { Start-Process -FilePath $ollama -ArgumentList 'serve' -WindowStyle Hidden | Out-Null }
    Wait-Service 'http://127.0.0.1:11434/api/tags'
    Invoke-Native $ollama @('pull', 'qwen2.5:3b-instruct-q4_K_M')
    Invoke-Native $ollama @('pull', 'nomic-embed-text')

    $checkpoint = Join-Path $repo 'models\breed_classifier\convnext_tiny_finetuned.pt'
    if ($ModelSource) {
        $source = (Resolve-Path -LiteralPath $ModelSource).Path
        if (Test-Path -LiteralPath $checkpoint) {
            Write-Warning 'A custom model already exists; preserving it rather than overwriting it.'
        } else {
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $checkpoint) | Out-Null
            Copy-Item -LiteralPath $source -Destination $checkpoint
        }
    }
    $missingModel = -not (Test-Path -LiteralPath $checkpoint)
    if ($missingModel) {
        Write-Warning "CUSTOM MODEL MISSING. Transfer convnext_tiny_finetuned.pt from the original PC to: $checkpoint"
        Write-Warning 'The website can start, but public photo identification and breed analysis are not ready. This custom model has no download URL in the project.'
    }

    Write-Progress -Activity 'Furever setup' -Status '7/7 - Starting services' -PercentComplete 90
    # dev.ps1 applies migrations again and opens separate backend/frontend windows.
    # It also makes their logs visible and lets the user stop either with Ctrl+C.
    & (Join-Path $repo 'scripts\dev.ps1')
    Wait-Service 'http://127.0.0.1:8000/health'
    Wait-Service 'http://127.0.0.1:5173'
    Write-Progress -Activity 'Furever setup' -Completed
    Start-Process 'http://127.0.0.1:5173'
    if ($missingModel) { Write-Host 'Website started. Custom vision checkpoint still needs transferring.' -ForegroundColor Yellow }
    else { Write-Host 'Website started. Test one photo to download/load the remaining pretrained vision components and verify inference.' -ForegroundColor Green }
    Write-Host 'Create a new account here; the source package excludes the original accounts and photos.'
    Write-Host 'Stop the backend/frontend using Ctrl+C in their windows. For later launches: .\scripts\dev.ps1'
} catch {
    Write-Progress -Activity 'Furever setup' -Completed
    Write-Host "Setup stopped: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
