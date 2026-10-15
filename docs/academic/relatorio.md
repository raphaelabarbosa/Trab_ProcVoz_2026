# Relatório — Trabalho de Processamento de Voz

## 1. Informações gerais

- Disciplina: Processamento de Voz
- Semestre: 2026.1
- Professor: Fernando Gil
- Alunos: Raphaela Barbosa, Pedro Cintra e Enzo Sampaio
- Data: 15/10/2026

## 2. Objetivo do trabalho

Nosso objetivo é criar um site para clubes do livro. Na plataforma, será possível criar grupos privados e convidar outras pessoas para participar ou aceitar convites para entrar em um clube.

O primeiro problema que queremos resolver é a escolha do próximo livro. Nossa ideia é selecionar, com base nos gêneros ou categorias de interesse dos integrantes do clube, um livro que ninguém tenha lido. Chamamos esse modo de busca de “padrão”.

O dono do clube, chamado de “Host”, pode criar e configurar o grupo, iniciar um novo período de leitura, selecionar o próximo livro e encerrar o período.

Ao entrar em um clube, o usuário passa a ser um “Membro” e tem acesso a um conjunto mais limitado de ações.

Ao criar uma conta, o usuário informa seus gêneros de interesse e os livros que já leu. Como cadastrar todos esses livros pode dar bastante trabalho, pensamos em implementar futuramente uma integração com plataformas como Skoob e Goodreads, para importar o histórico de leitura dos usuários. Essas plataformas são comunidades em que leitores podem avaliar livros e manter o registro de suas leituras.

Com base nessas informações, planejamos selecionar aleatoriamente um livro que siga as regras do clube. No modo padrão, por exemplo, o livro deve pertencer a uma categoria de que pelo menos uma pessoa do grupo goste e não pode ter sido lido por nenhum dos integrantes. Ao final do período de leitura, o histórico dos usuários será atualizado.

Se não for possível encontrar um livro que atenda a esses critérios, a plataforma poderá sugerir um livro ainda não lido de outra categoria ou, em último caso, uma releitura.

Além do modo padrão, pensamos em oferecer a opção de selecionar uma ou mais categorias específicas, definidas pelo Host, ou de buscar livros de qualquer gênero.

Futuramente, planejamos adicionar outras funcionalidades. Entre elas, uma competição de leitura, em que os participantes possam competir para ver quem termina primeiro ou lê mais páginas; avaliações sobre os livros; e ferramentas para ajudar na organização do clube, como enquetes para escolher a data dos encontros.

## 3. Desenvolvimento

### Parte 1 - Apresentação parcial

#### 3.1 Planejamento

Começamos definindo os objetivos da plataforma, os módulos que iríamos implementar e os modos de seleção dos livros para o clube. Abaixo estão os diagramas que desenhamos na primeira reunião do projeto:

![Diagrama do planejamento do projeto](./img/Plan1.png)
![Diagrama do planejamento do projeto](./img/Plan2.png)
![Diagrama do planejamento do projeto](./img/Plan3.png)

#### 3.2 Hospedagem do site

Tentamos hospedar o site em outro computador particular, com Ubuntu, que funcionava como servidor. Conectamos nossas máquinas de desenvolvimento ao servidor por SSH, usando o Tailscale. Para executar o site, utilizamos o Docker. 

Para proteger o Ip do servidor, optamos pela geração do endereço do trycloudflare que é seguro e gratuito.

#### 3.3 Docker

Encontramos problemas de compatibilidade entre a versão mais recente do Docker e o LXC no Linux. Para resolvê-los, foi necessário instalar uma versão anterior do Docker, compatível com o LXC. A versão mais recente apresentou problemas nesse ambiente.


#### O que foi implementado:

...

#### O que não foi e será melhoria pro futuro

Skoop

### Parte 2 - Projeto final