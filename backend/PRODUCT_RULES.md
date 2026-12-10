# Regras funcionais

## Perfil

- Nome e credenciais são obrigatórios para a conta.
- Temas favoritos e livros já lidos são opcionais.
- Ambos podem ser alterados depois no perfil.
- O histórico de livros pode ser filtrado por tema.

## Clube

- Todo clube possui exatamente um host no MVP.
- Um clube pode ser público ou privado.
- Clube privado pode ser acessado pelo código de convite.
- O modo de tema é um entre: livre, fixo ou baseado nas preferências dos membros.
- No modo fixo, o host escolhe um ou mais temas na criação e pode alterá-los depois. A alteração não modifica a leitura em andamento.
- Somente o organizador pode excluir o clube ou remover membros, com confirmação na interface.
- Excluir o clube apaga suas associações, ciclos e progressos, preservando contas, catálogo e históricos pessoais de leitura.
- O organizador não pode ser removido. Pessoas removidas perdem o acesso e deixam de participar da seleção e da verificação de conclusão coletiva.
- A remoção preserva a conta e o histórico pessoal. Uma nova entrada segue as regras existentes: clube público ou código de convite válido para clube privado.

## Seleção

- Somente o host executa a seleção.
- No modo fixo, entram no pool os livros de pelo menos um dos temas escolhidos, sem duplicar livros que pertencem a mais de um tema.
- Livros lidos por qualquer membro são retirados do pool antes da escolha.
- No modo de preferências, o tema escolhido pertence ao gosto de pelo menos um membro.
- Se não existir livro inédito no pool elegível, o sistema informa que será uma releitura.
- A escolha é registrada por ciclo para preservar o histórico.
- O sorteio na interface é uma sugestão: o host pode sortear novamente antes de confirmar o livro do mês.
- As sugestões não se repetem até esgotar os candidatos. Ao reiniciar a rodada, evita-se repetir imediatamente o último livro quando há outras opções.
- Quando todos os membros atuais atingem o total de páginas, o host pode confirmar outra leitura imediatamente, mesmo no mesmo mês. O ciclo anterior e seu progresso são preservados; a próxima leitura começa em zero.
- O mês pode conter vários ciclos, identificados por `AAAA-MM`, `AAAA-MM-2`, `AAAA-MM-3` etc. A leitura atual é o último ciclo criado no mês.
- O botão de sorteio atualiza os candidatos automaticamente, sem uma ação separada de recalcular prévia. A confirmação revalida a elegibilidade e a conclusão de todos os membros.

## Progresso

- Cada membro atualiza apenas o próprio número de páginas.
- O valor não pode ultrapassar o total de páginas do livro.
- Todos os membros enxergam o progresso do clube para o ciclo atual.
- Salvar a última página adiciona o livro automaticamente ao histórico pessoal junto com o progresso.
- A primeira inclusão por conclusão mostra uma comemoração. Se o livro já estiver no histórico, novos salvamentos preservam a data e não repetem a comemoração.

