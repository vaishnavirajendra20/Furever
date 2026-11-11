$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$project = Join-Path $repo "launcher\FureverLauncher.csproj"
$output = Join-Path $repo "dist\Furever"
if (-not (Get-Command dotnet -ErrorAction SilentlyContinue)) { throw "The .NET 8 SDK is required to build Furever.exe." }
$dotnetHome = Join-Path $env:TEMP "Furever-dotnet-cli"
New-Item -ItemType Directory -Path $dotnetHome -Force | Out-Null
$env:DOTNET_CLI_HOME = $dotnetHome
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = "1"
Remove-Item -LiteralPath $output -Recurse -Force -ErrorAction SilentlyContinue
dotnet publish $project -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -o $output
if ($LASTEXITCODE -ne 0) { throw "Launcher publish failed." }
Write-Host "Built $output\Furever.exe" -ForegroundColor Green
