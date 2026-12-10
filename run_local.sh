
#!/bin/bash

set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

VENV_DIR="$ROOT/.venv311"
VENV_PYTHON="$VENV_DIR/bin/python"

# Verifica Python 3.11
if ! command -v python3.11 >/dev/null 2>&1; then
    echo "Python 3.11 não encontrado."
    echo "Instale com: sudo apt install python3.11 python3.11-venv"
    exit 1
fi

# Prepara ambiente virtual
if [ ! -x "$VENV_PYTHON" ] || ! "$VENV_PYTHON" -c "import fastapi, uvicorn, httpx" 2>/dev/null; then
    echo "Preparando ambiente Python 3.11..."

    rm -rf "$VENV_DIR"

    python3.11 -m venv "$VENV_DIR"

    "$VENV_PYTHON" -m pip install --upgrade pip
    "$VENV_PYTHON" -m pip install -r requirements.txt
fi

# Inicializa banco local
if ! "$VENV_PYTHON" -c "from zoneinfo import ZoneInfo; ZoneInfo('America/Sao_Paulo')" 2>/dev/null; then
    "$VENV_PYTHON" -m pip install tzdata
fi

if [ ! -f "./database/library.db" ]; then
    echo "Inicializando banco local..."
    "$VENV_PYTHON" ./database/init_db.py
fi

# Verifica porta 8000
if command -v lsof >/dev/null 2>&1; then
    if lsof -ti :8000 >/dev/null 2>&1; then
        echo "A porta 8000 já está em uso."
        echo "Encerre o processo anterior antes de continuar."
        exit 1
    fi
fi

echo ""
echo "BookClub rodando em http://127.0.0.1:8000"
echo "Pressione Ctrl+C para encerrar."
echo ""

"$VENV_PYTHON" -m uvicorn backend.app.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --reload
