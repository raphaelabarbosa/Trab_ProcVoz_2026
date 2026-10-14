# Testes

Os testes atuais concentram-se na regra mais importante do produto: formação do pool de livros e fallback de releitura.

Também cobrem conclusão de leitura, inclusão no histórico e rollback em caso de falha. Para executar esses testes isolados do banco local:

```powershell
.\.venv311\Scripts\python.exe -m pytest tests/test_selection.py tests/test_completion.py tests/test_group_admin.py tests/test_open_library.py -q
node --test tests/test_draw.mjs
```

Os testes JavaScript precisam de Node.js; o aplicativo continua funcionando sem ele.

Os testes de administração usam um cliente HTTP da API e um banco em memória para verificar permissões, remoção de acesso e exclusão dos dados pertencentes ao clube.

Execute a partir da raiz:

```powershell
python -m pytest -q
```

