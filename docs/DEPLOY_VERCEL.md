# Deploy: Vercel + Neon + backup no Google Cloud

**Preparado em 02/12/2026; nada foi publicado nem criado.** Cada passo abaixo é para o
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
                                   Cloud Storage: joinville-data-hub-backup (us-east1)
```

| Peça | Onde | Arquivo |
| --- | --- | --- |
| Painel + API | Vercel (mesma origem: cookie de sessão funciona sem CORS) | `vercel.json`, `pyproject.toml` (`[tool.vercel]`), `deploy/vercel_build.sh` |
| Banco | Neon (conta própria), `DATABASE_URL` enviado à Vercel por `publicar_vercel.sh` | `.env.producao` |
| Migrações | No build da Vercel, **só em produção**, pela conexão direta | `deploy/vercel_build.sh` |
| Atualizações | GitHub Actions, nos mesmos horários de `src/scheduler/agenda.py` | `.github/workflows/atualizacoes.yml`, `src/scheduler/executar.py` |
| Backup | GitHub Actions → Cloud Storage, login sem chave (Workload Identity) | `.github/workflows/backup.yml`, `deploy/configurar_backup_gcp.sh` |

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

5. **Backup no Google Cloud.** Com `gcloud auth login` e um projeto com faturamento
   (sugestão de ID: `joinville-data-hub`):

   ```bash
   deploy/configurar_backup_gcp.sh joinville-data-hub
   ```

   Resultado: bucket privado `joinville-data-hub-backup` (apaga arquivos com mais de 90
   dias), conta que só **cria** arquivos nele (não lê nem apaga) e as três variáveis
   `gh variable set …` impressas na tela para você rodar.

6. **Segredos do GitHub** (*Settings > Secrets and variables > Actions > Secrets*):
   - `DATABASE_URL`: o mesmo de `.env.producao` (conexão direta).
   - `RFB_SHARE_TOKEN`: o mesmo do `.env`.

7. **Primeira rodada manual.** Em *Actions*, rode "Backup no Google Cloud" e depois
   "Atualizações dos dados" com `ibge` (a mais rápida). Resultado: arquivo `.dump` no
   bucket e uma linha nova em Automações no painel.

8. **Desligar o scheduler do Mac** depois que as atualizações na nuvem passarem, para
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
- Cloud Storage: 5 GB grátis em `us-east1`; cada backup tem ~40 KB.
- GitHub Actions: grátis em repositório público; em privado, 2.000 min/mês.

## Voltar atrás

Nada é apagado no Mac. Para tirar do ar: *Vercel > Project > Settings > Delete Project*.
O backup fica no bucket por 90 dias. O caminho Cloud Run (`deploy/publicar.sh`, `Dockerfile`)
continua no repositório como alternativa.
