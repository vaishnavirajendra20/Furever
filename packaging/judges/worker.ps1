param([ValidateSet('setup','run','stop')][string]$Action = 'setup')
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Net.Http
$root = Split-Path -Parent $PSScriptRoot
$state = Join-Path $root '.furever'
$logs = Join-Path $root 'logs'
New-Item -ItemType Directory -Force -Path $state,$logs | Out-Null
$logPath = Join-Path $logs ($Action + '-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.log')
$backend = Join-Path $root 'app\backend'
$manifest = Get-Content -LiteralPath (Join-Path $root 'package-manifest.json') -Raw | ConvertFrom-Json
$env:PYTHONUTF8 = '1'
$env:PYTHONUNBUFFERED = '1'
$env:PIP_CONFIG_FILE = 'NUL'
foreach ($name in @('PIP_CERT','REQUESTS_CA_BUNDLE','SSL_CERT_FILE')) {
    Remove-Item -LiteralPath ('Env:\'+$name) -ErrorAction SilentlyContinue
}
# Compatibility first: all CV stays on CPU, so no CUDA installation or shared-VRAM tuning.
# Ollama may independently use an available GPU. No health model is activated.
$env:CUDA_VISIBLE_DEVICES = '-1'
$env:IVP_PREFER_GPU = 'false'
$env:IVP_DEPTH_ENABLED = 'false'
$env:IVP_OLLAMA_MODEL = 'qwen2.5:3b-instruct-q4_K_M'
$env:IVP_TRIAGE_LLM_MODEL = 'qwen2.5:3b-instruct-q4_K_M'
$env:IVP_EMBEDDING_MODEL = 'nomic-embed-text'
$env:IVP_OLLAMA_BASE_URL = 'http://127.0.0.1:11434'
$env:IVP_MODEL_CACHE_DIR = Join-Path $state 'model-cache'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$env:HF_HUB_DISABLE_XET = '1'
$env:HF_HUB_DOWNLOAD_TIMEOUT = '300'
$env:PYTHONPATH = $backend
$env:IVP_BREED_CHECKPOINT_PATH = Join-Path $root 'app\models\breed_classifier\convnext_tiny_finetuned.pt'
$env:IVP_DATABASE_URL = 'sqlite:///' + (Join-Path $state 'ivp.db').Replace('\','/')
$env:IVP_DATA_DIR = Join-Path $state 'uploads'
$env:IVP_REGISTRY_MEDIA_DIR = Join-Path $state 'registry_media'
$env:IVP_PRIVATE_PET_MEDIA_DIR = Join-Path $state 'private_pet_media'
$env:IVP_DOCUMENTS_DIR = Join-Path $state 'documents'
$hash = [Security.Cryptography.SHA256]::Create()
$instance = ([BitConverter]::ToString($hash.ComputeHash([Text.Encoding]::UTF8.GetBytes($root.ToLowerInvariant()))) -replace '-','').ToLowerInvariant()
$hash.Dispose()
$env:FUREVER_INSTANCE = $instance
$python = Join-Path $state 'venv\Scripts\python.exe'
$configFile = Join-Path $state 'install.json'
$readyFile = Join-Path $state 'ready.json'
$pidFile = Join-Path $state 'processes.json'
$cancelFile = Join-Path $state 'stop.request'

function Say([string]$Text) { [Console]::WriteLine($Text); Add-Content -LiteralPath $logPath -Value $Text -Encoding UTF8 }
function Stage([string]$Text) { Say "@@STEP|$Text" }
function Save-Json($Object, [string]$Path) {
    $temporary = $Path + '.tmp'
    [IO.File]::WriteAllText($temporary, (ConvertTo-Json -InputObject $Object -Depth 12), (New-Object Text.UTF8Encoding($false)))
    Move-Item -LiteralPath $temporary -Destination $Path -Force
}
function Quote-Argument([string]$Value) {
    # Windows CRT quoting, including embedded quotes and trailing backslashes.
    if ($Value -and $Value -notmatch '[\s"]') { return $Value }
    return '"' + [regex]::Replace([regex]::Replace($Value, '(\\*)"', '$1$1\"'), '(\\+)$', '$1$1') + '"'
}
function New-Info([string]$Exe, [string[]]$Items, [string]$Directory) {
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $Exe
    $info.Arguments = ($Items | ForEach-Object { Quote-Argument $_ }) -join ' '
    $info.WorkingDirectory = $Directory
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    return $info
}
function Tool([string]$Exe, [string[]]$Items, [string]$Directory = $root, [switch]$Probe) {
    $info = New-Info $Exe $Items $Directory
    $info.RedirectStandardOutput = $true; $info.RedirectStandardError = $true
    $p = New-Object Diagnostics.Process
    $p.StartInfo = $info
    try {
        $null = $p.Start()
        $outLine = $p.StandardOutput.ReadLineAsync(); $errLine = $p.StandardError.ReadLineAsync()
        while ($null -ne $outLine -or $null -ne $errLine) {
            foreach ($stream in @('out','err')) {
                $task = if ($stream -eq 'out') { $outLine } else { $errLine }
                if ($null -ne $task -and $task.IsCompleted) {
                    $line = $task.GetAwaiter().GetResult()
                    if ($null -eq $line) { if ($stream -eq 'out') { $outLine = $null } else { $errLine = $null } }
                    else {
                        if (-not $Probe) { Say $line }
                        if ($stream -eq 'out') { $outLine = $p.StandardOutput.ReadLineAsync() } else { $errLine = $p.StandardError.ReadLineAsync() }
                    }
                }
            }
            Start-Sleep -Milliseconds 60
        }
        $p.WaitForExit(); $code = $p.ExitCode
    } finally { $p.Dispose() }
    if ($Probe) { return $code -eq 0 }
    if ($code -ne 0) { throw "A preparation command failed (exit $code). See the details above. Retry Setup after resolving the reported problem." }
}
function Json-Get([string]$Url) { return Invoke-RestMethod -Uri $Url -TimeoutSec 4 -UseBasicParsing }
function Port-Open([int]$Port) {
    $client = New-Object Net.Sockets.TcpClient
    try { $task=$client.ConnectAsync('127.0.0.1',$Port); return $task.Wait(700) -and $client.Connected }
    catch { return $false } finally { $client.Dispose() }
}
function Wait-Ready([string]$Url,[string]$ExpectedInstance = '',[int]$Seconds = 120) {
    $deadline = [DateTime]::UtcNow.AddSeconds($Seconds)
    while ([DateTime]::UtcNow -lt $deadline) {
        if (Test-Path -LiteralPath $cancelFile) { throw 'Startup was cancelled by Stop Furever.' }
        try { $result=Json-Get $Url; if (-not $ExpectedInstance -or $result.instance -eq $ExpectedInstance) { return $result } } catch { }
        Start-Sleep -Seconds 1
    }
    throw "Timed out waiting for $Url. Use the logs folder for details, then retry."
}
function Get-Download([string]$Url,[string]$Destination,[string]$ExpectedHash = '') {
    if (Test-Path -LiteralPath $Destination) {
        if ($ExpectedHash -and (Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash -eq $ExpectedHash) { Say 'Reusing a verified download.'; return }
        if (-not $ExpectedHash -and (Get-Item -LiteralPath $Destination).Length -gt 0) { return }
    }
    for ($attempt=1; $attempt -le 3; $attempt++) {
        $client = New-Object Net.Http.HttpClient
        $client.Timeout = [TimeSpan]::FromMinutes(45)
        $response=$null; $inputStream=$null; $outputStream=$null
        $part = $Destination + '.part'
        try {
            Say "Downloading from $Url (attempt $attempt/3)..."
            $request = New-Object Net.Http.HttpRequestMessage([Net.Http.HttpMethod]::Get, $Url)
            $request.Headers.UserAgent.ParseAdd('FureverJudgeSetup/1.0')
            $response=$client.SendAsync($request,[Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
            $null=$response.EnsureSuccessStatusCode()
            $total=$response.Content.Headers.ContentLength
            $inputStream=$response.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
            $outputStream=[IO.File]::Open($part,[IO.FileMode]::Create,[IO.FileAccess]::Write,[IO.FileShare]::None)
            $buffer=New-Object byte[] 1048576; $count=0L; $last=[DateTime]::UtcNow
            while (($read=$inputStream.Read($buffer,0,$buffer.Length)) -gt 0) {
                $outputStream.Write($buffer,0,$read); $count+=$read
                if (([DateTime]::UtcNow-$last).TotalSeconds -ge 3) {
                    $message='Downloaded '+[math]::Round($count/1MB,1)+' MB'
                    if ($total) { $message+=' of '+[math]::Round($total/1MB,1)+' MB' }
                    Say $message; $last=[DateTime]::UtcNow
                }
            }
            $outputStream.Dispose(); $outputStream=$null
            if ($total -and $count -ne $total) { throw 'Download was incomplete.' }
            if ($ExpectedHash -and (Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash -ne $ExpectedHash) { throw 'Download checksum did not match.' }
            Move-Item -LiteralPath $part -Destination $Destination -Force
            return
        } catch { Say $_.Exception.Message; if ($attempt -eq 3) { throw }; Start-Sleep -Seconds 2 }
        finally { if ($outputStream) { $outputStream.Dispose() }; if ($inputStream) { $inputStream.Dispose() }; if ($response) { $response.Dispose() }; $client.Dispose() }
    }
}
function Check-Package {
    Stage 'Checking the extracted package and included trained model'
    foreach ($file in $manifest.files) {
        $path = Join-Path $root $file.path
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Package file missing: $($file.path). Extract the complete ZIP again." }
        if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $file.sha256) { throw "Package file is changed or damaged: $($file.path). Extract the complete ZIP again." }
    }
}
function Load-Config {
    if (-not (Test-Path -LiteralPath $configFile)) { throw 'Please double-click Setup.exe first.' }
    $script:config = Get-Content -LiteralPath $configFile -Raw | ConvertFrom-Json
    $env:IVP_AUTH_TOKEN_SECRET = $config.secret
}
function Start-Owned([string]$Exe,[string[]]$Items,[string]$Directory,[string]$Name) {
    if (Test-Path -LiteralPath $cancelFile) { throw 'Startup cancelled.' }
    $stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
    $process = Start-Process -FilePath $Exe -ArgumentList (($Items | ForEach-Object { Quote-Argument $_ }) -join ' ') -WorkingDirectory $Directory -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logs "$Name-$stamp.out.log") -RedirectStandardError (Join-Path $logs "$Name-$stamp.err.log") -PassThru
    Start-Sleep -Milliseconds 300
    if ($process.HasExited) { throw "$Name exited during startup. See $logs" }
    $records=@()
    if (Test-Path -LiteralPath $pidFile) { $records=Get-Content -LiteralPath $pidFile -Raw | ConvertFrom-Json; $records=@($records | Where-Object { $null -ne $_ }) }
    $records+=@{pid=$process.Id; started=$process.StartTime.ToUniversalTime().Ticks.ToString(); name=$Name; executable=$Exe}
    Save-Json @($records) $pidFile
    Say "Started $Name."
}
function Ensure-Ollama([string]$Exe) {
    try { $null=Json-Get 'http://127.0.0.1:11434/api/tags'; Say 'Reusing the running Ollama service.'; return } catch { }
    if (Port-Open 11434) { throw 'Port 11434 is in use by another service. Close that service before retrying.' }
    Start-Owned $Exe @('serve') $root 'ollama'
    $null=Wait-Ready 'http://127.0.0.1:11434/api/tags'
}
function Stop-Owned {
    Stage 'Stopping only processes started by this package'
    [IO.File]::WriteAllText($cancelFile,'stop')
    if (Test-Path -LiteralPath $pidFile) {
        $records=Get-Content -LiteralPath $pidFile -Raw | ConvertFrom-Json
        $records=@($records | Where-Object { $null -ne $_ })
        [array]::Reverse($records)
        foreach ($record in $records) {
            $p=Get-Process -Id $record.pid -ErrorAction SilentlyContinue
            if ($p -and $p.StartTime.ToUniversalTime().Ticks.ToString() -eq $record.started -and $p.Path -eq $record.executable) {
                Tool "$env:SystemRoot\System32\taskkill.exe" @('/PID',[string]$record.pid,'/T','/F')
                Say "Stopped $($record.name)."
            } elseif ($p) { Say 'A process ID was reused; the unrelated process was left running.' }
        }
        Save-Json @() $pidFile
    }
    Say '@@READY|Furever is stopped. A separately running Ollama service is left available.'
}

$lock=$null
try {
    if ($Action -eq 'stop') { Stop-Owned; exit 0 }
    try { $lock=[IO.File]::Open((Join-Path $state 'action.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::Write,[IO.FileShare]::None) }
    catch { throw 'Another Setup or Run operation is already working. Use its existing window.' }
    if (Test-Path -LiteralPath $cancelFile) { Remove-Item -LiteralPath $cancelFile }
    Check-Package
    if ($Action -eq 'setup') {
        $drive=New-Object IO.DriveInfo([IO.Path]::GetPathRoot($root))
        if ($drive.AvailableFreeSpace -lt 12GB) { throw 'Please free at least 12 GB on this drive for Python, packages and AI models, then retry.' }
        Stage '1/8 - Preparing Python 3.12 (no terminal steps needed)'
        $runtime=Join-Path $env:LOCALAPPDATA 'FureverJudgeRuntime'
        $downloads=Join-Path $runtime 'downloads'
        New-Item -ItemType Directory -Force -Path $runtime,$downloads | Out-Null
        if (-not (Test-Path "$env:SystemRoot\System32\vcruntime140_1.dll")) {
            Stage '1/8 - Installing the Microsoft C++ runtime (Windows may ask permission)'
            $redist=Join-Path $downloads 'vc_redist.x64.exe'
            Get-Download 'https://aka.ms/vs/17/release/vc_redist.x64.exe' $redist
            $signature=Get-AuthenticodeSignature -LiteralPath $redist
            if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Microsoft') { throw 'Microsoft runtime installer signature verification failed.' }
            $install=Start-Process -FilePath $redist -ArgumentList '/install /quiet /norestart' -Verb RunAs -Wait -PassThru
            if ($install.ExitCode -eq 3010) { throw 'Microsoft runtime installation requires a Windows restart. Restart and double-click Setup again.' }
            if ($install.ExitCode -ne 0 -and $install.ExitCode -ne 1638) { throw "Microsoft runtime installation failed (exit $($install.ExitCode))." }
        }
        $basePython=Join-Path $runtime 'Python312\python.exe'
        if (-not (Test-Path -LiteralPath $basePython)) {
            $candidate=Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
            if (Test-Path -LiteralPath $candidate) { $basePython=$candidate }
            else {
                $installer=Join-Path $downloads 'python-3.12.10-amd64.exe'
                Get-Download 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' $installer
                $signature=Get-AuthenticodeSignature -LiteralPath $installer
                if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Python Software Foundation') { throw 'The downloaded Python installer signature could not be verified.' }
                Tool $installer @('/quiet','InstallAllUsers=0','PrependPath=0','Include_test=0','Include_launcher=0','TargetDir='+(Split-Path -Parent $basePython))
            }
        }
        if (-not (Test-Path -LiteralPath $basePython)) { throw 'Python installation did not produce python.exe. See the setup log.' }
        if (Test-Path -LiteralPath $configFile) { Load-Config } else {
            $bytes=New-Object byte[] 48; $rng=[Security.Cryptography.RandomNumberGenerator]::Create(); $rng.GetBytes($bytes); $rng.Dispose()
            Save-Json @{secret=[Convert]::ToBase64String($bytes);root=$root} $configFile
            Load-Config
        }
        if ($config.root -ne $root) { throw 'This folder was moved after installation. Move it back to its original location or extract a new copy and run Setup there.' }
        if (-not (Test-Path -LiteralPath $python)) { Tool $basePython @('-m','venv',(Join-Path $state 'venv')) }
        Tool $python @('-m','pip','install','--upgrade','pip')

        Stage '2/8 - Installing the vision runtime (CPU compatibility mode)'
        Say 'Vision uses CPU to support judge PCs without CUDA setup. Photo analysis can take longer.'
        if (-not (Tool $python @((Join-Path $PSScriptRoot 'prepare_models.py'),'runtime') $backend -Probe)) {
            Tool $python @('-m','pip','install','torch==2.14.1','torchvision==0.29.1','--index-url','https://download.pytorch.org/whl/cpu')
        }
        Stage '3/8 - Installing application dependencies and database migrations'
        Tool $python @('-m','pip','install','-c',(Join-Path $PSScriptRoot 'constraints.txt'),'-e',$backend)
        Tool $python @('-m','pip','check')
        Tool $python @('-m','alembic','upgrade','head') $backend

        Stage '4/8 - Preparing Ollama automatically'
        $ollama=''
        $command=Get-Command ollama.exe -ErrorAction SilentlyContinue
        if ($command) { $ollama=$command.Source }
        $candidate=Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
        if (-not $ollama -and (Test-Path -LiteralPath $candidate)) { $ollama=$candidate }
        if (-not $ollama) {
            $ollama=Join-Path $runtime 'ollama\ollama.exe'
            if (-not (Test-Path -LiteralPath $ollama)) {
                $release=Json-Get 'https://api.github.com/repos/ollama/ollama/releases/latest'
                $asset=$release.assets | Where-Object name -eq 'ollama-windows-amd64.zip' | Select-Object -First 1
                if (-not $asset) { throw 'The official Ollama Windows archive was not listed. Please retry Setup later.' }
                $archive=Join-Path $downloads ('ollama-'+$release.tag_name+'.zip')
                $digest=''; if ($asset.PSObject.Properties.Name -contains 'digest' -and $asset.digest -like 'sha256:*') { $digest=$asset.digest.Substring(7) }
                Get-Download $asset.browser_download_url $archive $digest
                Stage '4/8 - Extracting the Ollama runtime (this can take a while)'
                Expand-Archive -LiteralPath $archive -DestinationPath (Split-Path -Parent $ollama) -Force
            }
        }
        if (-not (Test-Path -LiteralPath $ollama)) { throw 'Ollama extraction did not produce ollama.exe.' }
        $config | Add-Member -MemberType NoteProperty -Name ollama -Value $ollama -Force
        Save-Json $config $configFile
        Ensure-Ollama $ollama

        Stage '5/8 - Downloading both assistant models'
        $models=(Json-Get 'http://127.0.0.1:11434/api/tags').models.name
        foreach ($name in @('qwen2.5:3b-instruct-q4_K_M','nomic-embed-text')) {
            if (-not ($models -contains $name -or $models -contains ($name+':latest'))) { Tool $ollama @('pull',$name) }
            else { Say "Model already installed: $name" }
        }
        Stage '6/8 - Downloading and testing all enabled vision/OCR models'
        $modelState=Join-Path $state 'models-ready.json'
        if (-not (Tool $python @((Join-Path $PSScriptRoot 'prepare_models.py'),'validate','--state',$modelState) $backend -Probe)) {
            Tool $python @((Join-Path $PSScriptRoot 'prepare_models.py'),'prepare','--state',$modelState) $backend
        } else { Say 'Previously prepared model files were verified.' }

        Stage '7/8 - Testing assistant generation and embeddings'
        Tool $python @((Join-Path $PSScriptRoot 'prepare_models.py'),'ollama') $backend
        Stage '8/8 - Recording successful preparation'
        Save-Json @{package_id=$manifest.package_id;root=$root;finished=[DateTime]::UtcNow.ToString('o')} $readyFile
        Say '@@READY|Setup finished. Close this window and double-click Run Furever.exe.'
    } else {
        Load-Config
        if (-not (Test-Path -LiteralPath $readyFile)) { throw 'Setup has not finished successfully. Double-click Setup.exe first.' }
        $ready=Get-Content -LiteralPath $readyFile -Raw | ConvertFrom-Json
        if ($ready.package_id -ne $manifest.package_id -or $ready.root -ne $root) { throw 'The package was updated or moved. Please run Setup again in this folder.' }
        Ensure-Ollama $config.ollama
        Stage 'Starting the backend'
        if (Port-Open 8000) {
            $probe=Json-Get 'http://127.0.0.1:8000/__furever_instance'
            if ($probe.instance -ne $instance) { throw 'Port 8000 belongs to another app or Furever copy. Stop that copy before running this one.' }
        } else { Start-Owned $python @((Join-Path $PSScriptRoot 'serve_backend.py')) $backend 'backend' }
        $null=Wait-Ready 'http://127.0.0.1:8000/__furever_instance' $instance
        $health=Json-Get 'http://127.0.0.1:8000/health'
        if (-not $health.database.ok) { throw 'The backend could not open its database. See the backend log.' }
        Stage 'Starting the prepared website'
        if (Port-Open 5173) {
            $probe=Json-Get 'http://127.0.0.1:5173/__furever_instance'
            if ($probe.instance -ne $instance) { throw 'Port 5173 belongs to another app or Furever copy. Stop that copy first.' }
        } else { Start-Owned $python @((Join-Path $PSScriptRoot 'gateway.py'),'--web',(Join-Path $root 'app\web'),'--instance',$instance) $root 'website' }
        $null=Wait-Ready 'http://127.0.0.1:5173/__furever_instance' $instance
        Say '@@READY|Furever is running. Your browser is opening. Use Stop Furever.exe when finished.'
        Start-Process 'http://127.0.0.1:5173'
    }
    exit 0
} catch {
    Say ('ERROR: '+$_.Exception.Message)
    Say ('Details: '+$_.ScriptStackTrace)
    Say ('Log saved at '+$logPath)
    exit 1
} finally { if ($lock) { $lock.Dispose() } }
