#!/usr/bin/env bash
# Publica na Vercel (painel + API). Pode ser repetido.
#
# Antes:
#   1. npm i -g vercel && vercel login
#   2. Banco Neon com os dados, preparado por:
#      uv run python -m src.scripts.preparar_nuvem
#      (esse script também gera o .env.producao, fora do Git)
#
# Uso: deploy/publicar_vercel.sh
set -euo pipefail
cd "$(dirname "$0")/.."

# Nome do projeto = endereço: https://joinville-data-hub.vercel.app
PROJETO="joinville-data-hub"
SEGREDOS=(SECRET_KEY SMTP_USUARIO SMTP_SENHA_APP GEMINI_API_KEY)

falhar() { echo "Parei: $1" >&2; exit 1; }
valor() { grep "^$1=" .env.producao | cut -d= -f2-; }
definir() {
  # Pela entrada padrão: o valor não aparece na tela nem na lista de processos
  printf '%s' "$2" | vercel env add "$1" --environment production --force >/dev/null
}

command -v vercel >/dev/null || falhar "instale a Vercel CLI: npm i -g vercel"
vercel whoami >/dev/null 2>&1 || falhar "rode antes: vercel login"
[ -f .env.producao ] || falhar "rode antes: uv run python -m src.scripts.preparar_nuvem"
[ -d .vercel ] || vercel link --yes --project "$PROJETO"

echo "1/4 Banco"
# Banco Neon (São Paulo) já preparado por preparar_nuvem, com a conexão direta:
# serve para a API e para as migrações do build
[ -n "$(valor DATABASE_URL)" ] || falhar "DATABASE_URL vazio em .env.producao"
definir DATABASE_URL "$(valor DATABASE_URL)"

echo "2/4 Variáveis de produção"
for nome in "${SEGREDOS[@]}"; do
  [ -n "$(valor "$nome")" ] || falhar "$nome vazio em .env.producao"
  definir "$nome" "$(valor "$nome")"
done
definir ENVIRONMENT production
# Painel e API na mesma origem: nenhum outro site liberado no CORS
definir CORS_ORIGINS '[]'

echo "3/4 Publicação (alguns minutos)"
vercel deploy --prod --yes >/dev/null
# Confere o domínio de produção: a URL de cada deploy fica atrás da proteção da
# Vercel (302 para o login) e daria um falso resultado aqui
URL="https://$PROJETO.vercel.app"
codigo() { curl -s -o /dev/null -w '%{http_code}' --max-time 60 "$URL$1"; }

echo "4/4 Conferência"
[ "$(codigo /health)" = 200 ] \
  || falhar "o site subiu, mas /health não respondeu (veja: vercel logs $URL)."
[ "$(codigo /caged/)" = 401 ] \
  || falhar "os dados deveriam exigir login."
curl --fail --silent --max-time 30 "$URL/painel/" | grep -q '<div id="raiz"' \
  || falhar "o painel não respondeu em /painel/."

echo
echo "  Publicado e conferido: $URL/painel/"
echo
