param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 3000,
    [switch]$Prod
)

$ErrorActionPreference = "Stop"
$RootDir = $PSScriptRoot
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$FrontendNodeModules = Join-Path $FrontendDir "node_modules"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Error "uv is not installed or not found in PATH (https://docs.astral.sh/uv/)."
    exit 1
}

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Error "npm is not installed or not found in PATH."
    exit 1
}

if (-not (Test-Path (Join-Path $RootDir ".venv"))) {
    Write-Host "[Griductive] Syncing Python dependencies with uv..." -ForegroundColor Yellow
    uv sync --directory $RootDir
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

if (-not (Test-Path $FrontendNodeModules)) {
    Write-Host "[Griductive] Installing TypeScript frontend dependencies into frontend/node_modules ..." -ForegroundColor Yellow
    npm --prefix $FrontendDir install
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

$BackendUrl = "http://127.0.0.1:$BackendPort"
$FrontendUrl = "http://localhost:$FrontendPort"

Write-Host "[Griductive] Starting Python FastAPI backend (uv) at $BackendUrl ..." -ForegroundColor Cyan
$BackendProc = Start-Process -FilePath "uv" `
    -ArgumentList "run --directory `"$RootDir`" python backend/app/main.py --host 127.0.0.1 --port $BackendPort" `
    -WorkingDirectory $RootDir `
    -NoNewWindow `
    -PassThru

try {
    $Ready = $false
    for ($i = 0; $i -lt 40; $i++) {
        if ($BackendProc.HasExited) {
            throw "Python backend exited unexpectedly with code $($BackendProc.ExitCode)."
        }
        try {
            $Resp = Invoke-WebRequest -Uri "$BackendUrl/api/health" -UseBasicParsing -TimeoutSec 2
            if ($Resp.StatusCode -eq 200) {
                $Ready = $true
                break
            }
        }
        catch {
            Start-Sleep -Milliseconds 400
        }
    }

    if (-not $Ready) {
        throw "Timed out waiting for Python backend at $BackendUrl/api/health"
    }

    $env:NEXT_PUBLIC_API_BASE_URL = $BackendUrl
    $ModeScript = if ($Prod) { "start" } else { "dev" }

    Write-Host "[Griductive] Backend ready. Starting TypeScript frontend ($ModeScript) at $FrontendUrl ..." -ForegroundColor Green
    Write-Host "[Griductive] Press Ctrl+C to stop both servers." -ForegroundColor DarkGray

    npm --prefix $FrontendDir run $ModeScript -- -p $FrontendPort
    exit $LASTEXITCODE
}
finally {
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Write-Host "`n[Griductive] Stopping Python backend tree (PID $($BackendProc.Id))..." -ForegroundColor Yellow
        cmd /c "taskkill /pid $($BackendProc.Id) /f /t" | Out-Null
    }
}
