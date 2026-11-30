#!/usr/bin/env bash
# Publica no Cloud Run. Pode ser repetido: cria só o que falta.
#
# Antes: gcloud auth login, projeto com faturamento e .env.producao
# (uv run python -m src.scripts.preparar_nuvem).
#
# Uso: deploy/publicar.sh ID_DO_PROJETO
set -euo pipefail
cd "$(dirname "$0")/.."

PROJETO="${1:?uso: deploy/publicar.sh ID_DO_PROJETO}"
REGIAO="us-east1"
SERVICO="joinville-data-hub"
CONTA="jdh-api@${PROJETO}.iam.gserviceaccount.com"
SEGREDOS=(DATABASE_URL SECRET_KEY SMTP_SENHA_APP GEMINI_API_KEY)

falhar() { echo "Parei: $1" >&2; exit 1; }
g() { gcloud --project="$PROJETO" --quiet "$@"; }
valor() { grep "^$1=" .env.producao | cut -d= -f2-; }

command -v gcloud >/dev/null || falhar "instale o Google Cloud CLI."
[ -f .env.producao ] || falhar "rode antes: uv run python -m src.scripts.preparar_nuvem"
gcloud auth list --filter=status:ACTIVE --format='value(account)' | grep -q . \
  || falhar "rode antes: gcloud auth login"
CONTA_FATURAMENTO="$(g billing projects describe "$PROJETO" \
  --format='value(billingAccountName)' | sed 's#billingAccounts/##')"
[ -n "$CONTA_FATURAMENTO" ] || falhar "o projeto $PROJETO não tem faturamento ativado."

echo "1/6 Serviços"
g services enable run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com secretmanager.googleapis.com \
  storage.googleapis.com billingbudgets.googleapis.com

echo "2/6 Alerta de orçamento (avisa, não bloqueia)"
if ! gcloud billing budgets list --billing-account="$CONTA_FATURAMENTO" \
  --billing-project="$PROJETO" --format='value(displayName)' | grep -qx "$SERVICO"; then
  gcloud billing budgets create --billing-account="$CONTA_FATURAMENTO" \
    --billing-project="$PROJETO" --quiet \
    --display-name="$SERVICO" --budget-amount=5 \
    --filter-projects="projects/$PROJETO" \
    --threshold-rule=percent=0.2 --threshold-rule=percent=1.0 >/dev/null \
    || falhar "não consegui criar o alerta de orçamento; sem ele não publico."
fi

echo "3/6 Permissões mínimas"
g iam service-accounts describe "$CONTA" >/dev/null 2>&1 \
  || g iam service-accounts create jdh-api --display-name="Joinville Data Hub" >/dev/null
NUMERO="$(g projects describe "$PROJETO" --format='value(projectNumber)')"
g projects add-iam-policy-binding "$PROJETO" --condition=None \
  --member="serviceAccount:${NUMERO}-compute@developer.gserviceaccount.com" \
  --role=roles/run.builder >/dev/null

echo "4/6 Segredos"
for nome in "${SEGREDOS[@]}"; do
  [ -n "$(valor "$nome")" ] || falhar "$nome vazio em .env.producao"
  g secrets describe "$nome" >/dev/null 2>&1 \
    || g secrets create "$nome" --replication-policy=automatic >/dev/null
  # Por entrada padrão: o valor não aparece na tela nem na lista de processos.
  # Só cria versão nova se mudou: a faixa gratuita tem 6 versões ativas.
  if [ "$(g secrets versions access latest --secret="$nome" 2>/dev/null || true)" \
    != "$(valor "$nome")" ]; then
    valor "$nome" | tr -d '\n' | g secrets versions add "$nome" --data-file=- >/dev/null
  fi
  g secrets add-iam-policy-binding "$nome" --member="serviceAccount:$CONTA" \
    --role=roles/secretmanager.secretAccessor >/dev/null
done

# Trava: nenhum arquivo de segredo pode ir para o Cloud Build
if g meta list-files-for-upload . | grep -E '(^|/)\.env|^data/'; then
  falhar "arquivo sensível na lista de envio (veja .gcloudignore)."
fi

echo "5/6 Publicação (alguns minutos)"
g run deploy "$SERVICO" --source=. --region="$REGIAO" \
  --service-account="$CONTA" --allow-unauthenticated \
  --port=8080 --cpu=1 --memory=512Mi --min-instances=0 --max-instances=1 \
  --command=gunicorn \
  --args="-w,1,--threads,8,-k,uvicorn.workers.UvicornWorker,-b,0.0.0.0:8080,src.api.app:app" \
  --set-env-vars="ENVIRONMENT=production,CORS_ORIGINS=[],SMTP_USUARIO=$(valor SMTP_USUARIO)" \
  --set-secrets="$(printf '%s=%s:latest,' $(for s in "${SEGREDOS[@]}"; do echo "$s" "$s"; done) | sed 's/,$//')"

echo "6/6 Conferência"
URL="$(g run services describe "$SERVICO" --region="$REGIAO" --format='value(status.url)')"
curl --fail --silent --show-error --max-time 60 "$URL/health" >/dev/null \
  || falhar "o site subiu, mas /health não respondeu."
[ "$(curl -s -o /dev/null -w '%{http_code}' "$URL/caged/")" = 401 ] \
  || falhar "os dados deveriam exigir login."

echo
echo "  Site no ar: $URL/painel"
echo
