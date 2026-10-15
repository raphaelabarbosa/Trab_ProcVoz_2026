# Relatório — Trabalho de Processamento de Voz

## 1. Informações gerais

- Disciplina: Processamento de Voz
- Semestre: 2026.1
- Professor: Fernando Gil
- Alunos: Raphaela Barbosa, Pedro Cintra e Enzo Sampaio
- Data: 15/10/2026

## 2. Objetivo do trabalho

Nosso objetivo é criar um site para clubes do livro. Na plataforma, é possível criar grupos públicos ou privados e convidar outras pessoas para participar, ou entrar em um clube por meio de um código de convite.

O primeiro problema que queremos resolver é a escolha do próximo livro. Nossa ideia é selecionar, com base nos gêneros ou categorias de interesse dos integrantes do clube, um livro que ninguém tenha lido. Chamamos esse modo de busca de “padrão”.

O dono do clube, chamado de “Host”, pode criar e configurar o grupo, iniciar um novo período de leitura, selecionar o próximo livro e encerrar o período.

Ao entrar em um clube, o usuário passa a ser um “Membro” e tem acesso a um conjunto mais limitado de ações.

Ao criar uma conta, o usuário informa seus gêneros de interesse e os livros que já leu. Como cadastrar todos esses livros pode dar bastante trabalho, pensamos em uma integração com plataformas como Skoob e Goodreads, para importar o histórico de leitura dos usuários. Essas plataformas são comunidades em que leitores avaliam livros e mantêm o registro de suas leituras. Até agora, implementamos apenas a importação do Skoob.

Com base nessas informações, a plataforma seleciona aleatoriamente um livro que siga as regras do clube. No modo padrão, por exemplo, o livro deve pertencer a uma categoria de que pelo menos uma pessoa do grupo goste e não pode ter sido lido por nenhum dos integrantes. Ao final do período de leitura, o histórico dos usuários é atualizado.

Se não for possível encontrar um livro que atenda a esses critérios, a plataforma pode sugerir uma releitura.

Além do modo padrão, o Host pode fixar uma categoria específica ou liberar livros de qualquer gênero. A seleção de várias categorias ao mesmo tempo ficou como melhoria futura.

Futuramente, planejamos adicionar outras funcionalidades, como uma competição de leitura, em que os participantes possam competir para ver quem termina primeiro ou lê mais páginas; avaliações dos livros; e ferramentas para ajudar na organização do clube, como enquetes para escolher a data dos encontros.

## 3. Desenvolvimento

### Parte 1 - Apresentação parcial

#### 3.1 Planejamento

Começamos definindo os objetivos da plataforma, os módulos que iríamos implementar e os modos de seleção dos livros para o clube. Abaixo estão os diagramas desenhados na primeira reunião do projeto:

![Diagrama do planejamento do projeto](./img/Plan1.png)
![Diagrama do planejamento do projeto](./img/Plan2.png)
![Diagrama do planejamento do projeto](./img/Plan3.png)

#### 3.2 Banco de dados

Escolhemos o SQLite por ser simples de configurar em um projeto pequeno como este: o banco fica em um único arquivo, não exige um servidor separado e funciona bem com o Python e o Docker que já utilizamos. O esquema (`database/schema.sql`) tem tabelas para usuários e sessões de login, temas (gêneros), livros, clubes, membros, ciclos de leitura e progresso de leitura. As relações usam chaves estrangeiras, e as principais consultas têm índices. Como o SQLite atende bem a essa escala, a migração para o PostgreSQL fica como evolução futura, caso o projeto cresça.


Modelagem:

![Modelagem do banco](./img/Banco.png)

#### 3.3 Histórico de livros pelo perfil

Cada usuário tem um histórico pessoal de livros lidos, guardado na tabela `user_read_books`, que pode ser preenchido de três formas:

