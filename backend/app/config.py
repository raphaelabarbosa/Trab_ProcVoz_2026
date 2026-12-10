import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = Path(os.environ.get("BOOKCLUB_DB_PATH") or PROJECT_ROOT / "database" / "library.db")
FRONTEND_DIR = PROJECT_ROOT / "frontend"
SESSION_HOURS = 24 * 14
EVENT_TIMEZONE = os.environ.get("BOOKCLUB_EVENT_TIMEZONE", "America/Sao_Paulo")

