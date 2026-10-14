# Relatório – Trabalho de Processamento de Voz

## 1. Informações gerais

- Dicliplina: Processamento de Voz
- Semestre: 2026.1
- Professora/Professor: Fernando Gil
- Alunos: Raphaela Barbosa, Pedro Cintra e Enzo Sampaio
- Data: 15/10/2026

## 2. Objetivo do trabalho

Nosso objetivo é criar um site para clubes de livros. Nessa plataforma, é possível criar grupos privados, convidar ou aceitar outras pessoas para seu clube do livro.

O primeiro problema que tentamos resolver é a escolha no livro para a próxima leitura. Nossa ideia é, a partir dos generos/categorias de livros que os usuários do clube tem interesse, escolher um livro que ninguém tenha lido. Esse modo de pesquisa por livros, vamos chamar de 'padrão'.

O dono do clube é definido como 'Host', ele pode criar, configurar o clube, iniciar um novo período de leitura, 'calcular' o novo livro e encerrar o período de leitura. 

Ao entrar em um clube, o usuário é definido como 'Membro', que possui ações mais limitadas dentro do clube.

Quando o usuário cria sua conta, ele insere seus generos de interesse e os livros que já leu. Para resolver o problema de cadastrar os livros já lidos, que pode ser bem trabalhoso, estamos pensando em futuramente implementar uma integração com pllataformas como skoob e goodreads para pegar seus dados de leitura - essas plataformas são comunidades para leitores avaliarem livros e manterem um histórico de suas leituras.

Como as informações acima, planejamos 'calcular' um livro aleatório que se enquadre nas regras do clube, ou seja, no modo padrão, por exemplo, seja de uma categoria que pelo menos 1 pessoa do clube goste e que ninguém tenha lido. E ao final da leitura, atualizar o histórico dos usuários. Caso não seja possível encontrar um livro nessas condições, para esse modo selecionamos um que ninguém tenha lido em outras categorias ou em ultimo caso sugerimos uma reileitura.

Além do modo padrão, pensamos em implementar um modo de uma ou algumas categoria específicas definidas pelo host ou genero livre (Todos os generos).

Futuramente, planejamos adicionar outras funcionalidades como, por exemplo, uma competição de leitura onde quem acabar de ler primeiro ou ler mais páginas ganha. Também gostaríamos de colocar um review sobre a leitura através de uma avaliação. E ferramentas que podem auxiliar a organização do clube, como enquentes para data do encontro do grupo.

## 3. Desenvolvimento

### Parte 1.

Iniciamos o trabalho definindo nossos objetivos na plataforma, os módulos que iriamos implementar e os modos/tipos de cálculo dos livros dentro do clube do livro. Diagramas desenhados na primeira reunião sobre o projeto:

![Texto alternativo](./img/Plan1.png)
![Texto alternativo](./img/Plan2.png)
![Texto alternativo](./img/Plan3.png)


Hospedagem do site em um servidor particular:

Tentativa de hospedar o site em um outro computador particular (Ubuntu) funcionando como servidor. A conexão das nossas máquinas usadas para desenvolver com o servidor foram feitas por ssh com o Tailscale. Para rodar o site foi necessário a utilização de docker e aproveitamos para tentamos mudar a banco de dados de SqlLite para MySql. Com o objetivo de aprender como funciona.

### Docker

Encontramos problemas de compatibilidade entre a versão mais recente do docker com o LXC do linux. Para resolver esse problema, foi necessário voltar uma versão do docker.
Instalação compativel com LXC - Instalação com versão mais recente apresentou problemas com o LXC

#### Acesso ao site rodando no servidor

http://100.96.24.62/login.html

