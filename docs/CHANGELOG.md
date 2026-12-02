# Changelog

## Hospedagem na nuvem (02/12/2026) — sem mudança na API

Site no ar em <https://joinville-data-hub.vercel.app>. Passo a passo em
[DEPLOY_VERCEL.md](DEPLOY_VERCEL.md).

| Peça | Onde |
| --- | --- |
| Painel + API | Vercel (`gru1`, São Paulo), mesma origem; migrações no build só em produção |
| Banco | Neon PostgreSQL 18, São Paulo |
| Atualizações | GitHub Actions nos horários de `agenda.py` (`src/scheduler/executar.py`) |
| Backup | GitHub Actions, todo dia às 6h30: `pg_dump` restaurado num banco temporário para conferir as contagens e enviado ao Google Drive (rclone, escopo `drive.file`) |

- IP dos limites vem do `X-Vercel-Forwarded-For` (`src/core/rede.py`).
- `backup_banco --enviar` aceita `gs://` ou remoto do rclone (`drive:pasta`).
- Scripts: `deploy/publicar_vercel.sh` e `deploy/configurar_actions.sh`.
- Aviso de privacidade: servidor e banco em São Paulo, cópia sem dados pessoais
  no Google Drive.
- O Cloud Storage foi descartado porque exige cartão mesmo na faixa gratuita.

## 2.0.0 (30/11/2026) — comparada à 1.3.0 (commit `f470f4a`)

Número principal novo porque **quebra quem lia a API sem login**.

### Mudanças que quebram compatibilidade

| Antes (1.3.0) | Agora | O que fazer |
| --- | --- | --- |
| `GET` de dados públicos | exigem sessão (401 sem ela) | entrar pelo painel; o site Nexus e outros consumidores sem login param |
| `POST /perguntar` público | exige sessão | idem |
| `/docs` e `/openapi.json` públicos | exigem sessão | entrar pelo painel no mesmo navegador |
| `/redoc` | removido | usar `/docs` |
| `smoke_api` sem credencial | precisa de `SMOKE_SESSAO` | `gerar_sessao` (ver `COMO_RODAR_O_PROJETO.md`) |
| `ENVIRONMENT` padrão `development` | padrão `production` | manter `ENVIRONMENT=development` no `.env` local |
| 422 devolvia o valor enviado (`input`) | não devolve | nada, salvo se alguém lia esse campo |
| Limite do chat por IP | por pessoa | nada |

Continuam iguais: formato e filtros das rotas de dados, escritas do CAGED com
`X-API-Token` (não pedem sessão), `/` e `/health` abertos.

### Rotas novas

| Rota | Para quê |
| --- | --- |
| `GET /painel` | painel web |
| `POST /auth/codigo` | pede o código por email |
| `POST /auth/entrar` | troca o código por sessão |
| `POST /auth/sair` | encerra a sessão |
| `GET /auth/eu` | quem está conectado |
| `GET /automacoes` | agenda e última execução de cada fonte |

### Banco (migração `d1a7c4e9b3f6`, reversível)

| Tabela | Conteúdo |
| --- | --- |
| `login_codigos` | pedidos de código: só HMAC de email, IP, código e navegador |
| `sessoes` | HMAC do token, email e validade |
| `execucoes_etl` | início, fim, situação, registros e tipo do erro de cada atualização |

### Configuração

Novas: `AUTH_SESSAO_HORAS`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USUARIO`,
`SMTP_SENHA_APP`. `SECRET_KEY` passou a ser usada (mínimo de 32 caracteres). Nenhuma
dependência Python nova; `uv.lock` não mudou.

### Backend

- **Login** com qualquer email permanente, por código de 6 dígitos preso ao navegador
  que pediu, com limites no banco. Caixas temporárias comuns são recusadas.
  Configuração incompleta responde 503 dizendo qual variável falta.
- **Cabeçalhos de segurança**, compressão e `no-store` nas respostas da API.
- **Scheduler**: os 4 jobs saem de uma lista única (`src/scheduler/agenda.py`), com os
  mesmos horários. Cada execução é registrada; as interrompidas são fechadas ao iniciar.
- **Agente**: chave inválida (503) e cota esgotada (429) têm mensagem própria; resposta garantida sem JSON, markdown, chaves ou colchetes.
- **Erros de SQL** não levam mais valores para o log (`hide_parameters`).
- **Backup** (`backup_banco`) com SHA-256, teste de restauração e envio opcional ao
  Cloud Storage. **Sessão de teste** (`gerar_sessao`), só no servidor.
- `API_DESCRIPTION` passou a citar o IBGE.

### Front (novo, `frontend/`)

React 19, TypeScript 6, Vite 8, React Router 8 e Recharts 3. Telas: Entrar, Visão geral,
CAGED, CEMPRE, Receita Federal, IBGE, Por área, Análise integrada, Automações,
Perguntar e Privacidade. Todo gráfico vira tabela e CSV.

### Infraestrutura

- `main.py` sobe o projeto inteiro e mostra o link do site. Passou a abrir só em
  `127.0.0.1` (antes `0.0.0.0`); `HOST=0.0.0.0` volta ao anterior.
- Docker: `gunicorn.conf.py` mostra o link uma vez quando a API sobe.
- `Dockerfile`: etapa que compila o front; `ENVIRONMENT=production` por padrão.
- CI: novo job do front (lint, tipos, testes e build).
- `.gitignore` e `.dockerignore`: `frontend/dist`, `node_modules` e `data/backups`.

- Publicação: `deploy/publicar.sh`, `deploy/backup_nuvem.sh`, `.gcloudignore` e
  `preparar_nuvem` (Cloud Run + Neon). Email: `configurar_email` e `testar_email`.
  Banco local: `trocar_senha_banco`.

### Testes

De 120 para 290 no backend, mais 29 no front. `test_leitura_continua_publica` virou
`test_leitura_exige_login`, porque a regra mudou. Um teste percorre todas as rotas do
OpenAPI e exige 401 sem credencial.

### Documentação

Novos: `REQUISITOS.md`, `DESENHO_FRONT.md`, `DIARIO_FRONT.md`, `PLANO_GOOGLE_CLOUD.md`,
`HOSPEDAGEM_GRATUITA.md`, `AGENTES_ORCA.md`, este arquivo e o plano em `superpowers/plans/`. Atualizados:
`README.md`, `SECURITY.md`, `COMO_RODAR_O_PROJETO.md`, `BACKLOG.md`, `.env.example`.

### Como atualizar da 1.3.0

1. No `.env`: `ENVIRONMENT=development` e `SECRET_KEY`.
2. `uv run python main.py` (faz a migração, compila o painel e liga tudo).

Versões anteriores: tabela no fim do [`BACKLOG.md`](BACKLOG.md).
