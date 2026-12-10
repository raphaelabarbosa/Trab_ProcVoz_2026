# API do MVP

Base local: `http://127.0.0.1:8000`.

## Autenticação

- `POST /api/auth/register`
- `POST /api/auth/login`

## Usuário

- `GET /api/users/me`
- `PUT /api/users/me/profile`
- `GET /api/users/me/read-books?theme_id=`
- `GET /api/users/me/cycle-reviews` — avaliações de ciclos feitas pelo próprio usuário, com livro e clube.
- `POST /api/users/me/read-books/{book_id}`
- `DELETE /api/users/me/read-books/{book_id}`
- `POST /api/users/me/read-books/import-skoob-public` — importa livros lidos de um perfil público por `username`.
- `POST /api/users/me/read-books/import-skoob` — importa livros lidos usando o `token` da sessão Skoob do usuário.
- `GET /api/users/me/wishlist` — livros da lista pessoal **Quero ler**.
- `PUT /api/users/me/wishlist/{book_id}` — guarda um livro ainda não lido.
- `DELETE /api/users/me/wishlist/{book_id}` — remove o livro da lista.

## Catálogo

- `GET /api/books`
- `GET /api/books/themes`
- `GET /api/books/external/search?q=...&limit=18` — consulta o Open Library e retorna opções normalizadas.
- `POST /api/books/external/import` — adiciona uma opção do Open Library ao catálogo local.

## Clubes

- `GET /api/groups`
- `POST /api/groups`
- `POST /api/groups` aceita `fixed_theme_ids` no modo `fixed`; o campo anterior `fixed_theme_id` continua aceito para um único tema.
- `POST /api/groups/join` — código de convite.
- `POST /api/groups/{group_id}/join` — entrada em clube público.
- `GET /api/groups/{group_id}`
- `PUT /api/groups/{group_id}/fixed-themes` — somente o organizador de um clube fixo; envia `{"fixed_theme_ids":[1,2]}`. Exige pelo menos um tema válido e distinto. Não modifica a leitura em andamento.
- `GET /api/groups/{group_id}/messages` — mensagens disponíveis aos membros, inclusive quando o chat está desativado. Use `after_id` para mensagens novas ou `before_id` para mensagens anteriores.
- `POST /api/groups/{group_id}/messages` — envia `{"content": "..."}`; retorna `403` para membros quando o chat está desativado ou o membro está silenciado. O organizador pode enviar mesmo com o chat desativado.
- `PUT /api/groups/{group_id}/chat` — somente o organizador; envia `{"enabled": true}` ou `false` para permitir ou impedir novos envios dos demais membros.
- `PUT /api/groups/{group_id}/members/{member_id}/chat-mute` — somente o organizador; envia `{"muted": true}` ou `false` para silenciar ou reativar um membro. O organizador não pode ser silenciado (`409`); um membro ausente retorna `404`.
- `GET /api/groups/{group_id}/polls` — últimas 100 enquetes do chat, suas opções e votos dos membros atuais. Envie `message_ids` para consultar enquetes de mensagens específicas.
- `POST /api/groups/{group_id}/polls` — organizador cria uma enquete, mesmo com o chat desativado: `{"question":"...","options":["...","..."],"multiple":false}`. São aceitas de 2 a 12 opções distintas.
- `PUT /api/groups/{group_id}/polls/{poll_id}/vote` — membro substitui suas escolhas com `{"option_ids":[...]}`; uma lista vazia retira o voto.
- `GET /api/groups/events/upcoming` — próximos cinco encontros dos clubes do usuário.
- `GET /api/groups/{group_id}/events` — eventos do clube com respostas dos membros e horário em UTC no campo `starts_at_utc`.
- `POST /api/groups/{group_id}/events` — organizador cria evento com `title`, `description` e `starts_at` (data e hora locais, por exemplo `2026-12-10T18:30`). Aceita também `time_zone` (fuso IANA), `cycle_id`, `location` e `duration_minutes`.
- `PUT /api/groups/{group_id}/events/{event_id}` — organizador edita um encontro futuro.
- `POST /api/groups/{group_id}/events/{event_id}/cancel` — organizador cancela um encontro futuro, preservando seu registro.
- `PUT /api/groups/{group_id}/events/{event_id}/response` — membro registra ou altera sua resposta: `{"response":"going"}`, `"not_going"` ou `"maybe"`.
- `DELETE /api/groups/{group_id}` — somente o organizador; exclui o clube, suas associações, ciclos e progressos. Retorna `204`, preservando contas, catálogo e históricos pessoais.
- `DELETE /api/groups/{group_id}/members/{member_id}` — somente o organizador; remove um membro e seu acesso ao clube. Retorna `204`; não permite remover o próprio organizador (`409`). Um membro ausente retorna `404`.
- `GET /api/groups/{group_id}/selection-preview` — host.
- `POST /api/groups/{group_id}/cycles` — host define o livro do ciclo; `book_id` é opcional. Sem `book_id`, o sistema sorteia uma opção elegível. Com `book_id`, o host escolhe manualmente entre os livros aprovados pela prévia.
- `PUT /api/groups/{group_id}/progress` — membro atualiza a própria página. Ao atingir o total, registra o livro no histórico na mesma transação. A resposta contém o ciclo atualizado e `completed_now`, que é verdadeiro apenas quando essa chamada adiciona o livro ao histórico.
- `PUT /api/groups/{group_id}/cycles/{cycle_id}/review` — membro cria ou altera sua avaliação com `{"rating":5,"review_text":"..."}`. Nota inteira de 1 a 5 é obrigatória; texto é opcional e limitado a 2.000 caracteres. Disponível após a conclusão individual, encerramento pelo host, início de outro ciclo ou fim do mês do ciclo; caso contrário retorna `409`. Ciclo de outro clube retorna `404`.

