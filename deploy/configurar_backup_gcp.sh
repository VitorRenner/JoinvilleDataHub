#!/usr/bin/env bash
# Prepara o backup diário no Cloud Storage feito pelo GitHub Actions
# (.github/workflows/backup.yml). Pode ser repetido: cria só o que falta.
#
# Cria: bucket privado (apaga arquivos com mais de 90 dias), conta de serviço que
# só CRIA arquivos nesse bucket (não lê nem apaga) e o login do GitHub sem chave
# (Workload Identity Federation), aceito só para este repositório.
#
# Antes: gcloud auth login e projeto com faturamento ativado.
# Uso: deploy/configurar_backup_gcp.sh ID_DO_PROJETO [NOME_DO_BUCKET]
# Sugestão de ID do projeto: joinville-data-hub
set -euo pipefail
cd "$(dirname "$0")/.."

PROJETO="${1:?uso: deploy/configurar_backup_gcp.sh ID_DO_PROJETO}"
# us-east1: região da faixa gratuita do Cloud Storage (5 GB)
REGIAO="us-east1"
# Nome de bucket é global: se já existir em outra conta, passe outro nome
BUCKET="${2:-joinville-data-hub-backup}"
CONTA_NOME="jdh-backup"
CONTA="${CONTA_NOME}@${PROJETO}.iam.gserviceaccount.com"
POOL="github"
PROVEDOR="github-actions"
REPO="$(git remote get-url origin | sed -E 's#(git@github.com:|https://github.com/)##; s#\.git$##')"

falhar() { echo "Parei: $1" >&2; exit 1; }
g() { gcloud --project="$PROJETO" --quiet "$@"; }

command -v gcloud >/dev/null || falhar "instale o Google Cloud CLI."
gcloud auth list --filter=status:ACTIVE --format='value(account)' | grep -q . \
  || falhar "rode antes: gcloud auth login"
[[ "$REPO" == */* ]] || falhar "não reconheci o repositório do GitHub em origin."

echo "1/4 Serviços"
g services enable storage.googleapis.com iam.googleapis.com \
  iamcredentials.googleapis.com sts.googleapis.com

echo "2/4 Bucket gs://$BUCKET"
if ! g storage buckets describe "gs://$BUCKET" >/dev/null 2>&1; then
  g storage buckets create "gs://$BUCKET" --location="$REGIAO" \
    --uniform-bucket-level-access --public-access-prevention
  REGRA="$(mktemp)"
  echo '{"rule":[{"action":{"type":"Delete"},"condition":{"age":90}}]}' >"$REGRA"
  g storage buckets update "gs://$BUCKET" --lifecycle-file="$REGRA"
  rm -f "$REGRA"
fi

echo "3/4 Conta de serviço (só cria arquivos no bucket)"
g iam service-accounts describe "$CONTA" >/dev/null 2>&1 \
  || g iam service-accounts create "$CONTA_NOME" --display-name="Backup Joinville" >/dev/null
g storage buckets add-iam-policy-binding "gs://$BUCKET" \
  --member="serviceAccount:$CONTA" --role=roles/storage.objectCreator >/dev/null

echo "4/4 Login do GitHub sem chave (só $REPO)"
NUMERO="$(g projects describe "$PROJETO" --format='value(projectNumber)')"
g iam workload-identity-pools describe "$POOL" --location=global >/dev/null 2>&1 \
  || g iam workload-identity-pools create "$POOL" --location=global \
    --display-name="GitHub Actions" >/dev/null
g iam workload-identity-pools providers describe "$PROVEDOR" --location=global \
  --workload-identity-pool="$POOL" >/dev/null 2>&1 \
  || g iam workload-identity-pools providers create-oidc "$PROVEDOR" \
    --location=global --workload-identity-pool="$POOL" \
    --issuer-uri="https://token.actions.githubusercontent.com" \
    --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
    --attribute-condition="assertion.repository == '$REPO'" >/dev/null
g iam service-accounts add-iam-policy-binding "$CONTA" \
  --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/projects/$NUMERO/locations/global/workloadIdentityPools/$POOL/attribute.repository/$REPO" \
  >/dev/null

cat <<FIM

Pronto. No GitHub (Settings > Secrets and variables > Actions > Variables), crie:

  GCP_WIF_PROVIDER = projects/$NUMERO/locations/global/workloadIdentityPools/$POOL/providers/$PROVEDOR
  GCP_SA_EMAIL     = $CONTA
  GCS_BUCKET       = $BUCKET

Ou, com o gh autenticado:

  gh variable set GCP_WIF_PROVIDER --body "projects/$NUMERO/locations/global/workloadIdentityPools/$POOL/providers/$PROVEDOR"
  gh variable set GCP_SA_EMAIL --body "$CONTA"
  gh variable set GCS_BUCKET --body "$BUCKET"
FIM
