# Banco de dados

O desenvolvimento local usa SQLite em `database/library.db`. O arquivo é gerado por `init_db.py` e não deve ser versionado.

## Arquivos

- `schema.sql`: esquema relacional.
- `themes.sql`: temas adicionados tanto na criação quanto na migração do banco.
- `seed.sql`: catálogo inicial.
- `init_db.py`: cria o banco, aplica esquema/seed e, opcionalmente, as contas e os dados de demonstração, incluindo o perfil de apresentação `apresentacao@example.com` (senha `demo1234`).

## Configuração

| Variável | Padrão | Função |
|---|---|---|
| `BOOKCLUB_DB_PATH` | `database/library.db` | Local do arquivo SQLite. |
| `BOOKCLUB_SEED_DEMO` | `1` | `0` omite contas, clubes e dados fictícios de demonstração. |

No Docker, o banco fica em `/data/library.db`, dentro do volume `bookclub-data`, e a demo é desativada. Não use `docker compose down -v`, pois isso apaga o volume.

O esquema mantém entidades separadas para usuários, temas, livros, clubes, membros, ciclos mensais e progresso. As relações N:N ficam em tabelas associativas, evitando listas serializadas dentro de usuários ou grupos.

## Inicialização

```powershell
python .\database\init_db.py
```

Use `--reset` para recriar completamente a base local. Sem `--reset`, executar o inicializador aplica as migrações e acrescenta os dados de demonstração sem apagar os dados atuais.

Documentos de apoio: [`DATABASE_DESIGN.md`](./DATABASE_DESIGN.md), [`CATALOG_STRATEGY.md`](./CATALOG_STRATEGY.md) e [`ROADMAP.md`](./ROADMAP.md).

## Por que SQLite agora

É simples para desenvolvimento local e preserva SQL relacional. Em deploy, a troca recomendada é PostgreSQL, mantendo praticamente o mesmo desenho lógico e adicionando migrações.

