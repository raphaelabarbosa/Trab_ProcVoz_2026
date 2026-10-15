# BookClub — clube de leitura

Projeto local de um sistema de clubes de leitura. Usuários podem criar conta, registrar preferências e livros já lidos, criar ou entrar em clubes e acompanhar a leitura mensal de cada grupo.

## Rodar localmente

Pré-requisito: **Python 3.11** instalado. Se ainda não tiver essa versão, instale pelo PowerShell:

```powershell
winget install --exact --id Python.Python.3.11
```

Após a instalação, abra um novo terminal. Na raiz do projeto, execute:

```powershell
.\run_local.ps1
```

Se o Python estiver instalado em um local personalizado, informe o executável:

```powershell
.\run_local.ps1 -PythonPath 'C:\caminho\python.exe'
```

Os aliases `python` e `py` da Microsoft Store, sozinhos, não significam que o Python está instalado.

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

### Atualizar o site a partir do GitHub

```bash
./scripts/deploy.sh
```

Faz `git pull --ff-only`, roda os testes e reconstrói só o container `app` (o túnel e a URL pública não mudam; o banco é preservado). Se os testes falharem, o site no ar não é alterado. Opções: `--skip-tests`, `--no-pull` (só republica o código local) e `--branch NOME`. Recusa-se a rodar se houver alterações locais não commitadas.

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
│  ├─ planning/    diagramas e planejamento funcional
│  └─ SECURITY.md  auditoria de segurança e integrações externas
├─ Dockerfile          imagem da aplicação (API + frontend estático)
├─ docker-compose.yml  serviços `app` e `tunnel`
├─ requirements.txt    dependências Python
├─ run_local.ps1       inicialização local (Windows)
└─ ROADMAP.md          evolução geral do projeto
```

O índice de documentação está em [`docs/README.md`](./docs/README.md). Guias específicos de API, arquitetura, regras do produto e banco permanecem junto às áreas correspondentes:

- [`backend/README.md`](./backend/README.md), [`backend/API.md`](./backend/API.md), [`backend/ARCHITECTURE.md`](./backend/ARCHITECTURE.md), [`backend/PRODUCT_RULES.md`](./backend/PRODUCT_RULES.md)
- [`database/README.md`](./database/README.md), [`database/DATABASE_DESIGN.md`](./database/DATABASE_DESIGN.md), [`database/CATALOG_STRATEGY.md`](./database/CATALOG_STRATEGY.md)
- [`frontend/README.md`](./frontend/README.md) e [`tests/README.md`](./tests/README.md)

## Variáveis de ambiente

| Variável | Padrão | Função |
|---|---|---|
| `BOOKCLUB_DB_PATH` | `database/library.db` | Caminho do arquivo SQLite. |
| `BOOKCLUB_SEED_DEMO` | `1` | Use `0` para não criar as contas/clube de demonstração. |

## Testes

```bash
docker compose --profile test run --rm --build tests   # Python + JavaScript, sem instalar nada no host
```

Detalhes e execução local em [`tests/README.md`](./tests/README.md).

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
- Catálogo externo: Open Library (busca sob demanda).
- Testes: pytest.
- Deploy: Docker Compose + Cloudflare Quick Tunnel.
