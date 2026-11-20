$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Net.Http
$repo=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$worker=Join-Path $PSScriptRoot 'worker.ps1'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($worker,[ref]$tokens,[ref]$errors)
if($errors.Count){throw ($errors|Out-String)}
foreach($f in $ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){Invoke-Expression $f.Extent.Text}
$root=Join-Path $repo "tmp\judge test O'Connor"
$logs=Join-Path $root 'logs';New-Item -ItemType Directory -Force -Path $logs | Out-Null
$logPath=Join-Path $logs 'test.log'
$python=Join-Path $repo 'backend\.venv\Scripts\python.exe'
$boot=Join-Path $root 'startup smoke'
$bootTools=Join-Path $boot 'tools';New-Item -ItemType Directory -Force -Path $bootTools | Out-Null
Copy-Item -LiteralPath $worker -Destination (Join-Path $bootTools 'worker.ps1') -Force
Save-Json @{package_id='startup-smoke';files=@()} (Join-Path $boot 'package-manifest.json')
$windowsPowerShell=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
Tool $windowsPowerShell @('-NoProfile','-ExecutionPolicy','Bypass','-File',(Join-Path $bootTools 'worker.ps1'),'-Action','stop') $boot
$dbAssignment=$ast.FindAll({param($n) $n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -eq '$env:IVP_DATABASE_URL'},$true)
if(@($dbAssignment).Count -ne 1){throw 'Database URL assignment was not found'}
$state=Join-Path $root '.furever'
Invoke-Expression $dbAssignment[0].Extent.Text
$expectedUrl='sqlite:///'+(Join-Path $state 'ivp.db').Replace([char]92,[char]47)
if($env:IVP_DATABASE_URL -cne $expectedUrl -or $env:IVP_DATABASE_URL.Contains('\')){throw 'Database URL conversion failed'}
Write-Output 'Full worker startup and literal Windows database path conversion passed.'
$probe=Join-Path $root 'argument_probe.py'
# Generate a test input file from a literal; application code is not modified.
$code="import sys,json; print(json.dumps(sys.argv[1:])); raise SystemExit(7 if '--fail' in sys.argv else 0)"
[IO.File]::WriteAllText($probe,$code)
$argsToTest=@('a b','a"b','C:\a b\',"O'Connor",'--flag')
$info=New-Info $python (@($probe)+$argsToTest) $root
$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
$p=New-Object Diagnostics.Process;$p.StartInfo=$info;$null=$p.Start();$result=$p.StandardOutput.ReadToEnd();$p.WaitForExit()
if($p.ExitCode -ne 0){throw 'Argument probe failed'}
$received=ConvertFrom-Json -InputObject $result
for($i=0;$i -lt $argsToTest.Count;$i++){if($received[$i] -cne $argsToTest[$i]){throw "Quoting mismatch at $i"}}
$p.Dispose()
if(Tool $python @($probe,'--fail') $root -Probe){throw 'Nonzero probe was treated as successful'}
$caught=$false;try{Tool $python @($probe,'--fail') $root}catch{$caught=$true};if(-not $caught){throw 'Native failures did not stop setup'}
$json=Join-Path $root 'empty.json';Save-Json @() $json
if(([IO.File]::ReadAllText($json) -replace '\s','') -ne '[]'){throw 'Empty process list was not preserved'}
$json=Join-Path $root 'manifest.json';Save-Json @{message="O'Connor";nested=@('one','two')} $json
if((Get-Content $json -Raw|ConvertFrom-Json).message -ne "O'Connor"){throw 'JSON round trip failed'}
Write-Output 'Worker syntax, Windows argument round-trip, failure propagation and JSON checks passed.'
$state=Join-Path $root 'state';New-Item -ItemType Directory -Force -Path $state | Out-Null
$pidFile=Join-Path $state 'processes.json';$cancelFile=Join-Path $state 'stop.request'
if(Test-Path -LiteralPath $cancelFile){Remove-Item -LiteralPath $cancelFile}
$sleeper=Join-Path $root 'sleep.py'
[IO.File]::WriteAllText($sleeper,'import time; time.sleep(120)')
$unrelated=Start-Process -FilePath $python -ArgumentList ((Quote-Argument $sleeper)) -WindowStyle Hidden -PassThru
try {
    Save-Json @() $pidFile
    Start-Owned $python @($sleeper) $root 'owned-one'
    Start-Owned $python @($sleeper) $root 'owned-two'
    $records=Get-Content -LiteralPath $pidFile -Raw | ConvertFrom-Json
    if(@($records).Count -ne 2){throw 'Multiple owned processes were not recorded'}
    $listener=New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback,0)
    $listener.Start();$testPort=$listener.LocalEndpoint.Port;$listener.Stop()
    Start-Owned $python @('-m','http.server',[string]$testPort,'--bind','127.0.0.1','--directory',$root) $root 'download-test'
    $downloaded=Join-Path $root 'downloaded.py'
    if(Test-Path -LiteralPath $downloaded){Remove-Item -LiteralPath $downloaded}
    $expected=(Get-FileHash -LiteralPath $probe -Algorithm SHA256).Hash
    Get-Download ("http://127.0.0.1:$testPort/argument_probe.py") $downloaded $expected
    if((Get-FileHash -LiteralPath $downloaded -Algorithm SHA256).Hash -ne $expected){throw 'Download integrity check failed'}
    Get-Download ("http://127.0.0.1:$testPort/argument_probe.py") $downloaded $expected
    $records=Get-Content -LiteralPath $pidFile -Raw | ConvertFrom-Json
    Stop-Owned
    foreach($record in $records){if(Get-Process -Id $record.pid -ErrorAction SilentlyContinue){throw 'Owned process was left running'}}
    $unrelated.Refresh();if($unrelated.HasExited){throw 'Stop killed an unrelated process'}
    Stop-Owned
    Write-Output 'Owned process launch, multi-process tracking, repeat Stop and unrelated-process protection passed.'
} finally {
    if(-not $unrelated.HasExited){& "$env:SystemRoot\System32\taskkill.exe" /PID $unrelated.Id /T /F | Out-Null}
    if(Test-Path -LiteralPath $pidFile){Stop-Owned}
}
