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
- `DELETE /api/groups/{group_id}` — somente o organizador; exclui o clube, suas associações, ciclos e progressos. Retorna `204`, preservando contas, catálogo e históricos pessoais.
- `DELETE /api/groups/{group_id}/members/{member_id}` — somente o organizador; remove um membro e seu acesso ao clube. Retorna `204`; não permite remover o próprio organizador (`409`). Um membro ausente retorna `404`.
- `GET /api/groups/{group_id}/selection-preview` — host.
- `POST /api/groups/{group_id}/cycles` — host define o livro do ciclo; `book_id` é opcional. Sem `book_id`, o sistema sorteia uma opção elegível. Com `book_id`, o host escolhe manualmente entre os livros aprovados pela prévia.
- `PUT /api/groups/{group_id}/progress` — membro atualiza a própria página. Ao atingir o total, registra o livro no histórico na mesma transação. A resposta contém o ciclo atualizado e `completed_now`, que é verdadeiro apenas quando essa chamada adiciona o livro ao histórico.

Na interface, “Sortear livro” e “Sortear outro” consultam a prévia automaticamente, sem criar um ciclo. Somente “Confirmar livro do mês” envia o `book_id` escolhido para criar o ciclo. A API revalida a elegibilidade na confirmação.

O ciclo inclui `all_finished`, calculado com as páginas de todos os membros atuais. Quando verdadeiro, o host pode criar outra leitura no mesmo mês. Sem `cycle_key` explícito, o servidor gera `AAAA-MM`, `AAAA-MM-2`, `AAAA-MM-3` etc., preservando os ciclos anteriores. A leitura atual é o último ciclo criado no mês; cada nova leitura começa com progresso zero. Enquanto houver membro que não terminou, prévia e confirmação retornam `409`.

A interface envia `expected_cycle_id` ao confirmar uma próxima leitura e `cycle_id` ao atualizar o progresso. Uma referência a um ciclo que já deixou de ser atual retorna `409`, evitando que ações de uma tela antiga afetem a nova leitura.

O Swagger/OpenAPI completo é gerado automaticamente em `/docs` quando a aplicação está ativa.

