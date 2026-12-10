# Frontend

Interface web local feita com HTML, CSS e JavaScript em módulos ES. A opção sem framework deixa o primeiro protótipo simples de rodar e fácil de estudar; a API já está separada para permitir migrar a interface para React/Vue depois sem alterar as regras do backend.

## Telas implementadas

- Login e cadastro com preferências/livros lidos opcionais.
- Dashboard com meus clubes e descoberta de clubes públicos.
- Criação de clube público/privado e escolha do modo de tema.
- Página do clube com membros, livro do ciclo e progresso de todos.
- Área do host para pré-visualizar o cálculo e definir o livro.
- Perfil com edição das preferências e histórico filtrável por tema.
- Importação da estante de livros lidos do Skoob diretamente pelo perfil.

## Comportamento da interface

- Capas externas ficam contidas no cartão e usam uma capa textual quando a imagem falha.
- Controles têm foco visível, resposta imediata ao toque e animações reduzidas conforme a preferência do sistema.
- No celular, modais respeitam a altura visível, campos mantêm tamanho legível e áreas seguras são consideradas.

A autenticação usa armazenamento de sessão do navegador. Assim, uma nova sessão abre no login; depois de autenticar, recarregar a mesma aba mantém a sessão ativa até ela ser encerrada.

## Organização

```text
frontend/
├─ index.html        página única
├─ styles.css        estilos e componentes básicos
├─ editorial.css     refinamentos visuais e responsivos
└─ js/
   ├─ app.js         inicialização, navegação e eventos principais
   ├─ autocomplete.js  busca e sugestões de livros externos
   ├─ api.js         todas as chamadas HTTP
   ├─ draw.js        lógica do sorteio de livros
   ├─ state.js       estado compartilhado
   ├─ ui.js          componentes e helpers de interface
   └─ views/         telas: auth, dashboard, explore, group, profile e help
```

O frontend é servido como arquivos estáticos pelo próprio FastAPI, na mesma origem da API.
