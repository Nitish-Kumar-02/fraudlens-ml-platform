$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .env)) { $p = [guid]::NewGuid().ToString('N'); Set-Content .env "DB_PASSWORD=$p" -Encoding ascii }
docker compose up -d --build
if ($LASTEXITCODE -ne 0) { throw 'Docker setup failed' }
Write-Host 'Open http://localhost:8001 after startup'
