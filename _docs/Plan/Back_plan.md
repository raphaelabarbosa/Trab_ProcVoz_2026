# Backend da plataforma de clubes de leitura 

A estrutura está dividida em **4 módulos principais**, com seus
endpoints e responsabilidades. 

## Visão geral dos 4 módulos

1.  **Usuários e perfis:** contas, autenticação, edição de perfil,
    interesses e histórico pessoal de leitura.
2.  **Clubes:** criação, privacidade, membros, convites, leitura atual,
    confirmações e histórico do clube.
3.  **Catálogo de livros e temas:** cadastro e consulta de livros,
    metadados e temas associados às obras.
4.  **Sorteio de livros:** filtragem dos livros elegíveis, seleção
    aleatória e registro do resultado.

## Endpoints

Todos os endpoints apresentados a seguir usam o prefixo `/api/v1`.

### Convenções HTTP

-   `GET`: consultar informações.
-   `POST`: criar um recurso ou executar uma ação.
-   `PUT`: substituir uma lista ou definir o estado de um recurso.
-   `PATCH`: atualizar parcialmente um recurso.
-   `DELETE`: remover um recurso ou vínculo.

------------------------------------------------------------------------

## 1. Módulo de usuários e perfis

**Objetivo:** gerenciar as contas dos usuários, seus dados pessoais,
interesses e histórico de livros lidos.

### O que deve ser implementado

1.  Cadastro de usuários.
2.  Login e logout.
3.  Autenticação das requisições protegidas.
4.  Consulta e edição do perfil.
5.  Consulta dos interesses atuais do usuário.
6.  Adição de interesses individualmente.
7.  Remoção de interesses individualmente.
8.  Substituição da lista completa de interesses.
9.  Consulta do histórico pessoal de livros lidos.
10. Registro de um livro como lido.
11. Remoção ou correção de um registro de leitura.
12. Validação dos dados e proteção das informações pessoais.

### 1.1. Cadastro, autenticação e perfil

  -----------------------------------------------------------------------
  Método e endpoint                   Significado
  ----------------------------------- -----------------------------------
  `POST /auth/register`               Cadastra um usuário. Pode receber
                                      nome, e-mail, senha e interesses
                                      iniciais.

  `POST /auth/login`                  Autentica o usuário e inicia uma
                                      sessão.

  `POST /auth/logout`                 Encerra a sessão, conforme o
                                      mecanismo de autenticação adotado.

  `GET /users/me`                     Consulta os dados do perfil do
                                      usuário autenticado.

  `PATCH /users/me`                   Atualiza parcialmente os dados do
                                      perfil, como nome ou foto.
  -----------------------------------------------------------------------

### 1.2. Gerenciamento dos interesses

  ----------------------------------------------------------------------------
  Método e endpoint                        Significado
  ---------------------------------------- -----------------------------------
  `GET /users/me/interests`                Lista todos os interesses atuais do
                                           usuário.

  `PUT /users/me/interests`                Substitui a lista completa de
                                           interesses pela lista enviada.

  `POST /users/me/interests/{topicId}`     Adiciona um tema específico aos
                                           interesses do usuário.

  `DELETE /users/me/interests/{topicId}`   Remove um tema específico dos
                                           interesses do usuário.
  ----------------------------------------------------------------------------

### 1.3. Histórico pessoal de leitura

  ----------------------------------------------------------------------------
  Método e endpoint                        Significado
  ---------------------------------------- -----------------------------------
  `GET /users/me/read-books`               Consulta os livros que o usuário
                                           registrou como lidos.

  `PUT /users/me/read-books/{bookId}`      Registra um livro como lido ou
                                           mantém o registro existente.

  `DELETE /users/me/read-books/{bookId}`   Remove um registro de leitura
                                           adicionado por engano.
  ----------------------------------------------------------------------------

### Regras importantes

