# BookClub — clube de leitura

Projeto local de um sistema de clubes de leitura. Usuários podem criar conta, registrar preferências e livros já lidos, criar ou entrar em clubes e acompanhar a leitura mensal de cada grupo.

## Rodar localmente

Pré-requisito: **Python 3.11** instalado. Se ainda não tiver essa versão, instale pelo PowerShell:

- **Windowns**

```powershell
winget install --exact --id Python.Python.3.11
```

Após a instalação, abra um novo terminal. Na raiz do projeto, execute:

```powershell
.\run_local.ps1
```
- **linux**
sudo apt install python3.11 python3.11-venv
./run_local.sh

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

Perfil para apresentação (dados e interações fictícios):

- E-mail: `apresentacao@example.com`
- Senha: `demo1234`
- Inclui três clubes de exemplo, com os modos Preferências, Fixo e Livre, membros, livros e avaliações no histórico, conversa, enquete e eventos.
- Para apresentar: abra **Clube de Processamento de Voz** para mostrar conversa, enquete, calendário e progresso; no perfil há cinco livros lidos e duas avaliações. Os clubes **Clube da UFRJ** e **Leituras Diversas** demonstram os modos Fixo e Livre.

Para adicionar esse perfil a um banco local já existente, sem apagar os dados atuais, execute na raiz:

```powershell
python .\database\init_db.py
```

## Rodar no servidor (Docker)

```bash
docker compose up -d --build
docker compose logs tunnel | grep trycloudflare.com   # URL pública
```
### Levar os dados do banco local para o servidor

O banco não vai pelo GitHub (contém contas e senhas). Para o servidor ficar com os mesmos dados do local:

```powershell
python .\scripts\export_db.py          # no seu computador: gera database/library-export.db
scp .\database\library-export.db usuario@servidor:~/library-export.db
```

```bash
./scripts/import_db.sh ~/library-export.db   # no servidor: substitui o banco (com backup do anterior)
```

### Atualizar o site a partir do GitHub

```bash
./scripts/deploy.sh
```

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
| `BOOKCLUB_EVENT_TIMEZONE` | `America/Sao_Paulo` | Fuso usado para interpretar eventos antigos ou criados pela API sem fuso informado. |

## Testes

```bash
docker compose --profile test run --rm --build tests   # Python + JavaScript, sem instalar nada no host
```

Detalhes e execução local em [`tests/README.md`](./tests/README.md).

## Funcionalidades do MVP

- Cadastro e login.
- Preferências de temas e histórico de livros lidos.
- Clubes públicos e privados com host e membros.
- Chat com enquetes criadas pelo host, com votação simples ou múltipla.
- Calendário de eventos do clube com presença, edição, cancelamento, exportação `.ics` e próximos encontros na página inicial.
- Convites por link ou código para clubes privados.
- Lista pessoal **Quero ler**, com remoção automática ao marcar o livro como lido.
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
- Catálogo externo: Open Library para busca sob demanda e Skoob para importação de livros lidos.
- Testes: pytest.
- Deploy: Docker Compose + Cloudflare Quick Tunnel.
