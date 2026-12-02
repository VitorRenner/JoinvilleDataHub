# Deploy: Vercel + Neon + backup no Google Drive

**Site publicado em 02/12/2026** (https://joinville-data-hub.vercel.app). Cada passo abaixo é para o
Vitor rodar. Substitui o plano Cloud Run de [HOSPEDAGEM_GRATUITA.md](HOSPEDAGEM_GRATUITA.md).

## Desenho

```text
Navegador ── HTTPS ── joinville-data-hub.vercel.app  (Vercel, São Paulo: gru1)
                        /painel/  painel React (gráficos e análises)
                        /caged, /rfb, /perguntar…  API FastAPI (função Python)
                                   │ TLS
                                   ▼
                        Neon: PostgreSQL 18 (São Paulo)
                                   ▲              │
   GitHub Actions ─ atualizações ──┘              │ pg_dump diário (6h30)
   (CAGED, CEMPRE, RFB, IBGE)                     ▼
                                   Google Drive: pasta joinville-data-hub-backup
```

| Peça | Onde | Arquivo |
| --- | --- | --- |
| Painel + API | Vercel (mesma origem: cookie de sessão funciona sem CORS) | `vercel.json`, `pyproject.toml` (`[tool.vercel]`), `deploy/vercel_build.sh` |
| Banco | Neon (conta própria), `DATABASE_URL` enviado à Vercel por `publicar_vercel.sh` | `.env.producao` |
| Migrações | No build da Vercel, **só em produção**, pela conexão direta | `deploy/vercel_build.sh` |
| Atualizações | GitHub Actions, nos mesmos horários de `src/scheduler/agenda.py` | `.github/workflows/atualizacoes.yml`, `src/scheduler/executar.py` |
| Backup | GitHub Actions → Google Drive pelo rclone (acesso só aos arquivos que ele criou) | `.github/workflows/backup.yml`, `deploy/configurar_actions.sh` |

Por que o agendamento saiu da API: a Vercel não mantém processo ligado (o APScheduler
não roda lá) e a função tem tempo máximo de minutos; a RFB leva cerca de 1h30 e baixa
vários GB. No GitHub Actions o job pode durar até 6 h.

## Passo a passo

1. **Conta e nomes.** Crie (ou use) a conta na Vercel ligada ao GitHub. Projeto:
   `joinville-data-hub`. Resultado: o endereço será `https://joinville-data-hub.vercel.app`
   se o nome estiver livre.

2. **Banco.** Já existe: Neon em São Paulo (`sa-east-1`, PostgreSQL 18), preparado em
   30/11/2026 por `preparar_nuvem`, com a URL em `.env.producao`. Não crie outro na Vercel.
   Conferido em 02/12/2026: responde e tem os dados.

3. **Código no GitHub.** A Vercel publica a branch padrão (`master`) e o GitHub só roda
   os agendamentos da branch padrão: estas mudanças precisam estar em `master`.

4. **Publicar** (instale a CLI uma vez com `npm i -g vercel` e entre com `vercel login`):

   ```bash
   deploy/publicar_vercel.sh
   ```

   Resultado: variáveis de produção enviadas, deploy feito e conferido (`/health` responde,
   `/caged/` exige login, `/painel/` carrega).

5. **Cliente OAuth próprio do Drive** (sem cartão; o `client_id` compartilhado do rclone
   está sendo desligado em 2026). No Google Cloud, projeto `joinville-data-hub`:
   - *APIs e serviços > Biblioteca > Google Drive API > Ativar*.
   - *Google Auth Platform > Primeiros passos*: nome "Joinville Data Hub backup", público
     **Externo**, seu email nos contatos.
   - *Público-alvo > Publicar app* (status **Em produção**). Em "Teste", o acesso vence em
     7 dias. O escopo `drive.file` não é sensível: não pede verificação do Google.
   - *Clientes > Criar cliente > App para computador*, nome `rclone`. Guarde o ID e a
     chave secreta.

6. **Backup e segredos do GitHub** (uma vez; precisa de `brew install rclone` e
   `gh auth login`). O script pede o ID e a chave do passo 5:

   ```bash
   deploy/configurar_actions.sh
   ```

   O navegador abre: entre com a conta do Drive (vitor.rogge.renner.vrr) e permita.
   Resultado: pasta `joinville-data-hub-backup` no Drive e os secrets
   `RCLONE_DRIVE_TOKEN`, `RCLONE_CLIENT_ID`, `RCLONE_CLIENT_SECRET`, `DATABASE_URL` e
   `RFB_SHARE_TOKEN` gravados no GitHub.

7. **Merge do PR no `master`.** Os agendamentos do GitHub só rodam na branch padrão.

8. **Primeira rodada manual.** Em *Actions*, rode "Backup no Google Drive" e depois
   "Atualizações dos dados" com `ibge` (a mais rápida). Resultado: arquivo `.dump` na
   pasta do Drive e uma linha nova em Automações no painel.

9. **Desligar o scheduler do Mac** depois que as atualizações na nuvem passarem, para
   não haver duas cargas.

## O que conferir no ar (não dá para testar antes)

- **Email:** o Gmail (porta 587) precisa aceitar envio a partir da Vercel. Peça um código
  de login real.
- **IP nos limites:** `src/core/rede.py` usa `X-Vercel-Forwarded-For`. Peça código pelo
  celular (4G) e pelo Wi-Fi e veja se os limites são independentes.
- **FTP do CAGED e servidor da RFB** a partir do GitHub (servidores nos EUA): rode cada
  fonte uma vez à mão. A primeira carga do CAGED baixa todas as competências; as
  seguintes usam o cache do Actions.
- **Limite do chat** (`src/agent/limites.py`) é em memória por instância: com mais de uma
  instância da Vercel no ar, o teto real é maior. A cota do próprio Gemini continua valendo.

## Custos e limites

- Vercel Hobby é gratuito, mas **só para uso não comercial**. Se o projeto for da empresa
  do estágio, o plano certo é o Pro.
- Neon grátis: o banco tem ~9 MB, bem abaixo do limite (confira o atual no painel do
  Neon). Ele dorme quando parado; o primeiro acesso depois disso demora mais.
- Google Drive: sem cartão; cada backup tem ~40 KB (cerca de 15 MB por ano). O Cloud
  Storage foi descartado porque exige cartão mesmo na faixa gratuita.
- GitHub Actions: grátis em repositório público; em privado, 2.000 min/mês.

## Voltar atrás

Nada é apagado no Mac. Para tirar do ar: *Vercel > Project > Settings > Delete Project*.
Os backups ficam na pasta do Drive até você apagar. O caminho Cloud Run (`deploy/publicar.sh`, `Dockerfile`)
continua no repositório como alternativa.
