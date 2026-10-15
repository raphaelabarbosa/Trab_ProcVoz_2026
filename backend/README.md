# Backend

API FastAPI responsável por autenticação, perfis, catálogo, clubes, cálculo do livro e progresso de leitura.

## Organização

```text
backend/app/
├─ main.py           inicialização e rotas
├─ config.py         caminhos/configuração (`BOOKCLUB_DB_PATH`)
├─ db.py             conexão SQLite
├─ security.py       hash de senha e sessões
├─ deps.py           dependências de autenticação
├─ schemas.py        contratos de entrada
├─ routers/          endpoints por domínio (auth, users, books, groups)
└─ services/
   ├─ selection.py   cálculo do pool e escolha do livro
   ├─ open_library.py busca e normalização de livros do Open Library
   └─ skoob.py       importação da estante `Lidos` do Skoob
```

As integrações externas ficam isoladas em `services/`. O `skoob.py` usa o token da sessão do próprio usuário apenas durante a requisição; o token não é persistido no banco.

O `main.py` também serve o frontend estático e cria o banco na primeira execução, caso ele não exista.

## Documentação relacionada

- [`API.md`](./API.md): endpoints do MVP.
- [`ARCHITECTURE.md`](./ARCHITECTURE.md): camadas e fluxo de seleção.
- [`PRODUCT_RULES.md`](./PRODUCT_RULES.md): regras funcionais.
- [`ROADMAP.md`](./ROADMAP.md): próximas etapas.

## Execução

- Local: `.\run_local.ps1` (veja o README da raiz).
- Docker: `docker compose up -d --build`; a API escuta na porta 8000 apenas dentro da rede do Compose.

Com o servidor ativo, a documentação automática da API fica em `/docs`.
