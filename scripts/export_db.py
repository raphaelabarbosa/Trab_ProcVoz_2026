"""Gera uma cópia consistente do banco local para ser enviada ao servidor.

Uso: python scripts/export_db.py
Saída: database/library-export.db (ignorado pelo git e pelo Docker).
"""
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "database" / "library.db"
TARGET = ROOT / "database" / "library-export.db"

if not SOURCE.exists():
    sys.exit(f"Banco local não encontrado: {SOURCE}")

TARGET.unlink(missing_ok=True)
source = sqlite3.connect(SOURCE)
target = sqlite3.connect(TARGET)
with target:
    source.backup(target)
source.close()
target.close()
print(f"Cópia criada em {TARGET}")
print("Envie para o servidor e rode: ./scripts/import_db.sh caminho/library-export.db")
