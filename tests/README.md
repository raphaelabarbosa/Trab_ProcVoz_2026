# Testes

Os testes atuais concentram-se na regra mais importante do produto: formação do pool de livros e fallback de releitura.

## Arquivos

- `test_selection.py`: pool de livros, releitura e escolha manual pelo host (usa banco em memória).
- `test_open_library.py`: normalização dos resultados e mapeamento de temas do Open Library.
- `test_api_smoke.py`: health check, login de demonstração e prévia de seleção (usa `database/library.db`, com a conta demo).

## Execução

A partir da raiz do projeto, com as dependências de `requirements.txt` instaladas:

```bash
python -m pytest -q
```

O teste de fumaça depende da conta `ana@example.com`; mantenha `BOOKCLUB_SEED_DEMO=1` (padrão) ao rodá-lo.

