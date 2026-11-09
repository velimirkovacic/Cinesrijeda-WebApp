$ErrorActionPreference = "Stop"

$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

$EnvFile = Join-Path $ProjectRoot ".env.dev"
$ComposeFile = Join-Path $ProjectRoot "docker-compose.dev.yml"

if (-not (Test-Path $EnvFile)) {
    throw "Missing .env.dev"
}
if (-not (Test-Path $ComposeFile)) {
    throw "Missing docker-compose.dev.yml"
}

Write-Host "`n=== Validating dev Compose configuration ===" -ForegroundColor Cyan
docker compose --env-file $EnvFile -f $ComposeFile config -q
if ($LASTEXITCODE -ne 0) { throw "Dev Compose validation failed." }

Write-Host "`n=== Rebuilding and redeploying dev ===" -ForegroundColor Cyan
docker compose --env-file $EnvFile -f $ComposeFile up -d --build
if ($LASTEXITCODE -ne 0) { throw "Dev redeploy failed." }

Write-Host "`n=== Running Django migrations ===" -ForegroundColor Cyan
docker compose --env-file $EnvFile -f $ComposeFile exec backend python manage.py migrate
if ($LASTEXITCODE -ne 0) { throw "Django migrations failed." }

Write-Host "`n=== Restarting frontend ===" -ForegroundColor Cyan
docker compose --env-file $EnvFile -f $ComposeFile restart frontend
if ($LASTEXITCODE -ne 0) { throw "Frontend restart failed." }

Write-Host "`n=== Dev container status ===" -ForegroundColor Cyan
docker compose --env-file $EnvFile -f $ComposeFile ps

Write-Host "`nDev redeploy complete." -ForegroundColor Green
Write-Host "Frontend: http://localhost:5173"