-   O usuário só pode editar seus próprios interesses e histórico.
-   Os interesses devem referenciar generos existentes
-   Um mesmo livro não deve aparecer duplicado no histórico de um
    usuário.
-   Alterar interesses deve afetar os próximos sorteios, mas não alterar
    sorteios anteriores.
-   Quando um membro confirmar que leu o livro de um clube, o backend
    deve atualizar seu histórico pessoal automaticamente.

------------------------------------------------------------------------

## 2. Módulo de clubes

**Objetivo:** gerenciar os clubes, sua visibilidade, os membros, as
permissões e os ciclos de leitura coletiva.

### O que deve ser implementado

1.  Criação e configuração dos clubes.
2.  Definição de clube aberto ou privado.
3.  Listagem de clubes abertos.
4.  Consulta dos clubes dos quais o usuário participa.
5.  Solicitações de entrada e aprovação ou rejeição pelo anfitrião.
6.  Criação e aceitação de convites.
7.  Listagem e gerenciamento dos membros.
8.  Definição dos papéis de anfitrião (*host*) e membro.
9.  Edição das informações do clube pelo host
10. Remoção de membros e saída voluntária.
11. Consulta do livro que está sendo lido atualmente.
12. Conclusão ou cancelamento de uma leitura coletiva.
13. Confirmação individual de leitura pelos membros.
14. Atualização do histórico pessoal após a confirmação.
15. Consulta do histórico de leituras do clube.
16. Controle de acesso aos clubes privados.

### 2.1. Criação e consulta de clubes

  -----------------------------------------------------------------------
  Método e endpoint                   Significado
  ----------------------------------- -----------------------------------
  `POST /clubs`                       Cria um clube. O usuário que o cria
                                      torna-se o anfitrião.

  `GET /clubs`                        Lista os clubes dos quais o usuário
                                      autenticado participa.

  `GET /clubs/open`                   Lista os clubes abertos disponíveis
                                      para consulta e solicitação de
                                      entrada.

  `GET /clubs/{clubId}`               Consulta os detalhes de um clube,
                                      respeitando as permissões de
                                      acesso.

  `PATCH /clubs/{clubId}`             Atualiza nome, descrição,
                                      visibilidade ou outras
                                      configurações permitidas.

  `DELETE /clubs/{clubId}`            Exclui o clube, se essa
                                      funcionalidade estiver prevista;
                                      operação restrita ao anfitrião.
  -----------------------------------------------------------------------

**Regras de visibilidade:**

-   **Clube aberto:** aparece na listagem pública, mas a entrada depende
    da aprovação do anfitrião.
-   **Clube privado:** não aparece na listagem pública e pode ser
    acessado por convite.

## 2.2. Solicitações de entrada, convites por código e membros

Esta seção define como usuários solicitam entrada em clubes, como anfitriões gerenciam solicitações e como pessoas entram usando um código de convite.

### Endpoints

| Método e endpoint | Significado |
|---|---|
| `POST /clubs/{clubId}/join-requests` | Envia uma solicitação para entrar em um clube. Usado principalmente para clubes abertos que exigem aprovação do anfitrião. |
| `GET /clubs/{clubId}/join-requests` | Lista as solicitações de entrada do clube. Somente o anfitrião pode consultar. |
| `POST /clubs/{clubId}/join-requests/{requestId}/approve` | Aprova uma solicitação e adiciona o usuário como membro. |
| `POST /clubs/{clubId}/join-requests/{requestId}/reject` | Rejeita uma solicitação de entrada. |
| `POST /clubs/{clubId}/invitations` | Gera um código de convite para o clube. Somente o anfitrião pode gerar convites. |
| `POST /invitations/join-by-code` | Valida o código informado pelo usuário autenticado e, se válido, adiciona o usuário ao clube. |
| `POST /clubs/{clubId}/invitations/{invitationId}/revoke` | Revoga um convite ou código ainda ativo. Somente o anfitrião pode realizar essa ação. |
| `GET /clubs/{clubId}/members` | Lista os membros do clube, conforme as regras de acesso. |
| `DELETE /clubs/{clubId}/members/{userId}` | Remove um membro, conforme as permissões definidas. |
| `DELETE /clubs/{clubId}/membership` | Permite que o usuário autenticado saia do clube, se as regras permitirem. |

