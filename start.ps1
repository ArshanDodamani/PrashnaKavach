$ErrorActionPreference = "Stop"

$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Dir

$Port = if ($env:PORT) { $env:PORT } else { "8080" }

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   PRASHNAKAVACH: Just-in-Time Question Paper Generation  " -ForegroundColor Cyan
Write-Host "   KLS Gogte Institute of Technology, Belagavi (CSE)      " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

Write-Host "[1/3] Checking & Building React Frontend..." -ForegroundColor Yellow
Set-Location "$Dir\frontend"
if (-not (Test-Path "node_modules")) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
    npm install
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
npm run build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[2/3] Checking Local OCR Sidecar (127.0.0.1:8090)..." -ForegroundColor Cyan
$OcrProc = $null
$OcrUvicorn = Join-Path $Dir ".venv-ocr\Scripts\uvicorn.exe"
$OcrPortInUse = $false
try {
    $tcp = New-Object System.Net.Sockets.TcpClient
    $async = $tcp.BeginConnect("127.0.0.1", 8090, $null, $null)
    if ($async.AsyncWaitHandle.WaitOne(300, $false)) {
        $tcp.EndConnect($async)
        $OcrPortInUse = $true
    }
    $tcp.Close()
} catch {
    $OcrPortInUse = $false
}

if (-not (Test-Path $OcrUvicorn)) {
    Write-Host "WARNING: .venv-ocr not found. OCR will appear offline until installed:" -ForegroundColor Yellow
    Write-Host "  py -3.11 -m venv .venv-ocr" -ForegroundColor Yellow
    Write-Host "  .\.venv-ocr\Scripts\python.exe -m pip install -r ocr_service\requirements-ocr.txt" -ForegroundColor Yellow
} elseif ($OcrPortInUse) {
    Write-Host "OCR sidecar already listening on http://127.0.0.1:8090 (skipping duplicate launch)." -ForegroundColor DarkCyan
} else {
    $ModelsRoot = Join-Path $env:USERPROFILE ".paddlex\official_models"
    $HasCachedModels = (Test-Path (Join-Path $ModelsRoot "PP-DocLayout_plus-L")) -and
                       (Test-Path (Join-Path $ModelsRoot "PP-OCRv5_mobile_det")) -and
                       (Test-Path (Join-Path $ModelsRoot "PP-OCRv5_mobile_rec"))
    $PrevSourceCheck = $env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK
    if ($env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK -or $HasCachedModels) {
        $env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK = "True"
    }
    $OcrProc = Start-Process -FilePath $OcrUvicorn `
        -ArgumentList "ocr_service.app:app", "--host", "127.0.0.1", "--port", "8090" `
        -WorkingDirectory $Dir `
        -PassThru `
        -WindowStyle Hidden
    if ($null -eq $PrevSourceCheck) {
        Remove-Item Env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK -ErrorAction SilentlyContinue
    } else {
        $env:PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK = $PrevSourceCheck
    }
    Write-Host "Started OCR sidecar (PID $($OcrProc.Id)) at http://127.0.0.1:8090/health" -ForegroundColor Green
}

Write-Host "[3/3] Checking Backend Dependencies & Starting Server on http://127.0.0.1:$Port..." -ForegroundColor Green
Set-Location "$Dir\backend"

if (-not (Test-Path ".venv")) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

$PythonExe = if (Test-Path ".venv\Scripts\python.exe") {
    ".venv\Scripts\python.exe"
} elseif (Test-Path ".venv\bin\python") {
    ".venv/bin/python"
} else {
    "python"
}

$prevErrorAction = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $PythonExe -c "import fastapi, uvicorn, ortools, spellchecker, reportlab, sqlalchemy, jwt, pyotp, cryptography" 2>$null
$depsExitCode = $LASTEXITCODE
$ErrorActionPreference = $prevErrorAction

if ($depsExitCode -ne 0) {
    Write-Host "Installing backend dependencies from requirements.txt..." -ForegroundColor Yellow
    $ErrorActionPreference = "Continue"
    & $PythonExe -m ensurepip --upgrade 2>$null
    & $PythonExe -m pip install -r requirements.txt
    $pipExitCode = $LASTEXITCODE
    if ($pipExitCode -ne 0) {
        Write-Host "Retrying installation without pip cache..." -ForegroundColor Yellow
        & $PythonExe -m pip install --no-cache-dir -r requirements.txt
        $pipExitCode = $LASTEXITCODE
    }
    $ErrorActionPreference = $prevErrorAction
    if ($pipExitCode -ne 0) { exit $pipExitCode }
}

Write-Host "----------------------------------------------------------" -ForegroundColor Cyan
Write-Host "  App & API  : http://127.0.0.1:$Port" -ForegroundColor Green
Write-Host "  OCR Health : http://127.0.0.1:8090/health" -ForegroundColor Cyan
Write-Host "  Press Ctrl+C to stop servers." -ForegroundColor DarkGray
Write-Host "----------------------------------------------------------" -ForegroundColor Cyan

$env:PYTHONPATH = "."
try {
    & $PythonExe -m uvicorn app.main:app --host 0.0.0.0 --port $Port --reload
} finally {
    if ($OcrProc -and -not $OcrProc.HasExited) {
        Write-Host "Stopping OCR sidecar (PID $($OcrProc.Id))..." -ForegroundColor Yellow
        Stop-Process -Id $OcrProc.Id -Force -ErrorAction SilentlyContinue
    }
}
