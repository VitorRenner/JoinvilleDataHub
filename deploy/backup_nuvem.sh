#!/usr/bin/env bash
# Envia um backup dos dados ao Cloud Storage, num bucket privado.
# Uso: deploy/backup_nuvem.sh ID_DO_PROJETO
set -euo pipefail
cd "$(dirname "$0")/.."

PROJETO="${1:?uso: deploy/backup_nuvem.sh ID_DO_PROJETO}"
BUCKET="gs://${PROJETO}-joinville-backup"
g() { gcloud --project="$PROJETO" --quiet "$@"; }

if ! g storage buckets describe "$BUCKET" >/dev/null 2>&1; then
  g storage buckets create "$BUCKET" --location=us-east1 \
    --uniform-bucket-level-access --public-access-prevention
  REGRA="$(mktemp)"
  echo '{"rule":[{"action":{"type":"Delete"},"condition":{"age":90}}]}' >"$REGRA"
  g storage buckets update "$BUCKET" --lifecycle-file="$REGRA"
  rm -f "$REGRA"
fi

uv run --frozen python -m src.scripts.backup_banco \
  --testar postgresql:///postgres --enviar "$BUCKET/dados"
g storage ls "$BUCKET/dados/" | tail -2
