#requires -Version 5.1
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Logs = Join-Path $Root "logs"
$Backend = Join-Path $Root "backend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"
$Processes = @()

function Write-Info([string]$Message) {
    Write-Host "[Face Attendance] $Message" -ForegroundColor Cyan
}

function Stop-StartedProcesses {
    foreach ($Process in $Processes) {
        if ($null -ne $Process -and -not $Process.HasExited) {
            & taskkill.exe /PID $Process.Id /T /F 2>$null | Out-Null
        }
    }
}

function Start-LoggedProcess {
    param(
        [string]$Name,
        [string]$FilePath,
        [string]$Arguments,
        [string]$WorkingDirectory
    )

    $StdOut = Join-Path $Logs "$Name.log"
    $StdErr = Join-Path $Logs "$Name-error.log"
    Remove-Item $StdOut, $StdErr -Force -ErrorAction SilentlyContinue

    $Process = Start-Process -FilePath $FilePath -ArgumentList $Arguments -WorkingDirectory $WorkingDirectory -PassThru -RedirectStandardOutput $StdOut -RedirectStandardError $StdErr
    $script:Processes += $Process
    Write-Info "Started $Name (PID $($Process.Id))."
    return $Process
}

function Wait-Http {
    param(
        [string]$Name,
        [string]$Url,
        [System.Diagnostics.Process]$Process
    )

    for ($Attempt = 1; $Attempt -le 60; $Attempt++) {
        if ($Process.HasExited) {
            Write-Host "$Name exited unexpectedly." -ForegroundColor Red
            Get-Content (Join-Path $Logs "$Name.log") -Tail 60 -ErrorAction SilentlyContinue
            Get-Content (Join-Path $Logs "$Name-error.log") -Tail 60 -ErrorAction SilentlyContinue
            throw "$Name failed to start."
        }

        try {
            $Response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
            if ($Response.StatusCode -ge 200 -and $Response.StatusCode -lt 500) {
                Write-Info "$Name responded at $Url"
                return
            }
        }
        catch {
            # The server may still be starting.
        }

        Start-Sleep -Seconds 1
    }

    Get-Content (Join-Path $Logs "$Name.log") -Tail 60 -ErrorAction SilentlyContinue
    Get-Content (Join-Path $Logs "$Name-error.log") -Tail 60 -ErrorAction SilentlyContinue
    throw "$Name did not become ready at $Url."
}

try {
    Set-Location $Root
    New-Item -ItemType Directory -Force -Path $Logs | Out-Null

    $EnvironmentFiles = @(
        @{ Target = ".env"; Example = ".env.example" },
        @{ Target = "backend/.env"; Example = "backend/.env.example" },
        @{ Target = "admin-portal/.env"; Example = "admin-portal/.env.example" },
        @{ Target = "test-harness/.env"; Example = "test-harness/.env.example" }
    )

    foreach ($File in $EnvironmentFiles) {
        if (-not (Test-Path (Join-Path $Root $File.Target))) {
            Copy-Item (Join-Path $Root $File.Example) (Join-Path $Root $File.Target)
            Write-Info "Created $($File.Target) from its example. Review local credentials before use."
        }
    }

    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        throw "Docker CLI not found. Install and start Docker Desktop first."
    }
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
        throw "npm not found. Install Node.js LTS first."
    }
    if (-not (Test-Path $Python)) {
        throw "Python environment missing. Run the installation guide to create backend/.venv."
    }
    if (-not (Test-Path (Join-Path $Root "admin-portal/node_modules"))) {
        throw "Admin dependencies missing. Run: npm ci --prefix admin-portal"
    }
    if (-not (Test-Path (Join-Path $Root "test-harness/node_modules"))) {
        throw "Kiosk dependencies missing. Run: npm ci --prefix test-harness"
    }

    Write-Info "Starting PostgreSQL..."
    & docker compose up -d
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose up failed."
    }

    $DbReady = $false
    for ($Attempt = 1; $Attempt -le 60; $Attempt++) {
        & docker exec face-auth-db pg_isready -U face_auth -d face_auth *> $null
        if ($LASTEXITCODE -eq 0) {
            $DbReady = $true
            break
        }
        Start-Sleep -Seconds 1
    }
    if (-not $DbReady) {
        & docker compose ps
        throw "PostgreSQL did not become ready."
    }

    Write-Info "Applying Alembic migrations..."
    Push-Location $Backend
    try {
        & $Python -m alembic upgrade head
        if ($LASTEXITCODE -ne 0) {
            throw "Alembic migration failed."
        }
    }
    finally {
        Pop-Location
    }

    $BackendProcess = Start-LoggedProcess -Name "backend" -FilePath $Python -Arguments "-m uvicorn app.main:app --host 0.0.0.0 --port 8000" -WorkingDirectory $Backend

    $Cmd = $env:ComSpec
    if (-not $Cmd) {
        $Cmd = "cmd.exe"
    }

    $AdminProcess = Start-LoggedProcess -Name "admin" -FilePath $Cmd -Arguments '/d /s /c "npm run dev -- --host 0.0.0.0 --port 5177 --strictPort"' -WorkingDirectory (Join-Path $Root "admin-portal")
    $KioskProcess = Start-LoggedProcess -Name "kiosk" -FilePath $Cmd -Arguments '/d /s /c "npm run dev -- --host 0.0.0.0 --port 5176 --strictPort"' -WorkingDirectory (Join-Path $Root "test-harness")

    Wait-Http -Name "backend" -Url "http://127.0.0.1:8000/health" -Process $BackendProcess
    Wait-Http -Name "admin" -Url "http://127.0.0.1:5177/" -Process $AdminProcess
    Wait-Http -Name "kiosk" -Url "http://127.0.0.1:5176/" -Process $KioskProcess

    Write-Host ""
    Write-Host "All services are responding:" -ForegroundColor Green
    Write-Host "  Admin : http://localhost:5177"
    Write-Host "  Kiosk : http://localhost:5176"
    Write-Host "  API   : http://localhost:8000/docs"
    Write-Host "  Logs  : $Logs"
    Write-Host ""
    Write-Host "Press Ctrl+C to stop the application processes started by this script."

    while ($true) {
        foreach ($Process in $Processes) {
            if ($Process.HasExited) {
                throw "A service process exited. Check its log in $Logs."
            }
        }
        Start-Sleep -Seconds 2
    }
}
finally {
    Write-Info "Stopping application processes started by this script..."
    Stop-StartedProcesses
    Write-Info "Application process shutdown requested. PostgreSQL remains running."
}
