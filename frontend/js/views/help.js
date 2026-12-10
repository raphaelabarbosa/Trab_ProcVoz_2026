export function helpView() {
  return `<div class="page-enter help-page">
    <header class="help-intro">
      <div class="eyebrow">Glossário do BookClub</div>
      <h1>Aprenda a usar <em>o BookClub.</em></h1>
      <p class="muted">Entenda os termos e descubra como usar cada espaço do site.</p>
      <nav class="help-links" aria-label="Atalhos do guia">
        <a href="#help-clubs">Clubes</a><a href="#help-themes">Modos de tema</a><a href="#help-history">Histórico</a><a href="#help-reading">Leituras e recursos</a>
      </nav>
    </header>

    <section class="help-section" id="help-clubs">
      <div class="section-head"><div><div class="eyebrow">Comece por aqui</div><h2>Clubes e convites</h2></div></div>
      <div class="help-grid">
        <article class="card help-card"><h3>Clube</h3><p>É um grupo de pessoas que escolhe livros para ler e conversar. Na página inicial, você vê os clubes de que participa e pode descobrir outros.</p></article>
        <article class="card help-card"><h3>Organizador (host)</h3><p>É quem cria o clube. O organizador configura os temas, conduz a escolha do livro e também administra os participantes.</p></article>
        <article class="card help-card"><h3>Clube público ou privado</h3><p>Qualquer pessoa pode encontrar e participar de um clube público. Um clube privado exige um código de convite, fornecido por alguém do grupo.</p></article>
        <article class="card help-card"><h3>Tema</h3><p>É uma categoria de leitura, como fantasia ou romance. Os temas favoritos do seu perfil ajudam o modo Preferências a escolher o assunto de uma leitura.</p></article>
      </div>
      <p class="help-action"><a class="btn btn-primary" href="#/clubs">Ver meus clubes</a></p>
    </section>

    <section class="help-section" id="help-themes">
      <div class="section-head"><div><div class="eyebrow">Como o clube escolhe</div><h2>Modos de tema</h2><p class="muted">O organizador escolhe um modo ao criar o clube.</p></div></div>
      <div class="help-grid">
        <article class="card help-card"><span class="badge accent">Livre</span><h3>Tema livre</h3><p>A seleção pode considerar todos os livros disponíveis no catálogo, sem limitar a um tema. Livros que já estão no histórico de qualquer participante são deixados de fora quando há opções inéditas.</p></article>
        <article class="card help-card"><span class="badge accent">Fixo</span><h3>Tema fixo</h3><p>O organizador escolhe um ou mais temas. A seleção procura livros relacionados a pelo menos um deles. Os temas podem ser alterados depois na área de Organização do clube.</p></article>
        <article class="card help-card"><span class="badge accent">Preferências</span><h3>Preferências do clube</h3><p>O sistema usa os temas favoritos que os participantes salvaram no perfil. Ele tende a escolher temas que não foram usados recentemente. Se ninguém cadastrou preferências, a seleção usa o modo livre.</p></article>
        <article class="card help-card"><h3>Sorteio e livro do mês</h3><p>O organizador pode sortear uma sugestão e, se quiser, sortear outra antes de confirmar o livro. O ciclo de leitura começa depois dessa confirmação.</p></article>
      </div>
      <p class="help-action"><a class="btn btn-secondary" href="#/profile">Cadastrar temas favoritos</a></p>
    </section>

    <section class="help-section" id="help-history">
      <div class="section-head"><div><div class="eyebrow">Sua biblioteca pessoal</div><h2>Como adicionar livros ao histórico</h2><p class="muted">O histórico ajuda você a acompanhar suas leituras e evita que livros já lidos entrem na seleção inédita do clube.</p></div></div>
      <ol class="help-steps">
        <li><strong>Abra Explorar livros.</strong> Na aba Explorar, procure o título no acervo do BookClub. Em um livro, escolha “Já li” ou “Ver detalhes” e depois “Marcar como lido”.</li>
        <li><strong>Busque fora do acervo.</strong> Use a busca do Open Library na página Explorar e selecione “Adicionar aos lidos” no resultado.</li>
        <li><strong>Importe sua estante do Skoob.</strong> No Meu perfil, informe o usuário de um perfil público. Se o perfil exigir login, abra a opção “Meu perfil exige login” e importe com o token da sua própria sessão.</li>
        <li><strong>Continue lendo no clube.</strong> Ao atualizar seu progresso até a última página do livro do ciclo, ele é adicionado automaticamente ao seu histórico pessoal.</li>
      </ol>
      <p class="muted small">Para conferir, filtrar por tema ou remover um livro, abra <a href="#/profile">Meu perfil → Sua biblioteca</a>.</p>
      <p class="help-action"><a class="btn btn-primary" href="#/explore">Explorar livros</a><a class="btn btn-ghost" href="#/profile">Abrir meu perfil</a></p>
    </section>

    <section class="help-section" id="help-reading">
      <div class="section-head"><div><div class="eyebrow">Durante a leitura</div><h2>Leituras e recursos do clube</h2></div></div>
      <div class="help-grid">
        <article class="card help-card"><h3>Ciclo de leitura</h3><p>É uma leitura escolhida pelo clube. Cada ciclo registra o livro e o progresso dos participantes. O histórico do clube guarda as leituras anteriores.</p></article>
        <article class="card help-card"><h3>Progresso</h3><p>Cada participante atualiza a própria página atual. O progresso fica visível para o clube e pode ser atualizado até o total de páginas do livro.</p></article>
        <article class="card help-card"><h3>Histórico do clube</h3><p>É o arquivo de livros escolhidos nos ciclos do clube. Não é o mesmo que seu histórico pessoal, que reúne os livros que você já leu.</p></article>
        <article class="card help-card"><h3>Avaliação</h3><p>Depois de concluir uma leitura do clube, você pode registrar uma nota e uma impressão sobre o livro. Suas avaliações aparecem no perfil.</p></article>
        <article class="card help-card"><h3>Chat e enquetes</h3><p>Use o chat para conversar com o grupo. Enquetes ajudam os participantes a votar em opções compartilhadas no clube.</p></article>
        <article class="card help-card"><h3>Calendário e ranking</h3><p>O calendário reúne eventos do clube e confirmações de presença. O ranking permite acompanhar a atividade de leitura dos participantes.</p></article>
      </div>
      <p class="help-action"><a class="btn btn-secondary" href="#/clubs">Ir para meus clubes</a></p>
    </section>
  </div>`;
}
