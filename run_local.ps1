$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$venvPython = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "Criando ambiente Python local..."
    python -m venv .venv
    $venvPython = Join-Path $root ".venv\Scripts\python.exe"
    & $venvPython -m pip install --upgrade pip
    & $venvPython -m pip install -r requirements.txt
}

if (-not (Test-Path ".\database\library.db")) {
    Write-Host "Inicializando banco local..."
    & $venvPython .\database\init_db.py
}

Write-Host ""
Write-Host "BookClub rodando em http://127.0.0.1:8000"
Write-Host "Pressione Ctrl+C para encerrar."
Write-Host ""

& $venvPython -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
