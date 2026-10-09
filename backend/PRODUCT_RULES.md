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

## Seleção

- Somente o host executa a seleção.
- Livros lidos por qualquer membro são retirados do pool antes da escolha.
- No modo de preferências, o tema escolhido pertence ao gosto de pelo menos um membro.
- Se não existir livro inédito no pool elegível, o sistema informa que será uma releitura.
- A escolha é registrada por ciclo para preservar o histórico.

## Progresso

- Cada membro atualiza apenas o próprio número de páginas.
- O valor não pode ultrapassar o total de páginas do livro.
- Todos os membros enxergam o progresso do clube para o ciclo atual.