- manualmente, buscando o livro no catálogo e adicionando ao perfil (o catálogo local é ampliado sob demanda com a API da Open Library, que também fornece as capas);
- importando a estante do Skoob, informando o @usuário de um perfil público ou o token de sessão;
- automaticamente, quando o membro registra a última página do livro do clube. Nesse caso, o livro entra no histórico com a data de conclusão e o sistema exibe uma pequena comemoração na primeira vez.

O histórico pode ser filtrado por tema, e o usuário pode removê-los a qualquer momento. Esse histórico alimenta o cálculo do próximo livro.

#### 3.4 Como o novo livro é calculado

O cálculo é feito pelo Host e segue estes passos:

1. **Escolha do tema.** Depende da configuração do clube. No modo *livre*, todos os livros participam. No modo *fixo*, usa-se o tema definido pelo Host. No modo *baseado nas preferências* (o “padrão”), o sistema olha os temas favoritos dos membros e escolhe um de que pelo menos uma pessoa goste, dando prioridade a temas que o clube ainda não usou ou usou há mais tempo. Em caso de empate, vence o tema com mais apoiadores.
2. **Montagem do pool.** Buscamos livros do tema no catálogo local, reforçado com resultados da Open Library. Se o serviço externo estiver fora do ar, o cálculo continua com o que já existe no banco.
3. **Remoção dos já lidos.** Qualquer livro que tenha sido lido por algum membro atual do clube é retirado do pool.
4. **Sorteio.** Entre os livros restantes, um é sorteado aleatoriamente. Na interface, o sorteio funciona como sugestão: o Host pode sortear de novo antes de confirmar o livro, e as sugestões não se repetem até esgotar os candidatos.
5. **Releitura.** Se todos os livros elegíveis já tiverem sido lidos por alguém, o sistema avisa que será necessária uma releitura e sorteia entre eles.

Ao confirmar, a escolha é registrada em um ciclo de leitura (`reading_cycles`, identificado por mês, como `2026-10`), preservando o tema, o livro e o motivo da seleção. Cada membro atualiza o próprio progresso em páginas, sem ultrapassar o total do livro. Quando todos terminam, o host pode iniciar outro ciclo, mesmo dentro do mesmo mês.

#### 3.5 Contas, clubes e papéis

O cadastro exige apenas nome, e-mail e senha. Os temas favoritos e os livros lidos são opcionais e podem ser editados depois no perfil. As senhas são guardadas com hash (PBKDF2 com salt aleatório), e a sessão usa um token aleatório, do qual só o hash fica no banco.

Cada clube pode ser público ou privado. Clubes públicos aceitam a entrada direta de qualquer usuário; os privados exigem um código de convite. O criador do clube é o Host e é o único que pode executar a seleção do livro, encerrar a leitura, remover membros e excluir o clube, sempre com confirmação na interface. O Host não pode ser removido. Quem é removido perde o acesso e deixa de participar da seleção, mas mantém a conta e o histórico pessoal. Excluir um clube apaga seus vínculos, ciclos e progressos, preservando contas, catálogo e históricos.

#### 3.6 Ciclos de leitura e progresso

Cada livro confirmado pelo Host gera um ciclo de leitura. O mês pode ter vários ciclos (`2026-10`, `2026-10-2` etc.), e o atual é sempre o último criado. Cada membro informa apenas a própria página atual, sem poder ultrapassar o total do livro, e todos veem o progresso do clube. Ao salvar a última página, o livro entra no histórico pessoal do membro.

Quando todos os membros atuais terminam, o Host pode confirmar outra leitura imediatamente, mesmo dentro do mesmo mês. O ciclo anterior e seu progresso são preservados, e o novo começa em zero. A confirmação revalida a elegibilidade do livro e a conclusão de todos, e é feita em uma transação para evitar dois ciclos criados ao mesmo tempo. Os ciclos antigos formam o histórico do clube.

#### 3.7 Catálogo de livros e Open Library

