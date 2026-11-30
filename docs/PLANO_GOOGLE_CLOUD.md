# Plano: backup e migração para o Google Cloud (faixa gratuita)

**Nada foi criado.** Cada comando abaixo é para o Vitor rodar, na ordem, quando decidir.
Limites lidos em 30/11/2026 em
<https://docs.cloud.google.com/free/docs/free-cloud-features>; confira antes de executar.

## 1. Desenho

```text
Navegador ── HTTPS ── Cloud Run (API + painel, 1 instância no máximo)
                          │ rede privada
                          ▼
                 VM e2-micro: PostgreSQL + scheduler
                          │ pg_dump diário
                          ▼
                 Cloud Storage (bucket privado)
```

| Peça | Serviço | Limite gratuito/mês | O que usamos |
| --- | --- | --- | --- |
| API + painel | Cloud Run | 2 mi pedidos, 180 mil vCPU-s, 360 mil GB-s | poucas pessoas |
| Banco + automações | VM `e2-micro`, `us-central1` | 1 VM, 30 GB de disco padrão, 1 GB de saída | banco de 8,6 MB |
| Backup | Cloud Storage, `us-central1` | 5 GB, 5 mil operações A | ~40 KB por backup |
| Segredos | Secret Manager | 6 versões ativas | 5 segredos |
| Imagem | Artifact Registry | 0,5 GB | guardar 1 versão (458 MB sem compressão) |

Por que não Cloud SQL: não há faixa gratuita permanente, só teste de 30 dias.

## 2. O que pode gerar custo

- A faixa gratuita **exige conta de faturamento**, e o que passar do limite é cobrado.
- IP externo da VM: a página oficial não informa o custo. **Confirmar antes de criar.**
  A VM precisa sair para a internet para baixar CAGED, RFB e IBGE.
- A RFB baixa vários GB por mês: é entrada de dados, não saída.
- Alerta de orçamento **avisa, não bloqueia**.
- Gemini: cota e uso dos dados dependem do plano; conferir no AI Studio.

## 3. A medir antes de migrar

| Risco | Como medir | Se falhar |
| --- | --- | --- |
| RFB (pandas em blocos) não cabe em 1 GB de RAM | `docker run --memory=900m` com a carga da RFB | rodar a RFB no Mac e enviar o backup |
| PostgreSQL + scheduler juntos em 1 GB | subir os dois com `--memory=900m` | Postgres com `shared_buffers` menor |
| Partida a frio do Cloud Run | cronometrar o primeiro acesso | aceitar; instância mínima é paga |

## 4. Etapa A: só o backup (recomendado começar aqui)

Já existe e foi testado localmente, com restauração num banco temporário:

```bash
uv run python -m src.scripts.backup_banco --testar postgresql:///postgres
```

`login_codigos`, `sessoes` e `api_tokens` vão **só com a estrutura, sem nenhuma linha**:
o banco restaurado aceita login, mas não leva emails, códigos nem tokens. Tabela nova
quebra um teste até alguém decidir como ela entra.

Para enviar, depois de instalar e autenticar o `gcloud`, criar o projeto e o alerta de
orçamento pelo console:

```bash
gcloud storage buckets create gs://NOME_UNICO --location=us-central1 --uniform-bucket-level-access --public-access-prevention
```

```bash
gcloud storage buckets update gs://NOME_UNICO --versioning
```

```bash
uv run python -m src.scripts.backup_banco --enviar gs://NOME_UNICO/joinville
```

Retenção sugerida: apagar após 90 dias (regra de ciclo de vida do bucket). Versões
antigas também contam nos 5 GB.

### Restaurar

```bash
gcloud storage cp "gs://NOME_UNICO/joinville/ARQUIVO.dump*" .
```

```bash
shasum -a 256 -c ARQUIVO.dump.sha256
```

```bash
pg_restore --exit-on-error --no-owner --dbname=BANCO_VAZIO ARQUIVO.dump
```

O backup já traz a versão do Alembic e a estrutura de todas as tabelas.

## 5. Etapa B: migração

1. Medir a seção 3. Parar se a RFB não couber e decidir o plano alternativo.
2. Criar projeto, faturamento, **alerta de orçamento**, e só então os recursos.
3. VM em `us-central1`, sem porta pública para o banco; regra de firewall só para a rede
   do Cloud Run. PostgreSQL com usuário próprio, sem superusuário.
4. Banco novo e vazio: `pg_restore` como na etapa A, e conferir as contagens.
5. Segredos no Secret Manager: `DATABASE_URL`, `SECRET_KEY` (nova), `SMTP_SENHA_APP`,
   `GEMINI_API_KEY`, `RFB_SHARE_TOKEN`.
6. Imagem no Artifact Registry e deploy no Cloud Run com:
   - `ENVIRONMENT=production` (já é o padrão da imagem), `SMTP_USUARIO`;
   - porta 8000, **no máximo 1 instância** e **1 worker**: os limites do chat ficam em
     memória por processo;
   - `FORWARDED_ALLOW_IPS` com o endereço interno do proxy, para o limite por IP
     enxergar o IP real. Sem isso, todos parecem o mesmo IP e 10 pedidos de código em
     15 minutos travam o login de todos. **Não usar `*`**: aí vale o primeiro IP do
     cabeçalho, que o próprio cliente pode inventar. Medir em teste qual endereço o app
     recebe antes de fixar.
7. Scheduler na VM com a mesma imagem (`python -m src.scheduler.run`).
8. Backup diário agendado na VM, com conta de serviço que só **cria** objetos no bucket.
9. Conferir: smoke test, login real, contagem das tabelas igual à origem, chat.

### Volta atrás

O Mac continua como está até o passo 9 passar. Para voltar: apontar de novo para o
ambiente local. Nada é apagado na origem. Dados novos gravados na nuvem voltam com o
backup mais recente.

## 6. Segurança na nuvem

- Conta de serviço por função (Cloud Run, backup), com o mínimo de permissão.
- Nenhuma chave de conta de serviço em arquivo: usar a identidade da própria VM/serviço.
- Emails de sessão ficam nos EUA: está dito no aviso de privacidade? **Atualizar
  `frontend/src/telas/Privacidade.tsx` na migração.**
