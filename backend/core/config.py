import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql://bookclub_app:app123@localhost:3306/book_club",
)
FRONTEND_DIR = PROJECT_ROOT / "frontend" / "site"
SESSION_HOURS = 24 * 14