### Fluxo do convite por código

1. O anfitrião solicita a criação de um convite para o clube.
2. O backend gera um código único e o armazena no banco de dados associado ao clube.
3. O anfitrião compartilha o código com as pessoas que deseja convidar.
4. A pessoa entra na plataforma, informa o código e envia a requisição `POST /invitations/join-by-code`.
5. O backend valida o código e verifica se está ativo, se não expirou, se ainda tem usos disponíveis e se o usuário já pertence ao clube.
6. Se a validação for bem-sucedida, o backend registra a pessoa como membro e atualiza o uso/estado do convite.

### Estados e regras de negócio

- **Solicitações de entrada:** `PENDING`, `APPROVED` ou `REJECTED`.
- **Convites por código:** `ACTIVE`, `EXPIRED`, `REVOKED` ou `USED`, conforme aplicável. Se o código aceitar vários usos, ele pode continuar `ACTIVE` até expirar, ser revogado ou atingir o limite de usos.
- Cada código deve ser único e estar associado a um clube.
- O convite pode ter data de expiração e limite de usos configuráveis.
- O anfitrião pode revogar um convite ativo ou gerar um novo código.
- O backend deve impedir que o mesmo usuário seja adicionado duas vezes ao mesmo clube.
- A validação do código e a inclusão do membro devem ocorrer de forma transacional para evitar usos duplicados em requisições simultâneas.
- O código não deve ser fixo nem ficar hardcoded no programa; deve ser gerado e persistido no banco de dados.
- As permissões são sempre validadas no backend. Um código válido não deve permitir acesso a dados privados do clube a pessoas que ainda não sejam membros, exceto durante o fluxo de entrada.
- A política de uso deve ser definida pelo produto: um único uso por código ou múltiplos usos até expirar/atingir o limite.

### Respostas de erro recomendadas

- `400 Bad Request`: código ausente ou malformado.
- `401 Unauthorized`: usuário não autenticado.
- `404 Not Found`: código inexistente ou não disponível, sem revelar informações privadas desnecessárias.
- `409 Conflict`: usuário já é membro do clube ou o convite atingiu o limite de usos.
- `410 Gone`: código expirado ou revogado, se a API distinguir esses casos.
- `403 Forbidden`: usuário sem permissão para gerar ou revogar convites.


### 2.3. Leitura atual e histórico do clube

  -----------------------------------------------------------------------------
  Método e endpoint                         Significado
  ----------------------------------------- -----------------------------------
  `GET /clubs/{clubId}/reading/current`     Consulta o livro que está sendo
                                            lido atualmente pelo clube.

  `POST /clubs/{clubId}/reading/complete`   Marca a leitura coletiva atual como
                                            concluída e habilita as
                                            confirmações individuais.

  `POST /clubs/{clubId}/reading/cancel`     Cancela a leitura atual sem
                                            registrá-la como concluída.

  `GET /clubs/{clubId}/history`             Consulta o histórico de livros
                                            escolhidos e dos ciclos de leitura
                                            anteriores.
  -----------------------------------------------------------------------------

A conclusão coletiva e a confirmação individual são operações
diferentes. Ao concluir a leitura do clube, o anfitrião encerra o ciclo
coletivo; isso não significa que todos os membros tenham lido o livro.

### 2.4. Confirmação individual de leitura

  -------------------------------------------------------------------------------------------
  Método e endpoint                                       Significado
  ------------------------------------------------------- -----------------------------------
  `GET /clubs/{clubId}/reading/{cycleId}/confirmations`   Consulta o estado das confirmações
                                                          de leitura daquele ciclo, com
                                                          acesso controlado.

  `PUT /clubs/{clubId}/reading/{cycleId}/my-status`       Registra se o usuário autenticado
                                                          leu ou não o livro daquele ciclo.
  -------------------------------------------------------------------------------------------

