#!/usr/bin/env bash
# Atualiza o código a partir do GitHub e republica o site.
#
# Uso: ./scripts/deploy.sh [--skip-tests] [--no-pull] [--branch NOME]
#
# - Só o container "app" é reconstruído; o "tunnel" continua rodando, então a
#   URL pública (trycloudflare.com) não muda.
# - O banco fica no volume "bookclub-data" e nunca é apagado por este script.
set -euo pipefail

cd "$(dirname "$0")/.."

SKIP_TESTS=0
NO_PULL=0
BRANCH="main"

while [ $# -gt 0 ]; do
  case "$1" in
    --skip-tests) SKIP_TESTS=1 ;;
    --no-pull) NO_PULL=1 ;;
    --branch) BRANCH="${2:?informe o nome da branch}"; shift ;;
    -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
    *) echo "Opção desconhecida: $1" >&2; exit 2 ;;
  esac
  shift
done

step() { printf '\n==> %s\n' "$1"; }

if [ "$NO_PULL" -eq 0 ]; then
  step "Verificando alterações locais"
  if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "Há alterações locais não commitadas. Faça commit/stash ou use --no-pull." >&2
    exit 1
  fi

  step "Atualizando código (branch $BRANCH)"
  PREVIOUS="$(git rev-parse --short HEAD)"
  git fetch origin "$BRANCH"
  git checkout "$BRANCH"
  git pull --ff-only origin "$BRANCH"
  echo "Versão: $PREVIOUS -> $(git rev-parse --short HEAD)"
fi

if [ "$SKIP_TESTS" -eq 0 ]; then
  step "Executando testes"
  if ! docker compose --profile test run --rm --build tests; then
    echo "Testes falharam: o site em produção NÃO foi alterado." >&2
    exit 1
  fi
fi

step "Reconstruindo e reiniciando o site"
docker compose up -d --build app tunnel

step "Aguardando o site ficar saudável"
status=""
for _ in $(seq 1 30); do
  status="$(docker compose ps --format '{{.Health}}' app)"
  [ "$status" = "healthy" ] && break
  sleep 2
done
if [ "$status" != "healthy" ]; then
  echo "O container app não ficou saudável. Veja: docker compose logs app --tail 50" >&2
  exit 1
fi

docker image prune -f >/dev/null

step "Pronto"
docker compose ps
URL="$(docker compose logs tunnel 2>&1 | grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' | tail -1 || true)"
echo
echo "Endereço público: ${URL:-não encontrado (veja: docker compose logs tunnel)}"
