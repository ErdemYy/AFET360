[CmdletBinding()]
param(
    [Parameter(Mandatory, Position=0)]
    [ValidateSet('bootstrap','dev','stop','status','test','lint','typecheck','build','database-check','operations-setup','operations-smoke','verify','geospatial')]
    [string]$Action,
    [ValidateSet('all','api','web','db','worker','scheduler')]
    [string]$Service = 'all',
    [switch]$SyntheticJobs,
    [ValidateSet("Quick","Full","Integration","Security")]
    [string]$Profile = "Quick",
    [string]$OutputDirectory,
    [ValidateSet('validate','generate','verify')]
    [string]$SpatialAction = 'verify',
    [string]$BoundaryPath
)

$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
Set-Location -LiteralPath $root
$local = Join-Path $root '.local'
$envFile = Join-Path $root '.env'
$web = Join-Path $root 'apps/web'
$venv = Join-Path $root '.venv/Scripts/python.exe'
$node = Join-Path $root '.tools/node/node-v24.22.3-win-x64/node.exe'
$managedPython = Join-Path $root '.tools/python/cpython-3.12.16-windows-x86_64-none/python.exe'
$env:NEXT_TELEMETRY_DISABLED = '1'

function Run([string]$Executable, [string[]]$Arguments) {
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$([IO.Path]::GetFileName($Executable)) exited with code $LASTEXITCODE" }
}

function Compose([string[]]$Arguments) {
    $docker = (Get-Command docker.exe -ErrorAction SilentlyContinue).Source
    if (-not $docker) {
        $docker = Join-Path $env:LOCALAPPDATA 'Programs/DockerDesktop/resources/bin/docker.exe'
    }
    $endpoint = & $docker context inspect desktop-linux --format '{{.Endpoints.docker.Host}}'
    if ($LASTEXITCODE -ne 0 -or $endpoint -ne 'npipe:////./pipe/dockerDesktopLinuxEngine') {
        throw 'AFET360 requires the local Docker Desktop Linux context.'
    }
    Run $docker (@('--context','desktop-linux','compose','--project-directory',$root,'-f',(Join-Path $root 'compose.yaml')) + $Arguments)
}

function NodePath {
    if (Test-Path -LiteralPath $node) { return $node }
    $native = (Get-Command node.exe -ErrorAction Stop).Source
    if ((& $native --version) -notmatch '^v24\.') { throw 'Node.js 24 is required.' }
    return $native
}

function Pnpm([string[]]$Arguments) {
    $nativeNode = NodePath
    $env:Path = "$(Split-Path $nativeNode);$env:Path"
    $command = (Get-Command pnpm.cmd -ErrorAction Stop).Source
    $fallback = [IO.Path]::GetFullPath((Join-Path (Split-Path $command) '../../node/node_modules/pnpm/bin/pnpm.mjs'))
    if (Test-Path -LiteralPath $fallback) {
        Run $nativeNode (@($fallback) + $Arguments)
    } else {
        Run $command $Arguments
    }
}

function Initialize-Secrets {
    $secrets = Join-Path $local 'secrets'
    [void][IO.Directory]::CreateDirectory($secrets)
    foreach ($relative in @('.env','.local/secrets/db-admin','.local/secrets/db-app')) {
        & git check-ignore --no-index --quiet -- $relative
        if ($LASTEXITCODE -ne 0) { throw "Refusing to write an unignored secret path: $relative" }
    }
    $admin = Join-Path $secrets 'db-admin'
    $app = Join-Path $secrets 'db-app'
    if (Test-Path -LiteralPath $envFile) {
        if (!(Test-Path -LiteralPath $admin) -or !(Test-Path -LiteralPath $app)) {
            throw 'Existing .env has no matching database secret files.'
        }
        return
    }
    foreach ($file in @($admin, $app)) {
        if (!(Test-Path -LiteralPath $file)) {
            $random = [Security.Cryptography.RandomNumberGenerator]::Create()
            try {
                $bytes = New-Object byte[] 32
                $random.GetBytes($bytes)
                $secret = [BitConverter]::ToString($bytes).Replace('-','').ToLowerInvariant()
            } finally { $random.Dispose() }
            $stream = [IO.File]::Open($file, [IO.FileMode]::CreateNew)
            try { $encoded = [Text.Encoding]::ASCII.GetBytes($secret); $stream.Write($encoded,0,$encoded.Length) }
            finally { $stream.Dispose() }
        }
    }
    $appPassword = [IO.File]::ReadAllText($app)
    if ($appPassword -notmatch '^[0-9a-f]{64}$') { throw 'Invalid local database secret format.' }
    $config = [IO.File]::ReadAllText((Join-Path $root '.env.example'))
    $config = $config.Replace("AFET360_DATABASE_URL=`n","AFET360_DATABASE_URL=postgresql+psycopg://afet360_app:$appPassword@127.0.0.1:55432/afet360`n")
    $stream = [IO.File]::Open($envFile, [IO.FileMode]::CreateNew)
    try { $encoded = [Text.Encoding]::UTF8.GetBytes($config); $stream.Write($encoded,0,$encoded.Length) }
    finally { $stream.Dispose() }
}

