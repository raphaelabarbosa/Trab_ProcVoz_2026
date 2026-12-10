from __future__ import annotations

import base64
import json
from typing import Any

import httpx


SKOOB_BOOKSHELF_URL = "https://prd-api.skoob.com.br/api/v1/bookshelf"
PAGE_SIZE = 30
MAX_PAGES = 100


class SkoobError(RuntimeError):
    """Base error for Skoob integration failures."""


class SkoobAuthError(SkoobError):
    """Raised when the Skoob session token is invalid or expired."""


class SkoobUnavailableError(SkoobError):
    """Raised when the Skoob bookshelf endpoint cannot be reached."""


def _clean_token(token: str) -> str:
    cleaned = token.strip()
    if cleaned.lower().startswith("bearer "):
        cleaned = cleaned[7:].strip()
    if not cleaned:
        raise SkoobAuthError("Informe o token de sessão do Skoob.")
    return cleaned


def _user_id_from_token(token: str) -> str:
    """Read the Skoob user id from the JWT payload without storing the token."""
    cleaned = _clean_token(token)
    parts = cleaned.split(".")
    if len(parts) != 3:
        raise SkoobAuthError("O token informado não parece ser um token válido do Skoob.")
    try:
        payload_part = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_part.encode("ascii")).decode("utf-8"))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SkoobAuthError("Não foi possível ler o token do Skoob.") from exc

    if not isinstance(payload, dict):
        raise SkoobAuthError("Não foi possível ler o token do Skoob.")
    user_id = payload.get("id") or payload.get("user_id") or payload.get("sub")
    if type(user_id) not in (str, int) or not str(user_id).strip():
        raise SkoobAuthError("O token do Skoob não contém o identificador do usuário.")
    return str(user_id)


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, dict):
        return str(value.get("nome") or value.get("name") or value.get("title") or "").strip()
    if isinstance(value, list):
        parts = [_as_text(item) for item in value]
        return ", ".join(part for part in parts if part)
    return str(value).strip()


def _as_positive_int(value: Any) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _cover_url(value: Any, isbn: str | None) -> str | None:
    if isinstance(value, dict):
        value = value.get("url") or value.get("src") or value.get("image")
    cover = _as_text(value)
    if cover.startswith("//"):
        cover = f"https:{cover}"
    if cover.startswith("http://") or cover.startswith("https://"):
        return cover
    if isbn:
        normalized_isbn = isbn.replace("-", "").replace(" ", "")
        return f"https://covers.openlibrary.org/b/isbn/{normalized_isbn}-M.jpg"
    return None


def _normalize_read_book(item: dict[str, Any]) -> dict[str, Any] | None:
    edition = item.get("edicao") or item.get("book") or item.get("edition") or {}
    if not isinstance(edition, dict):
        edition = {}

    title = _as_text(
        edition.get("titulo")
        or edition.get("title")
        or item.get("titulo")
        or item.get("title")
    )
    if not title:
        return None

    author = _as_text(
        edition.get("autor")
        or edition.get("author")
        or item.get("autor")
        or item.get("author")
    ) or "Autor desconhecido"

    raw_id = (
        item.get("edicao_id")
        or edition.get("id")
        or item.get("id")
        or item.get("livro_id")
    )
    if not raw_id:
        return None

    isbn = _as_text(edition.get("isbn") or item.get("isbn")) or None
    page_count = _as_positive_int(
        edition.get("paginas")
        or edition.get("pages")
        or item.get("paginas")
        or item.get("pages")
    )
    cover = _cover_url(
        edition.get("capa")
        or edition.get("cover")
        or edition.get("image")
        or item.get("capa")
        or item.get("cover")
        or item.get("image"),
        isbn,
    )
    finished_at = _as_text(
        item.get("data_leitura")
        or item.get("read_date")
        or item.get("finished_at")
        or item.get("date_read")
    ) or None

    return {
        "external_id": str(raw_id),
        "title": title,
        "author": author,
        "page_count": page_count,
        "isbn": isbn,
        "cover_url": cover,
        "finished_at": finished_at,
    }


def _extract_items(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        return []
    for key in ("response", "data", "items", "books"):
        value = payload.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if isinstance(value, dict):
            for nested_key in ("items", "books", "response"):
                nested = value.get(nested_key)
                if isinstance(nested, list):
                    return [item for item in nested if isinstance(item, dict)]
    return []


def fetch_read_books(token: str) -> list[dict[str, Any]]:
    """Fetch books from the Skoob bookshelf whose internal filter is `read`."""
    authorization = token.strip()
    cleaned_token = _clean_token(authorization)
    user_id = _user_id_from_token(cleaned_token)
    headers = {
        # Preserve exactly the value copied from the browser. Some Skoob
        # sessions include the Bearer scheme and others expose the raw JWT.
        "Authorization": authorization,
        "Accept": "application/json, text/plain, */*",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    return fetch_bookshelf(
        user_id, headers,
        SkoobAuthError("Token do Skoob inválido ou expirado. Copie um token novo da sua sessão."),
    )


def fetch_bookshelf(
    user_id: str,
    headers: dict[str, str],
    access_denied: RuntimeError,
    *,
    page_size: int = PAGE_SIZE,
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for page in range(1, MAX_PAGES + 1):
        params = {
            "page": page,
            "limit": page_size,
            "bookshelf_type": "book",
            "user_id": user_id,
            "filter": "read",
            "search_type": "title",
        }
        try:
            response = httpx.get(
                SKOOB_BOOKSHELF_URL,
                params=params,
                headers=headers,
                timeout=20.0,
            )
        except httpx.RequestError as exc:
            raise SkoobUnavailableError("Não foi possível acessar a estante do Skoob agora.") from exc

        if response.status_code in (401, 403):
            raise access_denied
        try:
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SkoobUnavailableError("O Skoob retornou uma resposta inválida ao consultar a estante.") from exc

        items = _extract_items(payload)
        if not items:
            break

        previous_count = len(result)
        for item in items:
            normalized = _normalize_read_book(item)
            if normalized and normalized["external_id"] not in seen_ids:
                seen_ids.add(normalized["external_id"])
                result.append(normalized)

        if len(items) < page_size or len(result) == previous_count:
            break

    return result
