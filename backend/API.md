# API do MVP

Base local: `http://127.0.0.1:8000`.

## Autenticação

- `POST /api/auth/register`
- `POST /api/auth/login`

## Usuário

- `GET /api/users/me`
- `PUT /api/users/me/profile`
- `GET /api/users/me/read-books?theme_id=`
- `POST /api/users/me/read-books/{book_id}`
- `DELETE /api/users/me/read-books/{book_id}`

## Catálogo

- `GET /api/books`
- `GET /api/books/themes`
- `GET /api/books/external/search?q=...&limit=18` — consulta o Open Library e retorna opções normalizadas.
- `POST /api/books/external/import` — adiciona uma opção do Open Library ao catálogo local.

## Clubes

- `GET /api/groups`
- `POST /api/groups`
- `POST /api/groups/join` — código de convite.
- `POST /api/groups/{group_id}/join` — entrada em clube público.
- `GET /api/groups/{group_id}`
- `GET /api/groups/{group_id}/selection-preview` — host.
- `POST /api/groups/{group_id}/cycles` — host define o livro do ciclo; `book_id` é opcional. Sem `book_id`, o sistema sorteia uma opção elegível. Com `book_id`, o host escolhe manualmente entre os livros aprovados pela prévia.
- `PUT /api/groups/{group_id}/progress` — membro atualiza a própria página.

O Swagger/OpenAPI completo é gerado automaticamente em `/docs` quando a aplicação está ativa.

