# Hospedagem gratuita na internet

> **Substituído em 02/12/2026:** a hospedagem escolhida é Vercel + Neon, com backup no
> Google Cloud. Veja [DEPLOY_VERCEL.md](DEPLOY_VERCEL.md). O texto abaixo fica como histórico.

**Preparado; nada foi criado nem publicado ainda.** Pesquisa de 30/11/2026; conferir os limites antes.

## Recomendação: Cloud Run + Neon

```text
Navegador ── HTTPS (*.run.app) ── Cloud Run: API + painel
                                      │ TLS
                                      ▼
                              Neon: PostgreSQL gratuito
                                      ▲
                       Mac: scheduler (atualizações e RFB)
```

| Opção | Custo | A favor | Contra |
| --- | --- | --- | --- |
| **Cloud Run + Neon** | R$ 0 dentro dos limites | é Google Cloud (candidatura), HTTPS pronto, Neon sem cartão | Cloud Run exige conta de faturamento; o banco fica fora do Google |
| Cloud Run + VM `e2-micro` ([plano](PLANO_GOOGLE_CLOUD.md)) | R$ 0, com IP externo a confirmar | tudo no Google | 1 GB de RAM, VM para cuidar, RFB pode não caber |
| Render grátis | R$ 0 | simples | **bloqueia SMTP (25, 465, 587): o código por email não sai** |
| Túnel a partir do Mac | R$ 0 | nada para migrar | só funciona com o Mac ligado |

Limites usados na decisão: Neon grátis, 1 GB por projeto (o banco tem 8,6 MB), 100
horas-CU por mês, desliga após 5 min parado e não cobra excedente; Cloud Run, 2 milhões
de pedidos por mês. O banco dorme, então o primeiro acesso depois de um tempo demora mais.

Manter o scheduler no Mac resolve a RFB (vários GB, cerca de 1h30), que não cabe bem no
Cloud Run. Custo disso: as atualizações só rodam com o Mac ligado.

## Antes de publicar (obrigatório)

- [x] Gmail configurado e envio aceito.
- [ ] Entrega confirmada em Gmail, Outlook e Univille.
- [x] `SECRET_KEY` nova, só para produção (gerada por `preparar_nuvem`).
- [x] Commit.
- [x] Alerta de orçamento (criado por `publicar.sh`). Ele avisa, **não bloqueia** cobrança.
- [ ] Cota do Gemini conferida: com login aberto, qualquer pessoa usa a cota (200
      perguntas por dia no total).
- [x] Aviso de privacidade atualizado.
- [ ] Conferir no ar o IP usado nos limites.

## Passos

Decisão: Cloud Run + Neon, na região `us-east1` (pedido de hospedagem do Vitor em
30/11/2026; Neon é a recomendação, por exigir menos passos).

1. **Vitor:** criar o projeto no Google Cloud e ativar o faturamento.
2. **Vitor:** criar o banco no Neon (região AWS US East 1) e copiar a URL de conexão com:

   ```bash
   uv run python -m src.scripts.preparar_nuvem
   ```

   O script reconhece a cópia, restaura um backup novo, confere as contagens e grava
   `.env.producao` (fora do Git). Recusa um banco que já tenha tabelas.
3. **Vitor:** `gcloud auth login` (o Google Cloud CLI precisa estar instalado).
4. Publicar:

   ```bash
   deploy/publicar.sh ID_DO_PROJETO
   ```

   Cria alerta de orçamento, conta de serviço só com acesso aos segredos, publica com no
   máximo 1 instância e confere `/health` e que os dados exigem login. Pode ser repetido.
5. Backup na nuvem: `deploy/backup_nuvem.sh ID_DO_PROJETO`.

O limite por IP usa o último endereço do `X-Forwarded-For` no Cloud Run
(`src/core/rede.py`). **Conferir no ar** com uma conexão de celular.

Atenção ao Artifact Registry: cada publicação guarda uma imagem, e a faixa gratuita é de
0,5 GB. Apagar versões antigas.

Pendente: o scheduler do Mac ainda atualiza o banco local, não o do Neon.

Volta atrás: nada é apagado no Mac. Para tirar do ar:
`gcloud run services delete joinville-data-hub --region=us-east1`.

## Fontes

- Neon: <https://neon.com/faqs/free-plan-limits-and-quotas>
- Cloud Run: <https://docs.cloud.google.com/free/docs/free-cloud-features>
- Render e SMTP: <https://render.com/changelog/free-web-services-will-no-longer-allow-outbound-traffic-to-smtp-ports>
- Email no Google Cloud: <https://docs.cloud.google.com/compute/docs/sending-mail>
