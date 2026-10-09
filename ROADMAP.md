# Roadmap geral — BookClub

## Fase 1 — MVP local (estado atual)

- Cadastro/login e perfil de leitura.
- Preferências de temas e histórico de livros lidos.
- Clubes públicos e privados com host/membros.
- Modos de tema: livre, fixo e baseado nas preferências dos membros.
- Cálculo que elimina livros já lidos por qualquer membro.
- Releitura quando todos os livros elegíveis já foram lidos.
- Livro por ciclo mensal e progresso individual em páginas.
- Histórico de ciclos do clube.

## Fase 2 — Catálogo e experiência

- Integração com Open Library e/ou Google Books.
- Separação conceitual de obra e edição para não duplicar leituras por ISBN.
- Busca paginada, capas reais e autocomplete.
- Convites por link, solicitações de entrada e administração de membros.
- Votação opcional entre finalistas do algoritmo.
- Estatísticas de leitura do usuário e do clube.

## Fase 3 — Persistência de produção

- PostgreSQL, Alembic e ambiente por configuração.
- Cache Redis apenas se o volume justificar.
- Busca full-text no PostgreSQL; motor dedicado somente se necessário.
- Testes de integração/E2E e pipeline CI.

## Fase 4 — Deploy

- Definir hospedagem do frontend/API e banco gerenciado.
- HTTPS, política de cookies/tokens, backups e observabilidade.
- Rate limiting e proteção de endpoints de autenticação.
- Importação incremental do catálogo e monitoramento de qualidade dos metadados.

