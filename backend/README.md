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
└─ services/         regras de negócio e integrações externas
```

As integrações externas ficam isoladas em `services/`: `open_library.py` cuida da busca/importação do catálogo e `skoob.py` consulta a estante `Lidos` do Skoob usando o token da sessão do próprio usuário. O token é usado somente durante a requisição e não é persistido no banco.

Com o servidor ativo, a documentação automática da API fica em `http://127.0.0.1:8000/docs`.
