from pathlib import Path

from backend.app.db import connect
from backend.app.main import health
from backend.app.routers.auth import login
from backend.app.routers.groups import list_groups, selection_preview
from backend.app.schemas import LoginInput


ROOT = Path(__file__).resolve().parents[1]


def test_health_and_frontend_files_are_ready():
    assert health() == {"status": "ok"}
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "BookClub" in html
    assert "/js/app.js" in html


def test_demo_login_groups_and_selection_functions():
    conn = connect()
    try:
        result = login(LoginInput(email="ana@example.com", password="demo1234"), conn)
        assert result["user"]["email"] == "ana@example.com"

        user = conn.execute("SELECT * FROM users WHERE email='ana@example.com'").fetchone()
        groups = list_groups(user=user, conn=conn)
        host_group = next(group for group in groups if group["my_role"] == "host")

        preview = selection_preview(host_group["id"], user=user, conn=conn)
        assert preview["eligible_total"] >= 1
        assert preview["unread_total"] >= 1
        assert preview["reread_required"] is False
    finally:
        conn.close()

