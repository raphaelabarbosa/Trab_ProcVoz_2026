# Testes

Os testes atuais concentram-se na regra mais importante do produto: formação do pool de livros e fallback de releitura.

Também cobrem conclusão de leitura, inclusão no histórico e rollback em caso de falha.

## Arquivos

- `test_selection.py`: pool de livros, releitura e escolha manual pelo host (usa banco em memória).
- `test_completion.py`: conclusão de leitura, inclusão no histórico e rollback em caso de falha.
- `test_group_admin.py`: permissões de administração, remoção de membros e exclusão dos dados do clube (cliente HTTP da API + banco em memória).
- `test_skoob.py`: importação da estante do Skoob.
- `test_draw.mjs`: testes JavaScript do sorteio (requer Node.js; o aplicativo funciona sem ele).
- `test_autocomplete.mjs`: navegação e atualização das sugestões de livros externos.
- `test_state.mjs`: limpeza do estado de seleção e da sessão.
- `test_open_library.py`: normalização dos resultados e mapeamento de temas do Open Library.
- `test_api_smoke.py`: health check, login de demonstração e prévia de seleção (usa o banco indicado em `BOOKCLUB_DB_PATH`, com a conta demo; no Docker é um arquivo temporário).
- `test_demo_seed.py`: perfil de apresentação, dados associados e repetibilidade do seed.

## Execução

### Docker (recomendado, não exige Python/Node no host)

Na raiz do projeto:

```bash
docker compose --profile test run --rm --build tests
```

Roda `pytest` e os testes JavaScript (`node --test`) em um contêiner descartável, com banco temporário. Não afeta o banco de produção nem o túnel.

### Local

Com as dependências de `requirements.txt` instaladas:

```bash
python -m pytest -q
```

Os testes não acessam a internet: o `conftest.py` substitui a busca do Open Library por uma resposta vazia, tornando a suíte rápida e determinística.

Para os testes JavaScript:

```bash
node --test tests/*.mjs
```

No Windows, para isolar do banco local, use `.\.venv311\Scripts\python.exe -m pytest tests/test_selection.py tests/test_completion.py tests/test_group_admin.py tests/test_open_library.py -q`.

O teste de fumaça depende da conta `ana@example.com`; mantenha `BOOKCLUB_SEED_DEMO=1` (padrão) ao rodá-lo.

### Navegador

Com Chrome instalado, rode o teste de ponta a ponta com um banco temporário:

```bash
python -m pip install playwright
python -m tests.smoke_browser
```

O teste cobre chat em duas sessões, calendário, presença, exportação, convites e lista **Quero ler**. As respostas externas do Open Library e do Skoob são simuladas para tornar o teste repetível.

