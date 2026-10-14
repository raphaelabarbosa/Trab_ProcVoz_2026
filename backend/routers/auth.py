from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException, status

from ..core.database import DatabaseConnection, get_db
from ..core.security import create_session, hash_password, verify_password
from ..schemas.schemas import LoginInput, RegisterInput


router = APIRouter(prefix="/api/auth", tags=["auth"])


def _normalize_email(value: str) -> str:
    email = value.strip().lower()
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        raise HTTPException(status_code=422, detail="E-mail inválido.")
    return email


def _basic_user(row: dict) -> dict:
    return {"id": row["id"], "name": row["name"], "email": row["email"]}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterInput, conn: DatabaseConnection = Depends(get_db)) -> dict:
    email = _normalize_email(payload.email)
    if conn.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
        raise HTTPException(status_code=409, detail="Já existe uma conta com este e-mail.")

    valid_theme_ids = {
        row["id"]
        for row in conn.execute(
            f"SELECT id FROM themes WHERE id IN ({','.join('?' for _ in payload.theme_ids)})",
            payload.theme_ids,
        ).fetchall()
    } if payload.theme_ids else set()
    valid_book_ids = {
        row["id"]
        for row in conn.execute(
            f"SELECT id FROM books WHERE id IN ({','.join('?' for _ in payload.read_book_ids)})",
            payload.read_book_ids,
        ).fetchall()
    } if payload.read_book_ids else set()

    password_hash, salt = hash_password(payload.password)
    cur = conn.execute(
        """
        INSERT INTO `User`
            (user_name, user_lastName, user_email, user_nick, user_password_hash, user_password_salt)
        VALUES (?, '', ?, ?, ?, ?)
        """,
        (payload.name.strip(), email, f"{email.split('@', 1)[0][:29]}{secrets.token_hex(8)}", password_hash, salt),
    )
    user_id = cur.lastrowid
    conn.executemany(
        "INSERT IGNORE INTO user_theme_preferences(user_id, theme_id) VALUES (?, ?)",
        [(user_id, theme_id) for theme_id in valid_theme_ids],
    )
    conn.executemany(
        "INSERT IGNORE INTO user_read_books(user_id, book_id) VALUES (?, ?)",
        [(user_id, book_id) for book_id in valid_book_ids],
    )
    conn.commit()
    user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return {"token": create_session(conn, user_id), "user": _basic_user(user)}


@router.post("/login")
def login(payload: LoginInput, conn: DatabaseConnection = Depends(get_db)) -> dict:
    email = _normalize_email(payload.email)
    user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if not user or not verify_password(payload.password, user["password_hash"], user["password_salt"]):
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")
    return {"token": create_session(conn, user["id"]), "user": _basic_user(user)}
