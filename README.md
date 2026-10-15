# BookClub — clube de leitura

Projeto local de um sistema de clubes de leitura. Usuários podem criar conta, registrar preferências e livros já lidos, criar ou entrar em clubes e acompanhar a leitura mensal de cada grupo.

## Rodar localmente

Na raiz do projeto, execute:

```powershell
.\run_local.ps1
```

O script prepara o ambiente Python quando necessário, inicializa o banco local e inicia o site em:

`http://127.0.0.1:8000`

Conta de demonstração:

- E-mail: `ana@example.com`
- Senha: `demo1234`

## Rodar no servidor (Docker)

```bash
docker compose up -d --build
docker compose logs tunnel | grep trycloudflare.com   # URL pública
```

- Nenhuma porta é publicada no host: o acesso externo passa por um Cloudflare Quick Tunnel (saída HTTPS), então o IP do servidor não é exposto.
- O endereço `*.trycloudflare.com` muda sempre que o container `tunnel` é recriado. Para um endereço fixo é necessário um domínio próprio (Cloudflare Tunnel nomeado).
- O banco fica no volume `bookclub-data` (`/data/library.db`) e a conta demo não é criada (`BOOKCLUB_SEED_DEMO=0`). Evite `docker compose down -v`, que apaga o volume.
- Quick Tunnels são sem SLA e indicados para demonstração.

## Estrutura

```text
Trab_ProcVoz_2026/
├─ backend/        API e regras de negócio
│  └─ app/         aplicação FastAPI, rotas e serviços
├─ database/       inicialização, esquema e seed SQLite
├─ frontend/       interface web e módulos JavaScript
├─ tests/          testes automatizados do projeto
├─ docs/
│  ├─ academic/    relatório e apresentação
│  └─ planning/    diagramas e planejamento funcional
├─ requirements.txt
├─ run_local.ps1   inicialização local
└─ ROADMAP.md      evolução geral do projeto
```

O índice de documentação está em `docs/README.md`. Guias específicos de API, arquitetura, regras do produto e banco permanecem junto às áreas correspondentes.

## Funcionalidades do MVP

- Cadastro e login.
- Preferências de temas e histórico de livros lidos.
- Clubes públicos e privados com host e membros.
- Tema livre, tema fixo ou tema baseado nos gostos do grupo.
- Seleção de livro removendo obras já lidas por qualquer membro.
- Releitura quando não houver livro inédito elegível.
- Ciclos mensais de leitura.
- Progresso individual por páginas visível aos participantes.
- Perfil com filtro de livros lidos por tema.

## Stack local

- Frontend: HTML, CSS e JavaScript modular.
- Backend: FastAPI/Python.
- Banco: SQLite.
- Testes: pytest.
