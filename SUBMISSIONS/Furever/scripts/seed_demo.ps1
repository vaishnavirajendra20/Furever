param(
    [string]$BackendUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"

# Part 14's seed is intentionally read-only until the project has a real demo-data
# approval decision. It verifies that a clean backend exposes the integrated contract.
$contract = Invoke-RestMethod -Uri "$BackendUrl/integration/contract" -Method Get
if ($contract.flow.Count -lt 7) {
    throw "The integration contract is incomplete."
}
Write-Output "Furever integration contract is ready ($($contract.flow.Count) steps)."

