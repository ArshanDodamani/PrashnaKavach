$ErrorActionPreference = "Stop"

$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Dir

$Port = if ($env:PORT) { $env:PORT } else { "8080" }

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   PRASHNAKAVACH: Just-in-Time Question Paper Generation  " -ForegroundColor Cyan
Write-Host "   KLS Gogte Institute of Technology, Belagavi (CSE)      " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

Write-Host "[1/2] Checking & Building React Frontend..." -ForegroundColor Yellow
Set-Location "$Dir\frontend"
if (-not (Test-Path "node_modules")) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
    npm install
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
npm run build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[2/2] Checking Backend Dependencies & Starting Server on http://127.0.0.1:$Port..." -ForegroundColor Green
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

$env:PYTHONPATH = "."
& $PythonExe -m uvicorn app.main:app --host 0.0.0.0 --port $Port --reload
