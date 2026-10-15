# Segurança e integrações

Auditoria realizada em 14/10/2026 sobre o backend FastAPI, frontend JavaScript, banco SQLite e integrações com Open Library e Skoob.

## Controles existentes

- Senhas são armazenadas com PBKDF2-HMAC-SHA256, salt aleatório e comparação em tempo constante.
- Tokens de sessão são aleatórios e somente o hash SHA-256 é persistido no banco.
- O frontend mantém a sessão em `sessionStorage`, evitando persistência entre sessões completas do navegador.
- Consultas SQL usam parâmetros para valores fornecidos por usuários; os trechos dinâmicos restantes são montados a partir de lógica interna.
- O backend não habilita CORS amplo e o frontend consome a API na mesma origem.
- O token do Skoob é usado somente durante a importação e não é salvo no banco.
- As integrações externas usam destinos fixos em HTTPS: Open Library e API do Skoob.

## Correções aplicadas

- Logout agora revoga a sessão correspondente no servidor antes de limpar o navegador.
- A busca no Open Library exige autenticação, evitando que a API pública seja usada como proxy anônimo de consultas externas.
- Entradas de login e código de convite receberam limites explícitos de tamanho.
- Novos códigos de convite passaram de 32 para 64 bits de entropia.
- Respostas recebem CSP, `X-Content-Type-Options`, `X-Frame-Options` e `Referrer-Policy`.
- Mensagens de erro exibidas via `innerHTML` são escapadas antes da renderização.
- A integração com o Skoob preserva exatamente o cabeçalho `Authorization` copiado do navegador, inclusive quando contém `Bearer`.
- A paginação do Skoob tem limite e interrompe respostas repetidas, evitando loop indefinido em caso de comportamento inesperado da API.

## Riscos residuais e recomendações para produção

- Não existe rate limiting. Login, entrada por código e integrações externas devem receber limitação por IP/usuário antes de exposição pública.
- O endpoint de importação do Open Library ainda recebe metadados do livro enviados pelo cliente. Para um ambiente não confiável, o backend deve buscar novamente o livro pelo identificador antes de persistir os dados.
- HTTPS depende do servidor ou proxy usado no deploy. O token de sessão e o token temporário do Skoob nunca devem trafegar em HTTP fora do ambiente local.
- A CSP ainda permite estilos inline e imagens HTTPS de qualquer origem para manter compatibilidade com a interface e capas atuais. Em produção, restrinja esses domínios conforme o catálogo final.
- As credenciais de demonstração (`ana@example.com` / `demo1234`) devem permanecer apenas em ambiente de desenvolvimento.
- A integração do Skoob depende de uma API e de um token de sessão do próprio site; mudanças no Skoob podem exigir atualização do parser ou do endpoint.
- SQLite é adequado ao protótipo local. Para múltiplos usuários simultâneos em produção, use um banco com concorrência e operação adequadas, como PostgreSQL.

## Limpeza e organização

- Caches gerados (`.pytest_cache` e `__pycache__`) foram removidos do workspace e já permanecem ignorados pelo Git.
- O antigo diretório `Plan/` foi consolidado em `docs/planning/` para manter diagramas e planejamento junto da documentação.
- Nenhum arquivo de código-fonte foi removido sem evidência clara de que estava sem uso.
