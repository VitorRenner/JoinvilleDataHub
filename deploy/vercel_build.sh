#!/usr/bin/env bash
# Build na Vercel: roda depois de instalar as dependências Python.
# 1) compila o painel (frontend/dist, servido pela própria API em /painel);
# 2) só em produção, aplica as migrações no banco (Neon).
set -euo pipefail
cd "$(dirname "$0")/.."

echo "Compilando o painel…"
(cd frontend && npm ci && npm run build)

if [ "${VERCEL_ENV:-}" != "production" ]; then
  echo "Ambiente ${VERCEL_ENV:-local}: migrações puladas (só produção altera o banco)."
  exit 0
fi

if [ -z "${DATABASE_URL:-}" ]; then
  echo "Parei: DATABASE_URL não configurada na Vercel (Storage > Neon)." >&2
  exit 1
fi

echo "Aplicando migrações…"
# Conexão direta: o pooler do Neon (PgBouncer) não serve para DDL/migrações
DATABASE_URL="${DATABASE_URL_UNPOOLED:-$DATABASE_URL}" python -m alembic upgrade head
