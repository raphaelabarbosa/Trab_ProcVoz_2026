#!/usr/bin/env bash
# Substitui o banco do servidor por uma cópia gerada com scripts/export_db.py.
#
# Uso: ./scripts/import_db.sh caminho/para/library-export.db
#
# - Faz um backup do banco atual dentro do volume (library.db.bak-AAAAMMDD-HHMMSS).
# - Os dados do servidor são substituídos pelos da cópia, então use com cuidado.
set -euo pipefail

cd "$(dirname "$0")/.."

FILE="${1:?informe o arquivo .db gerado por scripts/export_db.py}"
[ -f "$FILE" ] || { echo "Arquivo não encontrado: $FILE" >&2; exit 1; }
FILE="$(cd "$(dirname "$FILE")" && pwd)/$(basename "$FILE")"

if ! python3 -c "import sqlite3,sys; sqlite3.connect(sys.argv[1]).execute('SELECT 1 FROM users LIMIT 1')" "$FILE" 2>/dev/null; then
  echo "O arquivo não parece ser um banco do BookClub." >&2
  exit 1
fi

echo "==> Parando o site"
docker compose stop app

echo "==> Importando banco"
docker compose run --rm --no-deps -v "$FILE:/import/library.db:ro" --entrypoint sh app -c '
  set -e
  if [ -f /data/library.db ]; then cp /data/library.db "/data/library.db.bak-$(date +%Y%m%d-%H%M%S)"; fi
  rm -f /data/library.db-wal /data/library.db-shm
  cp /import/library.db /data/library.db
'

echo "==> Reiniciando o site"
docker compose up -d app tunnel
echo "Pronto. O servidor agora tem os mesmos dados da cópia importada."
