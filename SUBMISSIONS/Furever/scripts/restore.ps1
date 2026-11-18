param(
    [Parameter(Mandatory = $true)] [string]$Snapshot,
    [string]$Database = "backend\ivp.db",
    [switch]$ConfirmRestore
)

$ErrorActionPreference = "Stop"
if (-not $ConfirmRestore) {
    throw "Restoring replaces the target database. Re-run with -ConfirmRestore after checking the snapshot."
}
& ".\backend\.venv\Scripts\python.exe" ".\backend\scripts\database_snapshot.py" restore --snapshot $Snapshot --target $Database --confirm-restore
