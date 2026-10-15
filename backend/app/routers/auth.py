from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials

from ..db import get_db
from ..deps import bearer
from ..schemas import LoginInput, RegisterInput
from ..security import create_session, hash_password, revoke_session, verify_password


router = APIRouter(prefix="/api/auth", tags=["auth"])


def _normalize_email(value: str) -> str:
    email = value.strip().lower()
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        raise HTTPException(status_code=422, detail="E-mail inválido.")
    return email


def _basic_user(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "name": row["name"], "email": row["email"]}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterInput, conn: sqlite3.Connection = Depends(get_db)) -> dict:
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
        "INSERT INTO users(name, email, password_hash, password_salt) VALUES (?, ?, ?, ?)",
        (payload.name.strip(), email, password_hash, salt),
    )
    user_id = cur.lastrowid
    conn.executemany(
        "INSERT OR IGNORE INTO user_theme_preferences(user_id, theme_id) VALUES (?, ?)",
        [(user_id, theme_id) for theme_id in valid_theme_ids],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO user_read_books(user_id, book_id) VALUES (?, ?)",
        [(user_id, book_id) for book_id in valid_book_ids],
    )
    conn.commit()
    user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return {"token": create_session(conn, user_id), "user": _basic_user(user)}


@router.post("/login")
def login(payload: LoginInput, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    email = _normalize_email(payload.email)
    user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if not user or not verify_password(payload.password, user["password_hash"], user["password_salt"]):
        raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")
    return {"token": create_session(conn, user["id"]), "user": _basic_user(user)}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    conn: sqlite3.Connection = Depends(get_db),
) -> Response:
    if credentials and credentials.scheme.lower() == "bearer":
        revoke_session(conn, credentials.credentials)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

