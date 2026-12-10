# Arquitetura

## Visão geral

O MVP usa três camadas independentes:

1. **Frontend** — interface e estado de tela. Não conhece SQL nem implementa a regra de seleção.
2. **Backend** — API, autorização e regras do domínio. É a fonte de verdade para clubes, ciclos e progresso.
3. **Database** — persistência relacional de usuários, catálogo, histórico e relações entre membros.

No modo local, o FastAPI também serve os arquivos estáticos do frontend, então basta iniciar um processo. Essa conveniência não impede separar frontend e API no deploy.

```text
Browser
   |
   | HTTP / JSON
   v
FastAPI
   |-- auth / perfis
   |-- catálogo
   |-- clubes
   |-- serviço de seleção
   |
   v
SQLite (local) -> PostgreSQL (produção)
```

## Módulos do backend

- `routers/auth.py`: cadastro e login.
- `routers/users.py`: perfil, preferências e livros lidos.
- `routers/books.py`: catálogo e temas.
- `routers/groups.py`: clubes, ciclos e progresso.
- `routers/group_helpers.py`: consultas de apoio, permissões e montagem dos dados de clubes e ciclos.
- `services/selection.py`: cálculo de tema, filtragem e escolha do livro.
- `security.py`: hash de senha e sessão local.
- `db.py`: abertura padronizada da conexão.

## Fluxo do cálculo do livro

1. Confirma que o usuário solicitante é host.
2. Resolve o universo temático do clube:
   - **livre:** catálogo inteiro;
   - **fixo:** livros associados a pelo menos um dos temas definidos pelo host;
   - **preferências:** um tema presente nas preferências de pelo menos um membro, priorizando temas ainda não usados recentemente.
3. Busca todos os livros elegíveis daquele universo.
4. Monta a união dos livros lidos por **qualquer** membro atual do clube.
5. Subtrai essa união da lista elegível.
6. Se restarem livros, escolhe entre os inéditos para o grupo.
7. Se a lista zerar, sinaliza `reread_required=true` e escolhe uma releitura dentro do universo temático.
8. Cria o ciclo e inicializa o progresso de todos os membros em zero páginas.

O frontend sempre pede uma prévia antes da escolha para tornar o resultado explicável ao host.

