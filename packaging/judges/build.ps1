param([switch]$ReplaceExisting)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$submissions=Join-Path $repo 'SUBMISSIONS'
$target=Join-Path $submissions 'Furever'
$archive=Join-Path $submissions 'Furever-Judges-Windows.zip'
$staging=Join-Path $submissions ('.build-'+[guid]::NewGuid().ToString('N'))
$package=Join-Path $staging 'Furever'
$checkpoint=Join-Path $repo 'models\breed_classifier\convnext_tiny_finetuned.pt'
if(-not(Test-Path -LiteralPath $checkpoint)){throw 'The original trained checkpoint is missing.'}
if((Test-Path -LiteralPath $target)-and -not $ReplaceExisting){throw 'Use -ReplaceExisting to archive and replace the old submission.'}
New-Item -ItemType Directory -Force -Path $package | Out-Null

function Copy-Tree([string]$Source,[string]$Destination){
    & robocopy $Source $Destination /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP /XD __pycache__ .cache .venv node_modules dist .pytest_cache .mypy_cache .ruff_cache /XF *.pyc *.pyo *.db *.sqlite *.log .env
    if($LASTEXITCODE -ge 8){throw "Copy failed: $Source"}
}
Copy-Tree (Join-Path $repo 'backend\app') (Join-Path $package 'app\backend\app')
Copy-Tree (Join-Path $repo 'backend\alembic') (Join-Path $package 'app\backend\alembic')
Copy-Tree (Join-Path $repo 'frontend\src') (Join-Path $package 'app\frontend\src')
if(Test-Path (Join-Path $repo 'frontend\public')){Copy-Tree (Join-Path $repo 'frontend\public') (Join-Path $package 'app\frontend\public')}
Copy-Tree (Join-Path $repo 'docs') (Join-Path $package 'app\docs')
foreach($file in @('pyproject.toml','alembic.ini')){Copy-Item -LiteralPath (Join-Path $repo "backend\$file") -Destination (Join-Path $package "app\backend\$file")}
foreach($file in @('package.json','package-lock.json','tsconfig.json','tsconfig.app.json','tsconfig.node.json','vite.config.ts','index.html')){
    Copy-Item -LiteralPath (Join-Path $repo "frontend\$file") -Destination (Join-Path $package "app\frontend\$file")
}
Copy-Tree (Join-Path $repo 'shared') (Join-Path $package 'app\shared')
foreach($file in @('AGENTS.md','PROJECT_PLAN.md','PROJECT_STATE.md','MODEL_CARD.md','DATASET_CARD.md','HARDWARE_BASELINE.md','KNOWN_LIMITATIONS.md')){
    Copy-Item -LiteralPath (Join-Path $repo $file) -Destination (Join-Path $package "app\$file")
}
New-Item -ItemType Directory -Force -Path (Join-Path $package 'tools'),(Join-Path $package 'app\models\breed_classifier') | Out-Null
Copy-Item -LiteralPath $checkpoint -Destination (Join-Path $package 'app\models\breed_classifier\convnext_tiny_finetuned.pt')
foreach($file in @('worker.ps1','prepare_models.py','gateway.py','serve_backend.py','constraints.txt')){
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination (Join-Path $package "tools\$file")
}
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'READ ME FIRST.txt') -Destination (Join-Path $package 'READ ME FIRST.txt')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'CREDITS.md') -Destination (Join-Path $package 'CREDITS.md')
# A release-specific timeout avoids CPU model work being aborted after the old 15-second limit.
$client=Join-Path $package 'app\frontend\src\lib\api.ts'
$content=[IO.File]::ReadAllText($client)
$content=$content.Replace('retryable ? 10000 : 15000','retryable ? 30000 : 240000')
[IO.File]::WriteAllText($client,$content,(New-Object Text.UTF8Encoding($false)))
# Build from the copied source; reuse only the developer's compiler/dependency tools.
$frontend=Join-Path $package 'app\frontend'
# Vite resolves imports from its project root. Temporarily copy build dependencies;
# they are removed before hashing/archiving and never go to judges.
$junction=Join-Path $frontend 'node_modules'
& robocopy (Join-Path $repo 'frontend\node_modules') $junction /E /XJ /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if($LASTEXITCODE -ge 8){throw 'Copying temporary frontend build dependencies failed.'}
try{
    & (Join-Path $repo 'frontend\node_modules\.bin\tsc.cmd') --noEmit -p (Join-Path $frontend 'tsconfig.app.json')
    if($LASTEXITCODE -ne 0){throw 'Packaged frontend typecheck failed.'}
    & (Join-Path $repo 'frontend\node_modules\.bin\vite.cmd') build $frontend --outDir (Join-Path $package 'app\web')
    if($LASTEXITCODE -ne 0){throw 'Packaged frontend production build failed.'}
}finally{
    if(Test-Path -LiteralPath $junction){
        $resolved=(Resolve-Path -LiteralPath $junction).Path
        if(-not $resolved.StartsWith((Resolve-Path -LiteralPath $package).Path+'\')){throw 'Temporary dependencies escaped the package.'}
        if((Get-Item -LiteralPath $resolved).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Refusing recursive cleanup of a reparse point.'}
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
$compiler=Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if(-not(Test-Path -LiteralPath $compiler)){throw '.NET Framework compiler not found on the build PC.'}
& $compiler /nologo /target:winexe /platform:anycpu /reference:System.Windows.Forms.dll /reference:System.Drawing.dll ('/out:'+(Join-Path $package 'Setup.exe')) (Join-Path $PSScriptRoot 'Manager.cs')
if($LASTEXITCODE -ne 0){throw 'Windows setup UI compilation failed.'}
Copy-Item -LiteralPath (Join-Path $package 'Setup.exe') -Destination (Join-Path $package 'Run Furever.exe')
Copy-Item -LiteralPath (Join-Path $package 'Setup.exe') -Destination (Join-Path $package 'Stop Furever.exe')
$files=@(Get-ChildItem -LiteralPath $package -Recurse -File | ForEach-Object {
    @{path=$_.FullName.Substring($package.Length+1).Replace('\','/');sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant();bytes=$_.Length}
})
$manifest=@{package_id='furever-judges-'+(Get-Date -Format 'yyyyMMdd-HHmmss');built=(Get-Date).ToUniversalTime().ToString('o');cpu_vision=$true;files=$files}
[IO.File]::WriteAllText((Join-Path $package 'package-manifest.json'),($manifest|ConvertTo-Json -Depth 8),(New-Object Text.UTF8Encoding($false)))
# Archive exact, resolved prior outputs instead of deleting user-owned submission files.
$backup=Join-Path $repo ('tmp\submission-replaced-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $backup -Force | Out-Null
foreach($previous in @($target,(Join-Path $submissions 'Furever-source.zip'),$archive)){
    if(Test-Path -LiteralPath $previous){
        $resolved=(Resolve-Path -LiteralPath $previous).Path
        if(-not $resolved.StartsWith((Resolve-Path -LiteralPath $submissions).Path+'\')){throw 'Prior output escaped SUBMISSIONS.'}
        Move-Item -LiteralPath $resolved -Destination $backup
    }
}
Move-Item -LiteralPath $package -Destination $target
# Directory is now empty after the exact child move.
[IO.Directory]::Delete($staging)
Compress-Archive -LiteralPath $target -DestinationPath $archive -CompressionLevel Optimal
Write-Output "Built $archive"
Write-Output "Old submission recoverable at $backup"
