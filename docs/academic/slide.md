---
marp: true
theme: default
paginate: true

---

# BookClub

## Plataforma para clubes do livro

**Trabalho de Processamento de Voz — 2026.1**

Raphaela Barbosa · Pedro Cintra · Enzo Sampaio

**Professor:** Fernando Gil

15/10/2026

---

## O problema

- Escolher o próximo livro consome tempo.
- Integrantes podem já ter lido o livro escolhido.
- Preferências diferentes dificultam a decisão.

**Desafio:** como escolher automaticamente um livro que respeite as preferências do grupo e evite leituras repetidas?

---

## Nossa solução

Uma plataforma web para organizar clubes do livro.

- Criação de clubes públicos e privados.
- Cadastro de preferências e histórico de leitura.
- Sorteio automatizado de livros.
- Acompanhamento do progresso dos integrantes.

---

## Papéis e permissões

| Host | Membro |
|---|---|
| Cria e configura o clube | Entra no clube |
| Sorteia e confirma o livro | Atualiza o progresso |
| Encerra ciclos de leitura | Acompanha o grupo |
| Gerencia membros e clube | Mantém seu histórico pessoal |

---

## Planejamento inicial

O planejamento começou com a definição dos usuários, das funcionalidades e das regras de seleção.

- Cadastro, login, preferências e histórico.
- Criação de clubes e gerenciamento de membros.
- Definição dos modos de seleção dos livros.

![Diagrama inicial de usuários e clubes](./img/Plan1.png)

---

## Planejamento do algoritmo

O fluxo inicial definiu como o sistema selecionaria o próximo livro.

1. Definir o tema da leitura.
2. Listar os livros disponíveis.
3. Excluir os livros já lidos pelos integrantes.
4. Sortear entre os candidatos restantes.

**Exceção:** se não houver livros inéditos, permitir uma releitura.

![Fluxograma inicial do algoritmo](./img/Plan2.png)

---

## Planejamento da interface

Os primeiros esboços definiram as principais telas e funcionalidades.

- Login e perfil do usuário.
- Preferências e histórico de leitura.
- Criação e entrada em clubes.
- Página do clube e acompanhamento do ciclo atual.
- Área exclusiva do Host para realizar o sorteio.

![Esboço inicial das telas](./img/Plan3.png)

---

## Arquitetura da aplicação

A aplicação separa interface, lógica de negócio e persistência.

```text
Navegador
    ↓
FastAPI — regras e operações
    ↓
SQLite — persistência dos dados
```

- **Frontend:** interface web.
- **Backend:** API e regras de negócio.
- **Banco:** armazenamento dos dados.

---

## Tecnologias utilizadas

- **Backend:** Python e FastAPI
- **Banco de dados:** SQLite
- **Frontend:** HTML, CSS e JavaScript
- **Catálogo:** Open Library API
- **Infraestrutura:** Docker, Tailscale e Cloudflare Tunnel
- **Testes:** pytest e Node.js

---

## Modelagem do banco de dados

O SQLite organiza os dados em tabelas relacionadas por chaves estrangeiras.

- **Usuários:** contas, sessões e preferências.
- **Catálogo:** livros e temas.
- **Clubes:** grupos, integrantes e configurações.
- **Leituras:** ciclos, progresso e histórico pessoal.

A modelagem preserva o histórico dos clubes e permite acompanhar cada integrante.

![Diagrama entidade-relacionamento do BookClub](./img/Banco.png)

---

## Histórico de leitura

O histórico ajuda a evitar a seleção de livros já lidos.

**Três formas de registro:**

1. Cadastro manual pelo catálogo.
2. Importação do Skoob.
3. Registro automático ao concluir uma leitura do clube.

Os registros podem ser filtrados por tema.

---

## Como funciona o sorteio?

1. **Tema:** fixo, baseado nas preferências ou livre.
2. **Catálogo:** reúne livros locais e da Open Library.
3. **Filtro:** exclui livros já lidos pelos integrantes.
4. **Sorteio:** escolhe aleatoriamente um candidato.
5. **Releitura:** se não houver opções inéditas, o sistema informa a situação.

---

## Modo padrão de seleção

O sistema considera as preferências e o histórico do clube.

- Considera temas de interesse de pelo menos um membro.
- Prioriza temas nunca utilizados ou usados há mais tempo.
- Em caso de empate, favorece o tema com mais apoiadores.
- Explica o motivo da escolha na interface.

---

## Ciclos de leitura

Cada livro confirmado inicia um novo ciclo.

- Cada ciclo possui um identificador próprio.
- Cada membro registra sua página atual.
- O Host pode sortear novamente antes de confirmar.
- Um novo ciclo pode começar no mesmo mês.
- Os ciclos anteriores permanecem no histórico.

---

## Catálogo e interface

**Catálogo**
- Ampliação sob demanda via Open Library.
- Normalização dos dados e prevenção de duplicatas.
- Capas armazenadas por link.

**Interface**
- Login e painel de clubes.
- Página do clube e perfil.
- Sorteio com gerador aleatório criptograficamente seguro no navegador.

---

## Segurança e testes

**Segurança**
- Senhas protegidas com PBKDF2 e salt.
- Tokens de sessão armazenados em hash.
- Consultas SQL parametrizadas.
- Cabeçalhos de segurança, incluindo CSP.
- Token do Skoob não é salvo.

**Testes**
- API e seleção de livros.
- Conclusão e administração dos clubes.
- Integrações com Open Library e Skoob.
- Banco descartável em container.

---

## Hospedagem e Docker

**Infraestrutura**
- Servidor Ubuntu particular.
- Acesso SSH via Tailscale.
- Docker Compose para aplicação e túnel Cloudflare.
- Volume persistente para os dados.

**Desafio:** incompatibilidade do Docker mais recente com o ambiente LXC.

**Solução:** instalação de uma versão anterior compatível.

---

## Limitações e melhorias futuras

**Limitações**
- Integração com Skoob baseada em API não oficial.
- Integração com Goodreads não implementada.

**Funcionalidades**
- Enquetes, avaliações e competição de leitura.
- Convites por link e votação entre finalistas.
- Seleção de múltiplas categorias.

**Evolução técnica**
- Separação entre obras e edições.
- Migração para PostgreSQL.
- Integração contínua e limitação de requisições.

---

# Obrigado!
