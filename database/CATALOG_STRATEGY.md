# Estratégia para um catálogo grande de livros

## Não importar “todos os livros” no primeiro momento

Para o MVP, um catálogo pequeno local é melhor para validar a regra do produto. Quando o sistema precisar de variedade real, a recomendação é usar um provedor como **Open Library** ou **Google Books** e armazenar localmente apenas os livros realmente consultados/selecionados, mais um conjunto popular pré-carregado.

Esse modelo reduz custo de armazenamento, tempo de importação e problemas de dados duplicados.

## Fonte pública usada no MVP

As capas do catálogo local usam o **Open Library Covers**, com URL derivada diretamente do ISBN. Isso não exige chave de API e evita salvar arquivos de imagem no SQLite. O banco guarda somente a URL em `books.cover_url`.

Exemplo de padrão: `https://covers.openlibrary.org/b/isbn/9780451524935-M.jpg`.

Para ampliar o catálogo, o projeto agora usa a **Open Library Search API** sob demanda: pesquisa no Open Library, normaliza ISBN/título/autor/páginas/capa, deduplica e persiste apenas os livros que o usuário decide adicionar ao catálogo local.

## Estratégia em camadas

1. O usuário busca um título/autor.
2. O backend procura primeiro no banco local.
3. Se houver poucos resultados, consulta o provedor externo.
4. Normaliza os resultados para o modelo interno e deduplica por identificadores.
5. Salva em cache os livros usados por perfis ou clubes.
6. O algoritmo do clube trabalha somente com IDs internos confiáveis.

## Busca

Até algumas centenas de milhares de obras, PostgreSQL com índices B-tree, `pg_trgm` e full-text search costuma ser suficiente. Um motor como OpenSearch/Elasticsearch/Meilisearch só deve entrar quando métricas reais mostrarem necessidade de ranking, tolerância a erros e volume que justifique a complexidade adicional.

## Índices importantes

- identificador externo / ISBN: unicidade e deduplicação;
- título normalizado e autor para busca;
- `book_themes(theme_id, book_id)` para seleção temática;
- `user_read_books(user_id, book_id)` e índice inverso por `book_id`;
- `group_members(group_id, user_id)` para formar rapidamente o conjunto de membros.

## Escolha aleatória em escala

`ORDER BY RANDOM()` fica caro em tabelas muito grandes. Em produção, prefira uma destas estratégias:

- manter uma coluna de chave aleatória indexável e buscar o próximo valor;
- sortear IDs/faixas válidas e validar os critérios;
- manter pools materializados por tema, atualizados de forma incremental.

O MVP atual usa uma lista pequena em memória, adequada ao desenvolvimento local, e deixa essa otimização para a etapa em que o catálogo real for integrado.

