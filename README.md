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

## Estrutura

```text
Trab_ProcVoz_2026/
├─ frontend/       interface web
├─ backend/        API e regras de negócio
├─ database/       SQLite, esquema e seed
├─ tests/          testes automatizados
├─ docs/           relatório e material acadêmico
├─ Plan/           diagramas e planejamento funcional
├─ run_local.ps1   inicialização local
└─ ROADMAP.md      evolução geral do projeto
```

Cada pasta principal possui um `README.md` explicando sua função e um `ROADMAP.md` com as próximas etapas daquela área.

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