O sistema também deve distinguir quem ainda não respondeu. A ausência de
resposta não pode ser interpretada como confirmação de leitura.

**Fluxo esperado:**

1.  O anfitrião marca a leitura coletiva como concluída.
2.  Cada membro recebe a opção de informar se leu o livro.
3.  O membro que confirma a leitura tem seu histórico pessoal
    atualizado.
4.  O membro que informa que não leu não recebe esse registro no
    histórico.
5.  O sistema preserva o resultado individual das confirmações.

### Regras importantes

-   As permissões do anfitrião devem ser verificadas no backend
-   O usuário não pode aprovar a própria solicitação
-   Clubes privados devem proteger seus dados contra acesso não
    autorizado.
-   Um clube deve ter, no máximo, uma leitura ativa por vez.
-   A saída ou remoção de um membro deve atualizar a relação de membros
    ativos usada nos próximos sorteios.
-   As confirmações precisam estar associadas ao ciclo correto de
    leitura, mesmo que um livro apareça novamente no futuro.

------------------------------------------------------------------------

## 3. Módulo de catálogo de livros e temas

**Objetivo:** manter os livros disponíveis na plataforma e os temas que
permitem relacionar as preferências dos usuários às obras.

### O que deve ser implementado

1.  Cadastro de livros.
2.  Armazenamento de metadados bibliográficos.
3.  Consulta e pesquisa de livros.
4.  Filtros por título, autor e tema.
5.  Cadastro e consulta de temas.
6.  Associação de vários temas a um livro.
7.  Edição dos dados dos livros e dos temas.
8.  Prevenção de duplicidades no catálogo.
9.  Controle de permissões para manutenção dos dados.
10. Preservação dos vínculos necessários aos históricos e ciclos
    antigos.
11. Disponibilização dos dados para o algoritmo de sorteio.

Os metadados podem incluir título, autor, ISBN, sinopse, editora, ano de
publicação e endereço da capa, quando disponíveis.

### 3.1. Endpoints de livros

  -----------------------------------------------------------------------
  Método e endpoint                   Significado
  ----------------------------------- -----------------------------------
  `GET /books`                        Lista e pesquisa livros, com
                                      filtros opcionais e paginação.

  `GET /books/{bookId}`               Consulta os detalhes de um livro,
                                      incluindo seus temas associados.

  `POST /books`                       Cadastra um livro no catálogo.
                                      Acesso restrito a administradores
                                      ou gestores autorizados.

  `PATCH /books/{bookId}`             Atualiza parcialmente os dados de
                                      um livro.

  `DELETE /books/{bookId}`            Remove ou desativa um livro,
                                      preservando os registros históricos
                                      necessários.
  -----------------------------------------------------------------------

Exemplos de filtros que `GET /books` pode aceitar:

-   `title`: pesquisa pelo título.
-   `author`: pesquisa pelo autor.
-   `topicId`: filtra por tema.
-   `page` e `limit`: controlam a paginação.

Esses filtros são parâmetros de consulta; não precisam virar endpoints
separados.

### 3.2. Endpoints de temas

  -----------------------------------------------------------------------
  Método e endpoint                   Significado
  ----------------------------------- -----------------------------------
  `GET /topics`                       Lista os temas disponíveis para os
                                      usuários e para o catálogo.

  `GET /topics/{topicId}`             Consulta os detalhes de um tema.

  `POST /topics`                      Cadastra um tema. Acesso restrito a
                                      administradores ou gestores
                                      autorizados.

  `PATCH /topics/{topicId}`           Atualiza o nome ou a descrição de
                                      um tema.

  `DELETE /topics/{topicId}`          Remove ou desativa um tema,
                                      considerando seus vínculos
                                      existentes.
  -----------------------------------------------------------------------