function Read-Setting([string]$Name, [string]$Default) {
    $override = [Environment]::GetEnvironmentVariable($Name, 'Process')
    if ($override) { return $override }
    $entry = Get-Content -LiteralPath $envFile |
        Where-Object { $_.StartsWith("$Name=") } | Select-Object -Last 1
    if ($entry) { return ($entry -split '=',2)[1] }
    return $Default
}

function Import-WebEnvironment {
    $env:AFET360_WEB_API_BASE_URL = Read-Setting 'AFET360_WEB_API_BASE_URL' ''
}

function Owned-Process([string]$Name) {
    $record = Join-Path $local "$Name.process.json"
    if (!(Test-Path -LiteralPath $record)) { return $null }
    $data = Get-Content -LiteralPath $record -Raw | ConvertFrom-Json
    $proc = Get-Process -Id $data.pid -ErrorAction SilentlyContinue
    if ($proc -and $proc.StartTime.ToUniversalTime().Ticks.ToString() -eq $data.ticks) {
        return $proc
    }
    Remove-Item -LiteralPath $record
    return $null
}

function Start-Owned([string]$Name, [string]$Executable, [string]$Arguments, [string]$Directory, [int]$Port = 0) {
    if (Owned-Process $Name) { return }
    if ($Port -gt 0 -and (Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)) {
        throw "Port $port is already in use. No process was stopped."
    }
    $proc = Start-Process -FilePath $Executable -ArgumentList $Arguments -WorkingDirectory $Directory `
        -WindowStyle Hidden -RedirectStandardOutput (Join-Path $local "$Name.stdout.log") `
        -RedirectStandardError (Join-Path $local "$Name.stderr.log") -PassThru
    try {
        $data = @{pid=$proc.Id; ticks=$proc.StartTime.ToUniversalTime().Ticks.ToString()}
        $data | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $local "$Name.process.json") -Encoding utf8
    } catch {
        if (!$proc.HasExited) { Stop-Process -InputObject $proc }
        throw
    }
}

function Stop-Owned([string]$Name) {
    $proc = Owned-Process $Name
    if ($proc) {
        Run 'taskkill.exe' @('/PID',[string]$proc.Id,'/T','/F')
        Remove-Item -LiteralPath (Join-Path $local "$Name.process.json")
    }
}

function Start-Operational([string]$Name) {
    if (Owned-Process $Name) { return }
    if (!(Test-Path -LiteralPath (Join-Path $local 'secrets/ops-worker'))) {
        throw 'Run operations-setup after applying the reviewed migrations.'
    }
    Remove-Item -LiteralPath (Join-Path $local "$Name.stop") -ErrorAction SilentlyContinue
    $previous = $env:AFET360_SYNTHETIC_JOBS
    try {
        $env:AFET360_SYNTHETIC_JOBS = if ($SyntheticJobs) { '1' } else { '0' }
        Start-Owned $Name $venv "-B -m afet360_api.operational $Name --stop-file .local/$Name.stop --log-file .local/$Name.operations.log" $root
    } finally {
        $env:AFET360_SYNTHETIC_JOBS = $previous
    }
}

function Stop-Operational([string]$Name) {
    $proc = Owned-Process $Name
    if (!$proc) { return }
    $signalPath = Join-Path $local "$Name.stop"
    try {
        [IO.File]::WriteAllText($signalPath, 'stop')
        if (!$proc.WaitForExit(20000)) {
            Write-Warning "$Name exceeded its controlled shutdown window. Outstanding lease will expire."
            Stop-Owned $Name
        } else {
            Remove-Item -LiteralPath (Join-Path $local "$Name.process.json")
        }
    } finally {
        Remove-Item -LiteralPath $signalPath -ErrorAction SilentlyContinue
    }
}
function Wait-Http([string]$Url) {
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 4
            if ($response.StatusCode -eq 200) { return }
        } catch { Start-Sleep -Milliseconds 500 }
    }
    throw "Service did not become ready at $Url. Check ignored .local logs."
}

function Wait-Operations([string]$Url) {
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        try {
            $operations = Invoke-RestMethod -Uri $Url -TimeoutSec 3
            if ($operations.workers -eq 'AVAILABLE' -and $operations.scheduler -eq 'AVAILABLE') { return }
        } catch {
            if (!(Owned-Process 'worker') -or !(Owned-Process 'scheduler')) { break }
        }
        Start-Sleep -Milliseconds 500
    }
    throw 'Operational worker or scheduler did not publish a fresh heartbeat. Check ignored .local logs.'
}

