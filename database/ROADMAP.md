# Roadmap do banco

## Agora

- SQLite local e esquema relacional normalizado.
- Seed apenas de temas e contas de demonstração; livros entram pelas integrações do catálogo.
- Índices para busca por e-mail, associação de temas e membros.
- Busca sob demanda no Open Library e importação seletiva para o catálogo local.
- Deduplicação básica por Open Library ID e ISBN.

## Próximas etapas

- Migrar para PostgreSQL e usar Alembic para migrações versionadas.
- Adicionar busca textual otimizada (`pg_trgm` ou full-text search).
- Evoluir a integração do Open Library com cache, paginação e limites de requisição.
- Guardar apenas metadados normalizados e IDs externos; capas podem ficar em CDN/cache.
- Criar jobs de deduplicação por ISBN/OLID/Google Books ID.
- Adicionar observabilidade e backup antes do deploy.

