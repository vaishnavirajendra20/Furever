$ErrorActionPreference = 'Stop'
$scriptFile = 'E:\Furever\SUBMISSIONS\Furever\START-HERE.ps1'
$tokens = $null
$errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($scriptFile, [ref]$tokens, [ref]$errors)
if ($errors.Count) { throw ($errors | Out-String) }
foreach ($f in $ast.FindAll({param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst]}, $false)) {
    Invoke-Expression $f.Extent.Text
}
if (-not (Test-Node)) { throw 'Installed Node was rejected.' }
Write-Output 'Node version check passed.'
$statusCall = $ast.FindAll({param($n) $n -is [System.Management.Automation.Language.CommandAst] -and $n.Extent.Text.StartsWith('Invoke-Native $python') -and $n.Extent.Text.Contains('CUDA available:')}, $true)
if ($statusCall.Count -ne 1) { throw 'Could not find the Python status call.' }
$python = 'E:\Furever\backend\.venv\Scripts\python.exe'
Invoke-Expression $statusCall[0].Extent.Text
Write-Output 'Python native quoting passed.'
$caughtNativeFailure = $false
try { Invoke-Native $python @('-B', '-c', 'import furever_missing_probe_123') }
catch { $caughtNativeFailure = $_.Exception.Message.Contains('exit 1') }
if (-not $caughtNativeFailure) { throw 'Native stderr incorrectly terminated before exit-code handling.' }
Write-Output 'Missing-module stderr and exit-code handling passed.'
