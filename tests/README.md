# Testes

Os testes atuais concentram-se na regra mais importante do produto: formação do pool de livros e fallback de releitura.

Também cobrem conclusão de leitura, inclusão no histórico e rollback em caso de falha.

## Arquivos

- `test_selection.py`: pool de livros, releitura e escolha manual pelo host (usa banco em memória).
- `test_completion.py`: conclusão de leitura, inclusão no histórico e rollback em caso de falha.
- `test_group_admin.py`: permissões de administração, remoção de membros e exclusão dos dados do clube (cliente HTTP da API + banco em memória).
- `test_skoob.py`: importação da estante do Skoob.
- `test_draw.mjs`: testes JavaScript do sorteio (requer Node.js; o aplicativo funciona sem ele).
- `test_open_library.py`: normalização dos resultados e mapeamento de temas do Open Library.
- `test_api_smoke.py`: health check, login de demonstração e prévia de seleção (usa `database/library.db`, com a conta demo).

## Execução

A partir da raiz do projeto, com as dependências de `requirements.txt` instaladas:

```bash
python -m pytest -q
```

Para os testes JavaScript:

```bash
node --test tests/test_draw.mjs
```

No Windows, para isolar do banco local, use `.\.venv311\Scripts\python.exe -m pytest tests/test_selection.py tests/test_completion.py tests/test_group_admin.py tests/test_open_library.py -q`.

O teste de fumaça depende da conta `ana@example.com`; mantenha `BOOKCLUB_SEED_DEMO=1` (padrão) ao rodá-lo.

