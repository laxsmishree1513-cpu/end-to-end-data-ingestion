$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not (Test-Path (Join-Path $root '.env'))) {
    Copy-Item (Join-Path $root '.env.example') (Join-Path $root '.env')
    $secret = python -c "import secrets; print(secrets.token_urlsafe(64))"
    (Get-Content (Join-Path $root '.env') -Raw).Replace('replace-with-a-random-secret-of-at-least-32-bytes', $secret) | Set-Content -Encoding ascii (Join-Path $root '.env')
    Write-Host 'Created .env with a random local JWT secret.'
}
if (-not (Test-Path (Join-Path $root 'frontend/node_modules'))) {
    Push-Location (Join-Path $root 'frontend'); npm install; Pop-Location
}
$backend = "Set-Location '$root'; python -m uvicorn backend.main:app --reload --port 8000"
$frontend = "Set-Location '$root\frontend'; npm run dev -- --host localhost"
Start-Process powershell -ArgumentList '-NoExit', '-Command', $backend -WindowStyle Hidden
Start-Process powershell -ArgumentList '-NoExit', '-Command', $frontend -WindowStyle Hidden
Write-Host 'ETL Studio starting: http://localhost:5173 (API: http://localhost:8000/docs)'
