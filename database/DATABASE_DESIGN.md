# Desenho do banco de dados

## Relações principais

```mermaid
erDiagram
    USERS ||--o{ USER_THEME_PREFERENCES : possui
    THEMES ||--o{ USER_THEME_PREFERENCES : classifica
    USERS ||--o{ USER_READ_BOOKS : leu
    BOOKS ||--o{ USER_READ_BOOKS : aparece_em
    BOOKS ||--o{ BOOK_THEMES : possui
    THEMES ||--o{ BOOK_THEMES : classifica
    USERS ||--o{ READING_GROUPS : hospeda
    READING_GROUPS ||--o{ GROUP_FIXED_THEMES : escolhe
    THEMES ||--o{ GROUP_FIXED_THEMES : classifica
    USERS ||--o{ GROUP_MEMBERS : participa
    READING_GROUPS ||--o{ GROUP_MEMBERS : contem
    READING_GROUPS ||--o{ READING_CYCLES : possui
    BOOKS ||--o{ READING_CYCLES : selecionado
    READING_CYCLES ||--o{ READING_PROGRESS : acompanha
    USERS ||--o{ READING_PROGRESS : atualiza
    READING_CYCLES ||--o{ CYCLE_REVIEWS : recebe
    USERS ||--o{ CYCLE_REVIEWS : escreve
```

## Usuários e relações entre eles

Não é necessário criar uma relação direta usuário→usuário. A relação social nasce por meio do clube:

- `reading_groups` guarda o `host_user_id`.
- `group_members` implementa N:N entre usuários e clubes e contém o papel (`host` ou `member`).
- A lista de pessoas relacionadas a um usuário é obtida pelos clubes em comum.

Isso evita duplicar vínculos e facilita regras futuras, como remover membro, transferir host, moderadores ou solicitações pendentes.

## Preferências e histórico

- `user_theme_preferences` é N:N. Um usuário pode gostar de vários temas e um tema pode pertencer a vários usuários.
- `user_read_books` é N:N e representa o histórico de leitura.
- `book_themes` permite que um livro tenha mais de um tema.

Essas três tabelas associativas são importantes para o algoritmo. Guardar IDs em JSON dentro de `users` seria simples no começo, mas tornaria filtros, índices e relações mais difíceis de consultar e manter.

## Clubes, ciclos e progresso

- `reading_groups` guarda configuração estável do clube: visibilidade, host e modo temático.
- `group_fixed_themes` associa cada clube fixo a um ou mais temas. `reading_groups.fixed_theme_id` mantém o primeiro tema para compatibilidade; a migração adiciona o tema anterior à tabela associativa.
- `reading_cycles` registra a escolha de cada mês. O histórico não é sobrescrito quando chega um novo livro.
- `reading_progress` usa a chave `(cycle_id, user_id)` e registra `completed_at` na primeira conclusão, mesmo se a página for reduzida depois.
- `cycle_reviews` guarda uma avaliação por ciclo e usuário, com nota de 1 a 5 e texto opcional. Excluir o ciclo ou usuário remove suas avaliações.

O total de páginas pertence ao livro. A porcentagem é calculada a partir de `current_page` na leitura para evitar dados redundantes e inconsistentes.

## Migração para produção

SQLite é suficiente para o trabalho local e testes de produto. Para deploy multiusuário, PostgreSQL é a opção recomendada porque oferece melhor concorrência, índices, busca textual, migrations e ferramentas de backup.

Uma migração natural seria:

1. manter o mesmo modelo lógico;
2. usar Alembic para versionar o esquema;
3. trocar IDs incrementais por `BIGINT` ou UUID conforme a necessidade;
4. revisar índices a partir das consultas reais;
5. adicionar constraints e transações para operações administrativas.

## Obra versus edição

No MVP, `books` representa uma obra canônica. Em um catálogo real, isso precisa evoluir porque o mesmo livro pode ter vários ISBNs, idiomas e edições. O desenho recomendado é:

- `book_works`: a obra lógica (ex.: *Duna* de Frank Herbert);
- `book_editions`: edição física/digital, ISBN, idioma e número de páginas;
- `book_identifiers`: OLID, Google Books ID, ISBN-10/13 etc.;
- histórico do usuário ligado a `book_works`, evitando considerar outra edição da mesma obra como “livro nunca lido”.

Essa separação é uma das primeiras mudanças recomendadas antes de importar milhões de registros.

