$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$venvDir = Join-Path $root ".venv311"
$venvPython = Join-Path $venvDir "Scripts\python.exe"

function Test-ProjectPython {
    param([string]$PythonPath)

    if (-not (Test-Path $PythonPath)) {
        return $false
    }

    try {
        & $PythonPath -c "import fastapi, uvicorn, httpx" *> $null
        return ($LASTEXITCODE -eq 0)
    }
    catch {
        return $false
    }
}

function Find-Python311 {
    $candidates = @(
        "C:\Program Files\Python311\python.exe",
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe")
    )

    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }

    try {
        $launcherPython = & py -3.11 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $launcherPython) {
            return $launcherPython.Trim()
        }
    }
    catch {
    }

    return $null
}

if (-not (Test-ProjectPython $venvPython)) {
    $python311 = Find-Python311
    if (-not $python311) {
        throw "Python 3.11 nao encontrado. Instale o Python 3.11 e execute este script novamente."
    }

    Write-Host "Preparando ambiente Python 3.11 local..."
    if (Test-Path $venvDir) {
        Remove-Item $venvDir -Recurse -Force
    }

    & $python311 -m venv $venvDir
    & $venvPython -m pip install --upgrade pip
    & $venvPython -m pip install -r requirements.txt
}

if (-not (Test-Path ".\database\library.db")) {
    Write-Host "Inicializando banco local..."
    & $venvPython .\database\init_db.py
}

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listener) {
    Write-Host ""
    Write-Host "BookClub ja esta rodando em http://127.0.0.1:8000"
    Write-Host "Nao e necessario iniciar outro servidor."
    Write-Host ""
    exit 0
}

Write-Host ""
Write-Host "BookClub rodando em http://127.0.0.1:8000"
Write-Host "Pressione Ctrl+C para encerrar."
Write-Host ""

& $venvPython -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
