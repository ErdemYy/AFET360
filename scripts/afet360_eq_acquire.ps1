<#
.SYNOPSIS
    AFET360 EQ-2 manual, budgeted, resumable historical earthquake acquisition runner.
.DESCRIPTION
    Runs strictly inside the isolated earthquake worktree without touching wildfire
    acquisition or enabling any background scheduler.
#>
param(
    [ValidateSet("usgs", "emsc", "isc")]
    [string]$Provider = "usgs",
    [string]$Aoi = "eq-aoi-aegean-v1",
    [int]$StartYear = 2000,
    [int]$EndYear = 2026,
    [double]$MinMag = 3.5,
    [int]$ChunkYears = 2,
    [ValidateSet("default", "isc_text", "isc_quakeml")]
    [string]$ProductMode = "default",
    [string]$Cutoff = "2026-11-27T16:00:00Z",
    [string]$Snapshot = "eq2-aegean-v1",
    [switch]$DryRun,
    [switch]$Status
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Python = if (Test-Path "$RepoRoot\.venv\Scripts\python.exe") {
    "$RepoRoot\.venv\Scripts\python.exe"
} else {
    "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe"
}

$env:PYTHONPATH = "$RepoRoot\apps\api;$RepoRoot"
$ArgsList = @(
    "$RepoRoot\scripts\earthquake_acquire.py",
    "--provider", $Provider,
    "--aoi", $Aoi,
    "--start-year", "$StartYear",
    "--end-year", "$EndYear",
    "--min-mag", "$MinMag",
    "--chunk-years", "$ChunkYears",
    "--product-mode", $ProductMode,
    "--cutoff", $Cutoff,
    "--snapshot", $Snapshot
)
if ($DryRun) { $ArgsList += "--dry-run" }
if ($Status) { $ArgsList += "--status" }

& $Python @ArgsList
exit $LASTEXITCODE
