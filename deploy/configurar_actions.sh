#!/usr/bin/env bash
# Prepara o GitHub Actions: backup diário no Google Drive e atualizações dos dados.
# Pode ser repetido.
#
# 1. Autoriza o rclone no Google Drive (abre o navegador uma vez). O acesso é
#    "drive.file": o rclone só enxerga os arquivos que ele mesmo criou.
# 2. Cria a pasta joinville-data-hub-backup no Drive.
# 3. Grava no GitHub, sem mostrar os valores: RCLONE_DRIVE_TOKEN,
#    RCLONE_CLIENT_ID, RCLONE_CLIENT_SECRET, DATABASE_URL (de .env.producao)
#    e RFB_SHARE_TOKEN (de .env).
#
# Antes: brew install rclone, gh auth login e um cliente OAuth próprio do tipo
# "App para computador" no Google Cloud (o client_id compartilhado do rclone está
# sendo desligado). Passo a passo em docs/DEPLOY_VERCEL.md.
# Uso: deploy/configurar_actions.sh
set -euo pipefail
cd "$(dirname "$0")/.."

REMOTO="jdh-drive"
PASTA="joinville-data-hub-backup"

falhar() { echo "Parei: $1" >&2; exit 1; }
# Lê um campo do remoto na configuração local do rclone, sem mostrar na tela
campo() {
  rclone config dump | python3 -c \
    'import json, sys; print(json.load(sys.stdin).get(sys.argv[1], {}).get(sys.argv[2], ""), end="")' \
    "$REMOTO" "$1"
}
valor() { grep "^$1=" "$2" | cut -d= -f2-; }

command -v rclone >/dev/null || falhar "instale o rclone: brew install rclone"
gh auth status >/dev/null 2>&1 || falhar "rode antes: gh auth login"
[ -f .env.producao ] || falhar "falta o .env.producao (uv run python -m src.scripts.preparar_nuvem)"
[ -n "$(valor DATABASE_URL .env.producao)" ] || falhar "DATABASE_URL vazio em .env.producao"
RFB="$(valor RFB_SHARE_TOKEN .env 2>/dev/null || true)"
[ -n "$RFB" ] && [ "$RFB" != "coloque_o_token_aqui" ] || falhar "RFB_SHARE_TOKEN vazio no .env"

echo "1/3 Google Drive"
# Remoto sem client_id próprio (criado antes) é refeito
if [ -z "$(campo client_id)" ]; then
  read -rp "    Cole o ID do cliente (termina em .apps.googleusercontent.com): " CLIENTE_ID
  read -rsp "    Cole a chave secreta do cliente (não aparece na tela): " CLIENTE_SEGREDO
  echo
  [[ "$CLIENTE_ID" == *.apps.googleusercontent.com ]] || falhar "ID do cliente inválido."
  [ -n "$CLIENTE_SEGREDO" ] || falhar "chave secreta vazia."
  rclone config delete "$REMOTO" 2>/dev/null || true
  echo "    O navegador vai abrir: entre com a conta do Drive de 5 TB"
  echo "    (vitor.rogge.renner.vrr) e clique em Permitir."
  rclone config create "$REMOTO" drive scope=drive.file \
    client_id="$CLIENTE_ID" client_secret="$CLIENTE_SEGREDO" >/dev/null
fi

echo "2/3 Pasta $PASTA"
rclone mkdir "$REMOTO:$PASTA"
rclone lsf "$REMOTO:" --dirs-only | grep -qx "$PASTA/" \
  || falhar "não consegui criar a pasta no Drive."

echo "3/3 Segredos do GitHub"
# Pela entrada padrão: nenhum valor aparece na tela nem na lista de processos
for nome in token client_id client_secret; do
  case "$nome" in
    token) secreto=RCLONE_DRIVE_TOKEN ;;
    client_id) secreto=RCLONE_CLIENT_ID ;;
    client_secret) secreto=RCLONE_CLIENT_SECRET ;;
  esac
  campo "$nome" | gh secret set "$secreto"
done
printf '%s' "$(valor DATABASE_URL .env.producao)" | gh secret set DATABASE_URL
printf '%s' "$RFB" | gh secret set RFB_SHARE_TOKEN

echo
echo "  Pronto. Pasta no Drive: $PASTA"
echo "  Teste em GitHub > Actions > \"Backup no Google Drive\" > Run workflow."
echo