O detalhe do clube inclui `chat_enabled`, `my_chat_muted` e `chat_muted` em cada membro. Novos clubes começam com o chat ativado e membros sem silenciamento; o histórico de mensagens é preservado em ambos os casos.

O histórico do clube inclui todas as leituras e as avaliações de cada ciclo, visíveis aos membros atuais. Avaliar um ciclo encerrado sem concluí-lo não marca o livro como lido. As avaliações permanecem no perfil do autor após sua remoção do clube, mas são excluídas com o ciclo ou clube.

Clubes fixos retornam `fixed_themes` na listagem e no detalhe. A prévia inclui `themes`; um livro é elegível se pertencer a pelo menos um dos temas escolhidos. O campo legado `theme` permanece preenchido quando há apenas um tema, e fica nulo para múltiplos temas. A busca externa consulta cada tema; falhas são registradas e o catálogo local continua disponível.

Votar em enquetes existentes e responder eventos continua disponível com o chat desativado ou para membros silenciados; essas ações não enviam mensagens. Ao remover um membro, seus votos e respostas são removidos do clube.

Na interface, “Sortear livro” e “Sortear outro” consultam a prévia automaticamente, sem criar um ciclo. Somente “Confirmar livro do mês” envia o `book_id` escolhido para criar o ciclo. A API revalida a elegibilidade na confirmação.

O ciclo inclui `all_finished`, calculado com as páginas de todos os membros atuais. Quando verdadeiro, o host pode criar outra leitura no mesmo mês. Sem `cycle_key` explícito, o servidor gera `AAAA-MM`, `AAAA-MM-2`, `AAAA-MM-3` etc., preservando os ciclos anteriores. A leitura atual é o último ciclo criado no mês; cada nova leitura começa com progresso zero. Enquanto houver membro que não terminou, prévia e confirmação retornam `409`.

A interface envia `expected_cycle_id` ao confirmar uma próxima leitura e `cycle_id` ao atualizar o progresso. Uma referência a um ciclo que já deixou de ser atual retorna `409`, evitando que ações de uma tela antiga afetem a nova leitura.

O Swagger/OpenAPI completo é gerado automaticamente em `/docs` quando a aplicação está ativa.

