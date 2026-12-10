param([string]$PythonPath)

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

function Test-ProjectTimezone {
    try {
        & $venvPython -c "from zoneinfo import ZoneInfo; ZoneInfo('America/Sao_Paulo')" *> $null
        return ($LASTEXITCODE -eq 0)
    }
    catch {
        return $false
    }
}

function Find-Python311 {
    if ($PythonPath) {
        if (Test-Python311 $PythonPath) {
            return $PythonPath
        }
        throw "O caminho informado em -PythonPath deve apontar para um Python 3.11 funcional."
    }

    $candidates = @(
        "C:\Program Files\Python311\python.exe",
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"),
        "C:\Python311\python.exe"
    )

    foreach ($commandName in @("python", "python3")) {
        $command = Get-Command $commandName -CommandType Application -ErrorAction SilentlyContinue
        if ($command -and $command.Source -notlike "*\Microsoft\WindowsApps\*") {
            $candidates += $command.Source
        }
    }

    foreach ($candidate in $candidates) {
        if (Test-Python311 $candidate) {
            return $candidate
        }
    }

    try {
        $launcherPython = & py -3.11 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $launcherPython -and (Test-Python311 $launcherPython.Trim())) {
            return $launcherPython.Trim()
        }
    }
    catch {
    }

    return $null
}

function Test-Python311 {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        return $false
    }
    try {
        & $Path -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 11) else 1)" *> $null
        return ($LASTEXITCODE -eq 0)
    }
    catch {
        return $false
    }
}

if (-not (Test-ProjectPython $venvPython)) {
    $python311 = Find-Python311
    if (-not $python311) {
        throw @"
Python 3.11 nao encontrado. Os aliases da Microsoft Store nao substituem uma instalacao do Python.
Instale pelo PowerShell: winget install --exact --id Python.Python.3.11
Depois abra um novo terminal e execute .\run_local.ps1 novamente.
Para uma instalacao em outro local: .\run_local.ps1 -PythonPath 'C:\caminho\python.exe'
"@
    }

    Write-Host "Preparando ambiente Python 3.11 local..."
    if (Test-Path $venvDir) {
        Remove-Item $venvDir -Recurse -Force
    }

    & $python311 -m venv $venvDir
    & $venvPython -m pip install --upgrade pip
    & $venvPython -m pip install -r requirements.txt
}

if (-not (Test-ProjectTimezone)) {
    & $venvPython -m pip install tzdata
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if (-not (Test-ProjectTimezone)) {
        throw "O fuso America/Sao_Paulo continua indisponivel apos a instalacao de tzdata."
    }
}

if (-not (Test-Path ".\database\library.db")) {
    Write-Host "Inicializando banco local..."
    & $venvPython .\database\init_db.py
}

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listener) {
    $listenerProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
    $serverProcess = $listenerProcess
    while ($serverProcess -and $serverProcess.ParentProcessId) {
        $parentProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$($serverProcess.ParentProcessId)" -ErrorAction SilentlyContinue
        if (-not $parentProcess -or $parentProcess.CommandLine -notmatch "uvicorn.*backend\.app\.main:app") {
            break
        }
        $serverProcess = $parentProcess
    }

    if ($serverProcess -and $serverProcess.CommandLine -match "uvicorn.*backend\.app\.main:app") {
        Write-Host "Reiniciando a instancia anterior do BookClub..."
        & taskkill /PID $serverProcess.ProcessId /T /F *> $null
        Start-Sleep -Milliseconds 500
    }
    else {
        throw "A porta 8000 esta sendo usada por outro programa (PID $($listener.OwningProcess)). Feche esse programa ou escolha outra porta antes de iniciar o BookClub."
    }
}

Write-Host ""
Write-Host "BookClub rodando em http://127.0.0.1:8000"
Write-Host "Pressione Ctrl+C para encerrar."
Write-Host ""

& $venvPython -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