### 3.3. Associação entre livros e temas

  -----------------------------------------------------------------------
  Método e endpoint                   Significado
  ----------------------------------- -----------------------------------
  `PUT /books/{bookId}/topics`        Define a lista completa de temas
                                      associados a um livro, substituindo
                                      as associações anteriores.

  -----------------------------------------------------------------------


### Regras importantes

-   Um livro pode ter vários temas, e um tema pode estar associado a
    vários livros.
-   Os interesses do usuário e os temas do livro devem utilizar os
    mesmos identificadores de tema.
-   O catálogo não escolhe o livro sorteado: ele fornece os dados para o
    módulo 4.
-   Não é necessário integrar o catálogo com serviços externos no MVP.
    Os livros podem ser cadastrados manualmente ou importados de forma
    controlada.
-   Livros associados a históricos não devem ser apagados de forma que
    invalide os registros anteriores. Quando necessário, deve-se
    preferir a desativação lógica.

------------------------------------------------------------------------

## 4. Módulo de sorteio de livros

**Objetivo:** selecionar aleatoriamente um livro elegível para o clube,
de acordo com os interesses dos membros ativos e seus históricos
pessoais de leitura.

### O que deve ser implementado

1.  Receber a solicitação manual de sorteio.
2.  Validar que o solicitante é o anfitrião do clube.
3.  Verificar se o clube já possui uma leitura ativa.
4.  Buscar os membros ativos do clube.
5.  Reunir os interesses desses membros.
6.  Buscar os livros associados a pelo menos um dos temas de interesse
    encontrados.
7.  Consultar os históricos pessoais de leitura dos membros ativos.
8.  Excluir todos os livros que qualquer membro ativo já tenha lido.
9.  Sortear aleatoriamente um dos livros elegíveis.
10. Registrar a tentativa e o resultado do sorteio.
11. Criar o ciclo de leitura correspondente e definir o livro como
    leitura atual do clube.
12. Retornar o livro escolhido para a interface.
13. Informar quando não houver livros elegíveis.
14. Manter a integridade dos dados em caso de falhas ou solicitações
    simultâneas.
15. Disponibilizar a consulta dos sorteios anteriores.

### 4.1. Endpoints de sorteio

  --------------------------------------------------------------------------
  Método e endpoint                      Significado
  -------------------------------------- -----------------------------------
  `POST /clubs/{clubId}/draws`           Executa um sorteio manual para o
                                         clube. Somente o anfitrião pode
                                         iniciá-lo.

  `GET /clubs/{clubId}/draws`            Lista os sorteios realizados pelo
                                         clube.

  `GET /clubs/{clubId}/draws/{drawId}`   Consulta os detalhes de um sorteio
                                         específico, incluindo seu resultado
                                         ou estado.
  --------------------------------------------------------------------------

Não é necessário criar endpoints separados para cada etapa do algoritmo.
A filtragem, a escolha aleatória e a criação da leitura atual são etapas
internas da operação de sorteio.

### 4.2. Como funciona o algoritmo

1.  **Solicitação do anfitrião:** o backend verifica as permissões e se
    o clube pode iniciar uma nova leitura.
2.  **Coleta dos interesses:** reúne os temas de interesse dos membros
    ativos do clube.
3.  **Filtragem do catálogo:** mantém os livros associados a pelo menos
    um dos temas encontrados.
4.  **Exclusão de livros já lidos:** remove qualquer livro registrado
    como lido por pelo menos um membro ativo.
5.  **Sorteio e registro:** escolhe aleatoriamente um candidato,
    registra o resultado e cria o ciclo de leitura.


### Regras importantes

-   O sorteio é manual, acionado pelo anfitrião.
-   O livro precisa corresponder a pelo menos um interesse de algum
    membro ativo.
-   Se qualquer membro ativo já tiver lido o livro, ele deve ser
    excluído.
