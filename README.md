# Clube do Livro

Aplicação de clubes de leitura com API FastAPI, interface estática e banco MySQL 8.

## Executar com Docker Compose

Na pasta do projeto:

```sh
docker compose up --build
```

A interface fica disponível em `http://localhost` e a documentação da API em
`http://localhost/api/docs`. A pasta `init/` contém o esquema usado na criação
original do banco. Alterações posteriores e dados iniciais ficam em
`migrations/`, para que possam ser aplicados explicitamente a bancos existentes.

Os valores padrão do Compose são somente para desenvolvimento local. Defina
`MYSQL_ROOT_PASSWORD`, `MYSQL_USER` e `MYSQL_PASSWORD` no ambiente antes de
iniciar em qualquer ambiente compartilhado ou publicado.

O Compose mantém os dados no volume `db_data`. Os scripts de `init/` são
executados somente quando o volume MySQL é criado pela primeira vez; alterar os
scripts não migra automaticamente um banco já inicializado.

### Atualizar um banco já inicializado

Faça backup antes de migrar:

```sh
docker compose exec -T db sh -c \
  'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' \
  > backup-book-club.sql
```

A migração `001` foi feita para o esquema MySQL original deste projeto. Execute-a
uma única vez e só depois aplique o catálogo inicial:

```sh
docker compose exec -T db sh -c \
  'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' \
  < migrations/001-upgrade-existing-schema.sql

docker compose exec -T db sh -c \
  'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' \
  < migrations/002-seed-catalog.sql

Após as migrações, reinicie a API para ela consultar o esquema atualizado:

```sh
docker compose restart api
```
```

`002-seed-catalog.sql` pode ser executada novamente sem duplicar os gêneros,
livros e relações semeados. `001-upgrade-existing-schema.sql` não é idempotente:
não a execute novamente depois de concluída. A migração adiciona salt de senha
vazio aos usuários já existentes; hashes antigos sem salt não podem ser
convertidos para o formato atual, então essas contas precisarão redefinir a senha.

Se o serviço `db` aparecer como `unhealthy` logo na primeira inicialização,
aguarde o período de inicialização do MySQL e confira `docker compose logs db`.
O healthcheck tem um período inicial maior para acomodar a criação de um volume
MySQL novo em máquinas mais lentas.

## Executar a API localmente

Instale `backend/requirements.txt`, disponibilize um MySQL com o esquema de
`init/01-squema.sql`, aplique as migrações na ordem e configure `DATABASE_URL`,
por exemplo:

```sh
DATABASE_URL=mysql://bookclub_app:app123@localhost:3306/book_club \
  uvicorn backend.main:app --reload
```

## Organização do banco

As tabelas normalizadas atuais (`User`, `Genres`, `Author`, `Publisher`,
`Books`, `Club`, ciclos, convites e confirmações) permanecem como base. O
esquema completa essa modelagem com páginas, ISBN e metadados de livros,
preferências e histórico de leitura, sessões, progresso e os campos necessários
à seleção de ciclos. Views de compatibilidade criadas pela migração `001`
traduzem os nomes das entidades para as consultas da API; autores continuam
normalizados em `Author` e `Book_Authors`.