Em vez de importar “todos os livros”, o catálogo local cresce sob demanda. O sistema consulta a API pública da Open Library, normaliza título, autor, ISBN, número de páginas e capa, evita duplicatas e salva localmente apenas os livros usados. Os temas são associados aos livros, e as capas são links da Open Library, sem arquivos de imagem no banco. Isso mantém o banco pequeno e o algoritmo trabalhando só com IDs internos. O banco também traz livros de exemplo, que ficam fora do sorteio real do clube.

#### 3.8 Interface

O frontend é feito em HTML, CSS e JavaScript puro, sem framework, e é servido pelo próprio FastAPI. Ele tem telas de login e cadastro, painel de clubes, página do clube (com sorteio, progresso e administração) e perfil (temas e histórico, com filtro por tema). O sorteio é feito no navegador com gerador aleatório criptográfico e funciona como sugestão: nada é gravado até o Host confirmar. A tela mostra o motivo da escolha do tema e avisa quando será uma releitura.

#### 3.9 Segurança

Fizemos uma revisão de segurança do projeto (documentada em `docs/SECURITY.md`). Entre os cuidados aplicados estão: logout que revoga a sessão no servidor, consultas SQL parametrizadas, limite de tamanho nos campos de login e convite, códigos de convite com 64 bits de entropia, cabeçalhos de segurança (CSP, X-Frame-Options e outros), escape de mensagens de erro na tela e busca externa disponível só para usuários logados. O token do Skoob é usado apenas durante a importação e nunca é salvo. Ficou registrado como risco restante a ausência de limite de requisições.

#### 3.10 Testes automatizados

O projeto tem testes em Python (pytest) para a API, a seleção de livros, a conclusão de leituras, a administração de clubes, a Open Library e o Skoob, além de um teste em Node.js para o sorteio da interface. Eles rodam em um container Docker próprio, com um banco descartável, sem tocar nos dados reais.

#### 3.11 Hospedagem do site

Hospedamos o site em outro computador particular, com Ubuntu, que funcionava como servidor. Conectamos nossas máquinas de desenvolvimento a ele por SSH, usando o Tailscale, e executamos o site com o Docker Compose, que sobe a aplicação e o túnel do Cloudflare. A aplicação não é publicada diretamente em uma porta do servidor, e os dados ficam em um volume persistente.

Para proteger o IP do servidor, optamos por gerar um endereço do Cloudflare Tunnel (trycloudflare.com), que é seguro e gratuito.

#### 3.12 Docker

Encontramos problemas de compatibilidade entre a versão mais recente do Docker e o LXC no Linux. Para resolvê-los, foi necessário instalar uma versão anterior do Docker, compatível com o LXC.

#### 3.13 O que não foi feito e fica como melhoria futura

Algumas ideias do planejamento original não ficaram prontas ou ficaram limitadas:

- **Skoob:** a importação existe, mas é frágil. O Skoob não tem API pública oficial, então ela depende de endpoints não documentados e pode deixar de funcionar a qualquer mudança. Pelo perfil público, só funciona quando ele não exige login. Caso contrário, é preciso copiar manualmente o token de sessão, o que é pouco prático e sensível. Uma integração oficial ou mais estável seria uma melhoria.
- **Goodreads:** a integração não foi implementada.
- **Competição de leitura:** o progresso por páginas já existe, mas ainda não há ranking nem disputa entre os membros.
- **Avaliações e enquetes:** não há notas dos livros nem enquetes para escolher a data dos encontros.
- **Convites e votação:** convites por link, solicitações de entrada e votação entre finalistas do sorteio ficaram para depois. Hoje o acesso é por código de convite.
- **Categorias específicas escolhidas pelo host:** hoje o Host pode fixar apenas um tema, e não vários.
- **Catálogo:** a Open Library às vezes traz metadados incompletos, e ainda não separamos obra de edição, o que pode gerar duplicatas.
- **Infraestrutura:** migração para PostgreSQL, testes de integração automatizados em CI, limite de requisições no login e uma hospedagem mais robusta que o servidor caseiro.

### Parte 2 - Projeto final