$operationLock = $null
if ($Action -in @('bootstrap','dev','stop','operations-setup')) {
    [void][IO.Directory]::CreateDirectory($local)
    try {
        $operationLock = [IO.File]::Open((Join-Path $local 'operation.lock'),
            [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    } catch [IO.IOException] {
        throw 'Another AFET360 bootstrap, start, or stop operation is active.'
    }
}
try {
    switch ($Action) {
        'bootstrap' {
            Initialize-Secrets
            $uvCommand = Get-Command uv.exe -ErrorAction SilentlyContinue
            $uv = if ($uvCommand) { $uvCommand.Source } else {
                Join-Path $env:LOCALAPPDATA 'Microsoft/WinGet/Packages/astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe/uv.exe'
            }
            $env:UV_CACHE_DIR = Join-Path $root '.tools/uv-cache'
            $python = if (Test-Path -LiteralPath $managedPython) { $managedPython } else { '3.12' }
            Run $uv @('sync','--locked','--python',$python)
            Pnpm @('install','--frozen-lockfile')
            Compose @('config','--quiet')
        }
        'dev' {
            Initialize-Secrets
            if (($Service -in @('all','api')) -and !(Test-Path -LiteralPath $venv)) {
                throw 'Run bootstrap before starting the API.'
            }
            if ($Service -in @('all','db')) { Compose @('up','-d','--wait','--wait-timeout','90','db') }
            if ($Service -in @('all','api')) {
                $apiHost = Read-Setting 'AFET360_API_HOST' '127.0.0.1'
                $apiPort = Read-Setting 'AFET360_API_PORT' '8000'
                if ($apiHost -notin @('127.0.0.1','::1') -or $apiPort -notmatch '^\d{4,5}$' -or
                    [int]$apiPort -lt 1024 -or [int]$apiPort -gt 65535) { throw 'Invalid API endpoint settings.' }
                $urlHost = if ($apiHost -eq '::1') { '[::1]' } else { $apiHost }
                $apiUrl = "http://${urlHost}:${apiPort}"
                Start-Owned 'api' $venv '-m afet360_api' $root $apiPort
                Wait-Http "$apiUrl/health/live"
                if ($Service -eq 'all') { Wait-Http "$apiUrl/health/ready" }
            }
            if ($Service -in @('all','web')) {
                Import-WebEnvironment
                $next = Join-Path $web 'node_modules/next/dist/bin/next'
                Start-Owned 'web' (NodePath) ('"' + $next + '" dev --hostname 127.0.0.1 --port 3000') $web
                Wait-Http 'http://127.0.0.1:3000/'
            }
            foreach ($name in @('worker','scheduler')) {
                if ($Service -in @('all',$name)) { Start-Operational $name }
            }
            if ($Service -eq 'all') { Wait-Operations "$apiUrl/api/v1/operations" }
        }
        'stop' {
            foreach ($name in @('scheduler','worker')) {
                if ($Service -in @('all',$name)) { Stop-Operational $name }
            }
            if ($Service -in @('all','web')) { Stop-Owned 'web' }
            if ($Service -in @('all','api')) { Stop-Owned 'api' }
            if ($Service -in @('all','db')) { Compose @('stop','db') }
        }
        'status' {
            Compose @('ps','--all')
            foreach ($name in @('api','web','worker','scheduler')) {
                $proc = Owned-Process $name
                if ($proc) { Write-Output "$name running (PID $($proc.Id))" }
                else { Write-Output "$name stopped" }
            }
        }
        'test' {
            Run $venv @('-m','pytest')
            Pnpm @('--filter','@afet360/web','test')
        }
        'lint' {
            Run $venv @('-m','ruff','check','apps/api','tests/api','scripts/database_check.py')
            Pnpm @('--filter','@afet360/web','lint')
        }
        'typecheck' {
            Run $venv @('-m','mypy','apps/api/afet360_api')
            Pnpm @('--filter','@afet360/web','typecheck')
        }
        'build' {
            Import-WebEnvironment
            Pnpm @('--filter','@afet360/web','build')
        }
        'verify' {
            $qualityArgs = @('-B','-m','scripts.quality',$Profile)
            if ($OutputDirectory) { $qualityArgs += @('--output',$OutputDirectory) }
            & $venv @qualityArgs
            exit $LASTEXITCODE
        }
        'operations-setup' { Run $venv @('-B','-m','scripts.provision_operations') }
        'operations-smoke' { Run $venv @('-B','-m','scripts.operations_smoke') }
        'database-check' { Run $venv @((Join-Path $PSScriptRoot 'database_check.py')) }
        'geospatial' {
            if (!$BoundaryPath) { throw 'Specify the local accepted GeoJSON with -BoundaryPath.' }
            Run $venv @('-B','-m','scripts.geospatial',$SpatialAction,'--reference',$BoundaryPath)
        }
    }
} finally {
    if ($operationLock) { $operationLock.Dispose() }
}
