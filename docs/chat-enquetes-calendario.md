# Chat, enquetes e calendário

Este documento também registra as melhorias de temas fixos e avaliações de leitura implementadas no projeto.

## Chat e moderação

- Membros do clube podem ler o histórico em páginas e enviar mensagens de até 1.000 caracteres.
- O host pode desativar o envio pelos demais membros e reativá-lo depois. Mesmo desativado, o host pode enviar mensagens e criar enquetes; o histórico permanece visível.
- Na aba **Membros**, o host pode silenciar ou reativar cada membro. O silenciamento impede novas mensagens, mas não impede a leitura do chat, votos em enquetes ou respostas a eventos.
- A verificação de associação ao clube e das permissões ocorre no servidor, inclusive para chamadas diretas à API. A interface atualiza mensagens e permissões periodicamente enquanto o chat está visível.

## Enquetes

- O host cria enquetes no chat com uma pergunta e de 2 a 12 opções distintas, escolhendo entre resposta única ou múltipla.
- Os membros podem votar, alterar ou retirar votos. A interface mostra a contagem e os nomes dos votantes.
- A enquete é vinculada a uma mensagem do chat. O servidor valida as opções escolhidas e substitui os votos de cada pessoa em uma transação.

## Calendário

- A aba **Calendário** mostra os eventos por mês. O host pode criar, editar e cancelar encontros futuros, vinculá-los a uma leitura e registrar duração e local.
- Os membros podem responder **Vou**, **Não vou** ou **Talvez** e alterar a resposta. Os detalhes mostram as contagens e os nomes em cada categoria.
- Novos eventos guardam o fuso do dispositivo de quem os agenda. Eventos antigos usam `BOOKCLUB_EVENT_TIMEZONE`, com padrão `America/Sao_Paulo`. A interface mostra os horários no fuso de quem consulta a agenda.
- Os próximos encontros aparecem na página inicial e podem ser baixados em formato `.ics`.

## Implementação e persistência

- As rotas, permissões e transações estão em [`backend/app/routers/groups.py`](../backend/app/routers/groups.py); os formatos de entrada estão em [`backend/app/schemas.py`](../backend/app/schemas.py). A lista de endpoints está em [`backend/API.md`](../backend/API.md).
- O SQLite guarda as configurações de moderação em `reading_groups` e `group_members`, além das tabelas `group_messages`, `group_polls`, `group_poll_options`, `group_poll_votes`, `group_events` e `group_event_responses`. O esquema está em [`database/schema.sql`](../database/schema.sql).
- A inicialização aplica migração aos bancos existentes, preservando dados e mantendo o chat ativado e membros não silenciados por padrão. Remover um membro exclui seus votos e respostas; excluir o clube remove suas mensagens, enquetes e eventos.
- A interface está em [`frontend/js/views/group.js`](../frontend/js/views/group.js), com ações e atualização de dados em [`frontend/js/app.js`](../frontend/js/app.js).
- Os testes cobrem permissões, persistência, migração e apresentação em [`tests/test_group_messages.py`](../tests/test_group_messages.py), [`tests/test_group_activities.py`](../tests/test_group_activities.py) e [`tests/test_draw.mjs`](../tests/test_draw.mjs).

## Múltiplos temas fixos

- Na criação de um clube fixo, o host escolhe um ou mais temas; na aba **Organização**, pode alterar essa seleção para os próximos sorteios, sem mudar a leitura atual.
- Um livro é elegível quando corresponde a **pelo menos um** dos temas escolhidos. O cálculo elimina duplicatas e mantém as regras de histórico e releitura; a confirmação valida novamente a escolha.
- `group_fixed_themes` associa clubes e temas, enquanto `reading_groups.fixed_theme_id` conserva o primeiro tema para compatibilidade. A migração copia os temas antigos; a API antiga com um único `fixed_theme_id` continua aceita.
- A busca externa consulta os temas selecionados em paralelo, com no máximo quatro tarefas simultâneas; falhas são registradas e o catálogo local continua disponível. A prévia apresenta os temas e a razão da seleção.
- Implementação em [`backend/app/services/selection.py`](../backend/app/services/selection.py), [`backend/app/routers/groups.py`](../backend/app/routers/groups.py) e [`frontend/js/views/group-themes.js`](../frontend/js/views/group-themes.js). Testes em [`tests/test_selection.py`](../tests/test_selection.py), [`tests/test_group_admin.py`](../tests/test_group_admin.py) e [`tests/test_draw.mjs`](../tests/test_draw.mjs).

## Avaliações de leituras

- No histórico do clube, abra **Detalhes e avaliações** para ver as notas e os textos dos membros. Após registrar a última página ou quando o ciclo for encerrado, qualquer membro pode dar uma nota de 1 a 5 estrelas e escrever até 2.000 caracteres, opcionalmente. A própria avaliação pode ser alterada.
- O encerramento inclui o fechamento pelo host, o início de um ciclo posterior ou o fim do mês do ciclo. Avaliar após um encerramento antecipado não adiciona automaticamente o livro aos lidos. No perfil, **Avaliações dos clubes** reúne as avaliações do próprio usuário, inclusive se ele não terminou o livro.
- O servidor exige associação atual ao clube para consultar o histórico ou salvar a avaliação; cada ciclo aceita uma avaliação por usuário. Avaliações de ex-membros continuam no histórico do clube e no perfil do autor; excluir o clube ou o usuário exclui as avaliações associadas.
- `cycle_reviews` guarda nota e texto por ciclo e usuário. `reading_progress.completed_at` preserva a primeira conclusão mesmo se a página for alterada. A migração preenche essa informação para progressos antigos que ainda estão na última página; conclusões antigas cujo progresso foi reduzido não podem ser identificadas com segurança.
- A API e as regras estão em [`backend/API.md`](../backend/API.md); o esquema e a migração estão em [`database/schema.sql`](../database/schema.sql) e [`database/init_db.py`](../database/init_db.py). A interface usa [`frontend/js/views/group.js`](../frontend/js/views/group.js) e [`frontend/js/views/profile.js`](../frontend/js/views/profile.js); os testes estão em [`tests/test_cycle_reviews.py`](../tests/test_cycle_reviews.py) e [`tests/test_draw.mjs`](../tests/test_draw.mjs).
