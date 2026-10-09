# Banco de dados

O desenvolvimento local usa SQLite em `database/library.db`. O arquivo é gerado por `init_db.py` e não deve ser versionado.

O esquema mantém entidades separadas para usuários, temas, livros, clubes, membros, ciclos mensais e progresso. As relações N:N ficam em tabelas associativas, evitando listas serializadas dentro de usuários ou grupos.

## Inicialização

```powershell
python .\database\init_db.py
```

Use `--reset` para recriar completamente a base local.

## Por que SQLite agora

É simples para desenvolvimento local e preserva SQL relacional. Em deploy, a troca recomendada é PostgreSQL, mantendo praticamente o mesmo desenho lógico e adicionando migrações.

