<#
.SYNOPSIS
Isolated persistent local PostGIS verification for AFET360 Flood FL-1.

.DESCRIPTION
Creates a dedicated isolated Docker volume (`afet360_fl1_verify_pgdata`) and container
(`afet360_fl1_postgis_verify` on 127.0.0.1:55439) without touching `afet360_eq_runtime_pgdata`
or any other AFET360 volume. Runs full Alembic migrations, double-run idempotent ingestion of
all real FL-1 datasets, live PostGIS API/GeoJSON/MVT integration tests, container restart,
and post-restart persistence verification.
#>

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Py = if (Test-Path "$RepoRoot\.venv\Scripts\python.exe") {
    "$RepoRoot\.venv\Scripts\python.exe"
} else {
    "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe"
}

$Container = "afet360_fl1_postgis_verify"
$Volume = "afet360_fl1_verify_pgdata"
$Port = 55439
$DbName = "afet360_fl1_verify"
$AdminPass = [guid]::NewGuid().ToString("N")
$AppPass = [guid]::NewGuid().ToString("N")
$Image = "postgis/postgis:17-3.6@sha256:1ac10b2551ba84ae05db8e7da477afcd0a3fede99bcb7705da2ee157390cb095"

docker info --format "{{.ServerVersion}}" | Out-Null

Write-Host "[1/6] Creating isolated persistent volume $Volume and container $Container..."
docker volume create $Volume | Out-Null
docker rm -f $Container 2>$null | Out-Null
docker run -d --name $Container `
    -e POSTGRES_DB=$DbName `
    -e POSTGRES_USER=afet360_admin `
    -e POSTGRES_PASSWORD=$AdminPass `
    -e TZ=UTC `
    -p "127.0.0.1:${Port}:5432" `
    -v "${Volume}:/var/lib/postgresql/data" `
    $Image | Out-Null

for ($i = 0; $i -lt 30; $i++) {
    docker exec $Container pg_isready -U afet360_admin -d $DbName 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Seconds 2
}

Write-Host "[2/6] Provisioning least-privilege afet360_app role..."
docker exec $Container psql -U afet360_admin -d $DbName -v ON_ERROR_STOP=1 -c "DO `$`$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='afet360_app') THEN CREATE ROLE afet360_app LOGIN PASSWORD '$AppPass' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION; END IF; END `$`$;" | Out-Null

$AdminUrl = "postgresql+psycopg://afet360_admin:${AdminPass}@127.0.0.1:${Port}/${DbName}"
$AppUrl = "postgresql+psycopg://afet360_app:${AppPass}@127.0.0.1:${Port}/${DbName}"

Write-Host "[3/6] Running Alembic migrations to fl_0002_flood_geography_enrichment..."
Push-Location $RepoRoot
$env:AFET360_ADMIN_DATABASE_URL = $AdminUrl
$env:DATABASE_URL = $AdminUrl
$env:PYTHONPATH = "$RepoRoot\apps\api"
& $Py scripts\science_db.py upgrade

Write-Host "[4/6] Running idempotent FL-1 ingestion (Run 1 + Run 2)..."
& $Py scripts\flood_fl1_ingest.py --database-url $AdminUrl --run-id fl1-local-verify-1
& $Py scripts\flood_fl1_ingest.py --database-url $AdminUrl --run-id fl1-local-verify-2

Write-Host "[5/6] Running live PostGIS + GeoJSON + MVT integration tests..."
$env:AFET360_FL1_TEST_DATABASE_URL = $AppUrl
& $Py -m pytest tests\flood\test_fl1_postgis_integration.py -v

Write-Host "[6/6] Restarting container and verifying persistence..."
docker restart $Container | Out-Null
for ($i = 0; $i -lt 30; $i++) {
    docker exec $Container pg_isready -U afet360_admin -d $DbName 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Seconds 2
}
& $Py -m pytest tests\flood\test_fl1_postgis_integration.py -v
Pop-Location
Write-Host "PASS: Isolated local persistent PostGIS + restart verification succeeded."
