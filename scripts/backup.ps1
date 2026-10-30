param(
    [string]$Database = "backend\ivp.db",
    [string]$OutputDirectory = "backups"
)

$ErrorActionPreference = "Stop"
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$output = Join-Path $OutputDirectory "ivp-$stamp.db"
& ".\backend\.venv\Scripts\python.exe" ".\backend\scripts\database_snapshot.py" backup --source $Database --output $output
