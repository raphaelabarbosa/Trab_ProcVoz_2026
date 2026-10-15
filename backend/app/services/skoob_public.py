from __future__ import annotations

import re

import httpx

from .skoob import SkoobUnavailableError, _extract_items, _normalize_read_book


PROFILE_URL = "https://www.skoob.com.br/usuario/{username}"
BOOKSHELF_URL = "https://prd-api.skoob.com.br/api/v1/bookshelf"


class SkoobPublicProfileError(RuntimeError):
    """The requested profile is not publicly available."""


def fetch_public_read_books(username: str) -> list[dict]:
    handle = username.strip().lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9._-]{2,80}", handle):
        raise SkoobPublicProfileError("Informe somente o @usuário do Skoob.")
    try:
        profile = httpx.get(PROFILE_URL.format(username=handle), timeout=15.0, follow_redirects=True)
        profile.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise SkoobPublicProfileError("Não foi possível acessar esse perfil público do Skoob.") from exc
    except httpx.RequestError as exc:
        raise SkoobUnavailableError("Não foi possível acessar o Skoob agora.") from exc

    profile_text = profile.text.lower()
    if "você precisa fazer login" in profile_text or "voce precisa fazer login" in profile_text:
        raise SkoobPublicProfileError(
            "O Skoob exige login para consultar este perfil. Use a opção 3 com o token da sua sessão para importar a sua estante."
        )

    patterns = (r'"user_id"\s*:\s*"?(\d+)', r"user_id\s*[:=]\s*['\"]?(\d+)", r"/usuario/(\d+)")
    user_id = next((match.group(1) for pattern in patterns if (match := re.search(pattern, profile.text))), None)
    if not user_id:
        raise SkoobPublicProfileError("O perfil não está público ou não expõe uma estante importável.")

    try:
        response = httpx.get(
            BOOKSHELF_URL,
            params={"page": 1, "limit": 100, "bookshelf_type": "book", "user_id": user_id, "filter": "read", "search_type": "title"},
            headers={"Accept": "application/json"},
            timeout=20.0,
        )
        if response.status_code in (401, 403):
            raise SkoobPublicProfileError("A estante desse perfil é privada.")
        response.raise_for_status()
        items = _extract_items(response.json())
    except SkoobPublicProfileError:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise SkoobUnavailableError("Não foi possível consultar a estante pública agora.") from exc
    return [book for item in items if (book := _normalize_read_book(item))]
