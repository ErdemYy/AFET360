<#
.SYNOPSIS
    AFET360 Phase 4A Controlled 31-Package Scientific Acquisition Runner (Windows PowerShell)
.DESCRIPTION
    Runs, monitors, stops, and resumes single Phase 4A acquisition packages (pkg-01..pkg-31).
    Never auto-starts the next package. Safe to run directly in PowerShell without Antigravity.
.EXAMPLE
    .\scripts\afet360_acquire.ps1 list
    .\scripts\afet360_acquire.ps1 status
    .\scripts\afet360_acquire.ps1 run pkg-01
    .\scripts\afet360_acquire.ps1 resume pkg-01
    .\scripts\afet360_acquire.ps1 stop
    .\scripts\afet360_acquire.ps1 start-detached pkg-01
#>
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet("list", "status", "run", "resume", "stop", "start-detached")]
    [string]$Command,

    [Parameter(Mandatory = $false, Position = 1)]
    [string]$Package = "pkg-01",

    [switch]$DryRun,
    [double]$MaxWallSeconds = 0,
    [int]$MaxCdsMonths = 0
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$ScriptPath = Join-Path $RepoRoot "scripts\wildfire_packages.py"

if (-not (Test-Path $PythonExe)) {
    throw "AFET360 .venv Python bulunamadı: $PythonExe"
}

$PyArgs = @($ScriptPath, $Command, "--package", $Package)
if ($DryRun) { $PyArgs += "--dry-run" }
if ($MaxWallSeconds -gt 0) { $PyArgs += @("--max-wall-seconds", "$MaxWallSeconds") }
if ($MaxCdsMonths -gt 0) { $PyArgs += @("--max-cds-months", "$MaxCdsMonths") }

Push-Location $RepoRoot
try {
    & $PythonExe @PyArgs
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