-   O histórico pessoal de leitura é a fonte usada para essa exclusão.
-   Uma alteração nos interesses ou no histórico só influencia os
    próximos sorteios.
-   O resultado precisa ser persistido, para que a obra escolhida
    permaneça registrada mesmo após o encerramento do ciclo.
-   O backend deve impedir que duas solicitações simultâneas criem
    leituras ativas duplicadas.
-   Se o sorteio falhar, o sistema não deve deixar um ciclo de leitura
    incompleto ou inconsistente.
-  Caso não seja encontrado um livro, pegar um aleatório.

------------------------------------------------------------------------

## 5. Entidades necessárias no banco de dados

Os quatro módulos compartilham um banco de dados relacional. Uma
organização inicial pode incluir estas entidades:

  -----------------------------------------------------------------------
  Entidade                            Responsabilidade
  ----------------------------------- -----------------------------------
  `User`                              Conta, credenciais e dados básicos
                                      do usuário.

  `Genres`                             Temas disponíveis na plataforma.

  `User Interest`                      Relaciona usuários aos temas de
                                      interesse.

  `Books`                              Informações bibliográficas dos
                                      livros.

  `Book Genres`                         Relaciona livros aos temas.

  `Author`                              Autores.

  `Book Authors`                         Autores dos livros.

  `Publisher`                            Editoras

  `User History Book`                      Registra histórico de  livros que cada usuário.

  `Club`                              Nome, descrição, visibilidade e
                                      anfitrião do clube.

  `Club Member`                        Relaciona usuários aos clubes,
                                      incluindo papel e estado da
                                      participação.

  `Join Request`                       Solicitações de entrada e suas
                                      decisões.

  `Invitation`                        Convites para participar de clubes.

  `Draw`                              Tentativas de sorteio e seus
                                      resultados.

  `Reading Cycle`                      Ciclos de leitura coletiva, livro
                                      escolhido e estado da leitura.

  `Reading Confirmation`               Resposta individual de cada membro
                                      sobre um ciclo de leitura.
  -----------------------------------------------------------------------

Uma distinção importante é que `Draw` registra o sorteio, enquanto
`ReadingCycle` representa a leitura coletiva criada a partir dele. Já
`ReadingConfirmation` relaciona um membro a um ciclo específico.


## 6. Funcionalidades compartilhadas pelos módulos

Algumas responsabilidades não precisam de um quinto módulo, mas devem
ser consideradas durante a implementação.

-   **Autorização:** verificar no servidor se o usuário tem permissão
    para executar cada ação.
-   **Validação:** verificar identificadores, campos obrigatórios,
    estados e vínculos entre entidades.
-   **Transações:** garantir que operações relacionadas, como sortear um
    livro e criar seu ciclo de leitura, sejam concluídas de forma
    consistente.
-   **Tratamento de erros:** retornar mensagens claras para casos como
    clube inexistente, acesso negado ou ausência de livros elegíveis.
-   **Paginação:** permitir a consulta eficiente de listas grandes de
    livros, clubes e históricos.
-   **Integridade referencial:** preservar o histórico mesmo quando
    livros, temas ou membros deixam de estar ativos.

------------------------------------------------------------------------

## 7. Ordem recomendada de implementação

1.  **Usuários e perfis:** cadastro, autenticação, edição do perfil,
    adição e remoção de interesses e histórico pessoal.
2.  **Catálogo de livros e temas:** cadastro e consulta de obras, temas
    e suas associações.
3.  **Clubes:** criação, visibilidade, membros, permissões,
    solicitações, convites e consulta da leitura atual.
4.  **Sorteio de livros:** regras de elegibilidade, exclusão de livros
    já lidos, seleção aleatória e registro do resultado.
5.  **Ciclo de leitura e confirmações:** conclusão coletiva, confirmação
    individual e atualização automática dos históricos pessoais.
6.  **Testes de integração e segurança:** permissões, clubes privados,
    interesses alterados, histórico, sorteios simultâneos e ausência de
    candidatos.

