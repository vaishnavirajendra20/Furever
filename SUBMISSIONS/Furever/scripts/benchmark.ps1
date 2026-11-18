param(
    [string]$BackendUrl = "http://127.0.0.1:8000",
    [int]$Requests = 10
)

$ErrorActionPreference = "Stop"
$durations = @()
for ($i = 0; $i -lt $Requests; $i++) {
    $watch = [System.Diagnostics.Stopwatch]::StartNew()
    Invoke-RestMethod -Uri "$BackendUrl/health" -Method Get | Out-Null
    $watch.Stop()
    $durations += $watch.Elapsed.TotalMilliseconds
}
$sorted = $durations | Sort-Object
$p95 = $sorted[[Math]::Min($sorted.Count - 1, [Math]::Ceiling($sorted.Count * .95) - 1)]
[pscustomobject]@{
    requests = $Requests
    min_ms = [Math]::Round(($sorted | Select-Object -First 1), 2)
    max_ms = [Math]::Round(($sorted | Select-Object -Last 1), 2)
    p95_ms = [Math]::Round($p95, 2)
} | ConvertTo-Json

