
$ErrorActionPreference = "Stop"

$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

$EnvFile = Join-Path $ProjectRoot ".env.prod"
$ComposeFile = Join-Path $ProjectRoot "docker-compose.prod.yml"

if (-not (Test-Path $EnvFile)) {
    throw "Missing .env.prod"
}
if (-not (Test-Path $ComposeFile)) {
    throw "Missing docker-compose.prod.yml"
}

Write-Host "`n=== Validating production Compose configuration ===" -ForegroundColor Cyan
docker compose --env-file $EnvFile -f $ComposeFile config -q
if ($LASTEXITCODE -ne 0) { throw "Production Compose validation failed." }

Write-Host "`n=== Rebuilding and redeploying production ===" -ForegroundColor Cyan
docker compose --env-file $EnvFile -f $ComposeFile up -d --build --force-recreate
if ($LASTEXITCODE -ne 0) { throw "Production redeploy failed." }

Write-Host "`n=== Production container status ===" -ForegroundColor Cyan
docker compose --env-file $EnvFile -f $ComposeFile ps

Write-Host "`nProduction redeploy complete." -ForegroundColor Green
Write-Host "Frontend: http://localhost:8081"
