# Import-Export Service Installer
# Windows PowerShell

$ErrorActionPreference = "Stop"
$AppName = "Import-Export Service"
$InstallPath = Join-Path $HOME "import-export-service"
$ImageName = "ghcr.io/vitaliylytvak/import-export-service:latest"
Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "   Import-Export Service Installer"
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check Docker installation
Write-Host "[1/7] Checking Docker..."
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "Docker is not installed." -ForegroundColor Red
    Write-Host "Please install Docker Desktop first."
    exit 1
}

# 2. Check Docker availability
try {
    docker info *> $null
    if ($LASTEXITCODE -ne 0) {
        throw "Docker is not running."
    }
}
catch {
    Write-Host "Docker Desktop is not running." -ForegroundColor Red
    Write-Host "Start Docker Desktop and run this installer again."
    exit 1
}
Write-Host "Docker is ready." -ForegroundColor Green

# 3. Create installation directory
Write-Host "[2/7] Creating installation directory..."
New-Item -ItemType Directory -Force -Path $InstallPath | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $InstallPath "logs") | Out-Null

# 4. Generate API key
Write-Host "[3/7] Generating API key..."
$Bytes = New-Object byte[] 32
$Rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$Rng.GetBytes($Bytes)
$Rng.Dispose()
$ApiKey = [Convert]::ToBase64String($Bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')

# 5. Create .env
Write-Host "[4/7] Creating configuration..."

$EnvContent = @"
APP_NAME=Import-Export Service
HOST=0.0.0.0
PORT=8000
API_KEY=$ApiKey
MAX_FILE_SIZE_MB=10
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
"@
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText(
    (Join-Path $InstallPath ".env"),
    $EnvContent,
    $Utf8NoBom
)

# 6. Create compose.yaml
Write-Host "[5/7] Creating Docker Compose configuration..."
$ComposeContent = @"
services:
  import-export-service:
    image: $ImageName
    container_name: import-export-service
    ports:
      - "8000:8000"
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
    restart: unless-stopped
"@
[System.IO.File]::WriteAllText(
    (Join-Path $InstallPath "compose.yaml"),
    $ComposeContent,
    $Utf8NoBom
)

# 7. Download and start container
Set-Location $InstallPath
Write-Host "[6/7] Downloading Docker image..."
docker compose pull
if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to download Docker image." -ForegroundColor Red
    exit 1
}
Write-Host "[7/7] Starting service..."
docker compose up -d
if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to start the service." -ForegroundColor Red
    exit 1
}

# Wait for service
Write-Host ""
Write-Host "Checking service availability..."
$Healthy = $false
for ($i = 1; $i -le 15; $i++) {
    try {
        $Response = Invoke-RestMethod "http://localhost:8000/health" -TimeoutSec 2
        if ($Response.status -eq "healthy") {
            $Healthy = $true
            break
        }
    }
    catch {
        Start-Sleep -Seconds 2
    }
}
Write-Host ""
if ($Healthy) {
    Write-Host "======================================" -ForegroundColor Green
    Write-Host " Installation completed successfully!"
    Write-Host "======================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Service: http://localhost:8000"
    Write-Host "API documentation: http://localhost:8000/docs"
    Write-Host "Health: http://localhost:8000/health"
    Write-Host ""
    Write-Host "Installation directory: $InstallPath"
    Write-Host ""
    Write-Host "Your API key:"
    Write-Host $ApiKey -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Save this key. You will need it for API requests."
}
else {
    Write-Host "Container started, but health check failed." -ForegroundColor Yellow
    Write-Host "Check logs with:"
    Write-Host "cd `"$InstallPath`"; docker compose logs"
}
