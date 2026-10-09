# Backend

API FastAPI responsável por autenticação, perfis, catálogo, clubes, cálculo do livro e progresso de leitura.

## Organização

```text
backend/app/
├─ main.py           inicialização e rotas
├─ config.py         caminhos/configuração local
├─ db.py             conexão SQLite
├─ security.py       senha e sessões
├─ deps.py           dependências de autenticação
├─ schemas.py        contratos de entrada
├─ routers/          endpoints por domínio
└─ services/         regras de negócio, incluindo seleção de livro
```

Com o servidor ativo, a documentação automática da API fica em `http://127.0.0.1:8000/docs`.

