# Joinville Data Hub

[![CI](https://github.com/VitorRenner/JoinvilleDataHub/actions/workflows/ci.yml/badge.svg)](https://github.com/VitorRenner/JoinvilleDataHub/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)

**The official economic data of Joinville, Brazil (650,000 people) in a single API that keeps itself up to date.**

**Live:** <https://joinville-data-hub.vercel.app> (sign in with your email). Hosted on Vercel
(panel + API, São Paulo) with Neon PostgreSQL; updates run on GitHub Actions and a
restore-checked backup goes to Google Drive every day. See
[`docs/DEPLOY_VERCEL.md`](docs/DEPLOY_VERCEL.md).

Anyone who wants to know how many jobs Joinville's industry added this month,
how many new companies opened, or what each sector pays has to dig through
multi-GB government files, each with its own layout and with all of Brazil
inside. Joinville Data Hub does that work on its own: it downloads, filters,
cleans and serves everything through an API.

Undergraduate research project, with a faculty advisor. I own the system end to
end: architecture, data, API, automation and infrastructure.

| | |
| --- | --- |
| 🤖 **AI** | `POST /perguntar` answers questions in plain Portuguese with an LLM agent (Gemini) that can only call read-only tools over this data, with an evaluation set measured against the real database. Answers in about 2 s ([details](#ask-in-plain-language)) |
| 🔌 **API** | One FastAPI REST service with 4 data domains (CAGED, CEMPRE, CNPJ and IBGE municipalities), Pydantic validation and Swagger at `/docs` |
| ⚙️ **Automation** | 4 scheduled ETL pipelines (CAGED, CEMPRE, Federal Revenue and IBGE) that run with no manual steps, in a process separate from the API |
| 🗄️ **Data** | PostgreSQL with SQLAlchemy, 9 versioned Alembic migrations and idempotent loads (upsert): re-running a load updates rows instead of duplicating them |
| 🛡️ **Resilience** | Each source is isolated: if one breaks, the API starts without it and the others stay online |
| 🔐 **Security** | Reads need an email sign-in, writes need a single-use token that only the server can issue: it expires in minutes, is stored as a hash and never works twice. Strict input validation and locked-down CORS ([SECURITY.md](SECURITY.md)) |
| 🔒 **Privacy** | Federal Revenue data is stored only in aggregate, never company by company; the partners file is not used |
| 🐳 **Infra** | Multi-stage Docker running as non-root, Compose with the API and the scheduler in separate containers, a dedicated server feeding the Nexus website; migration to Google Cloud in progress |
| ✅ **Quality** | 290 Pytest and 29 Vitest tests, Ruff and GitHub Actions on every push and pull request |

> **How this project was built:** I defined the problem, the data sources, the
> data model and the architecture, and drove every decision (logged in
> [`docs/historico_arquitetonico.md`](docs/historico_arquitetonico.md)).
> I used AI coding agents (Claude Code) as a pair programmer; every change goes
> through my review, automated tests and CI before it reaches `master`.
> More on that in [`docs/AI_USAGE.md`](docs/AI_USAGE.md).

---

## Data sources

| Source | Agency | What it shows | Frequency | Route |
| --- | --- | --- | --- | --- |
| **CAGED** | Ministry of Labor (MTE) | Hires, layoffs and net jobs by sector, 2020-01 onward (MOV + FOR − EXC) | Monthly | `/caged` |
| **CEMPRE** | IBGE | Business units, headcount and average wage | Yearly | `/cempre` |
| **CNPJ** | Federal Revenue (RFB) | Active companies, openings, MEI, Simples | Monthly | `/rfb` |
| **Population and GDP** | IBGE (SIDRA) | Estimated population, GDP and share of SC's GDP | Yearly | `/ibge` |

## Architecture

Every source follows the same path, in its own files:

```text
Official source ─▶ Collector ─▶ Transformer ─▶ Repository ─▶ PostgreSQL ─▶ API
  (download)       fetches the   cleans and     writes with               FastAPI
                   file          standardizes   upsert
                                                    ▲
            Scheduler (APScheduler, cron) runs the updates on its own
```

**Decisions I made:**

- **Isolated failures:** CAGED, CEMPRE and RFB live in their own files,
  including the database models (`src/database/models/`, one file per source).
  The CEMPRE and RFB routers are registered inside a `try`: if one source
  breaks, the API starts without it and the others stay online.
- **Scheduler in its own process:** scheduled jobs run in a container separate
  from the API, so Gunicorn's 4 workers don't run the same job 4 times.
- **Upsert instead of insert:** running the same load again updates records
  without duplicating data.
- **Versioned schema:** every table change goes through an Alembic migration.
- **Typed configuration:** environment variables are read with
  `pydantic-settings`; no passwords in the code.
- **No personal data:** RFB data is stored aggregated by period and sector,
  never company by company, and the partners file is not used.

The full decision log is in
[`docs/historico_arquitetonico.md`](docs/historico_arquitetonico.md) (Portuguese).

## Tech stack

| Layer | Tools |
| --- | --- |
| API | FastAPI, Pydantic, Uvicorn, Gunicorn |
| Data | Pandas, SQLAlchemy, PostgreSQL, Alembic, py7zr |
| Scheduling | APScheduler (cron trigger) |
| Quality | pytest, Ruff, Black, mypy, GitHub Actions |
| Infra | Docker (multi-stage, non-root user), Docker Compose, uv |

## Main endpoints

| Method | Route | Description |
| --- | --- | --- |
| `GET` | `/docs` | Swagger with every route |
| `GET` | `/health` | Application and database status (public) |
| `GET` | `/painel` | Web panel |
| `POST` | `/auth/codigo` · `/auth/entrar` · `/auth/sair` | Email sign-in |
| `GET` | `/automacoes` | Schedule and last run of each ETL pipeline |
| `GET` | `/caged/` | CAGED (filters: `competencia` as `AAAA-MM`, `setor`) |
| `GET` | `/caged/serie` | Joinville totals per month (filters: `competencia_inicial`, `competencia_final`) |
| `POST` | `/caged/` · `/caged/bulk` | Creates or updates one or many records 🔐 |
| `DELETE` | `/caged/{id}` | Deletes a record 🔐 |
| `GET` | `/cempre/` | CEMPRE (filters: `ano`, `setor`, `incluir_total`) |
| `GET` | `/rfb/` | RFB (filters: `competencia`, `setor`, `incluir_total`) |
| `GET` | `/{source}/stats/resumo` | `total_registros`, `periodos` and `ultimo_periodo` for `caged`, `cempre`, `rfb` or `ibge` |
| `GET` | `/ibge/` · `/ibge/joinville` | IBGE yearly series (filters: `indicador`, `ano`) · latest value of each indicator |
| `POST` | `/perguntar` | Question in plain Portuguese, answered by the LLM agent 🤖 |

Data, Swagger and the agent need a signed-in session (`/auth`).

🔐 Needs a single-use token (instead of a session) in the `X-API-Token` header. Tokens are issued only
on the server:

```bash
uv run python -m src.scripts.gerar_token --descricao "manual CAGED fix"
```

Details in [SECURITY.md](SECURITY.md).

## Ask in plain language

```bash
# needs a session: SESSAO=$(uv run python -m src.scripts.gerar_sessao --email you@gmail.com)
curl -X POST http://localhost:8000/perguntar \
  -H "Cookie: jdh_sessao=$SESSAO" \
  -H "Content-Type: application/json" \
  -d '{"pergunta": "Qual setor mais gerou empregos em Joinville no último mês disponível?"}'
```

```json
{
  "resposta": "No último mês disponível (setembro de 2026), o setor que mais gerou empregos em Joinville foi \"Atividades administrativas e serviços complementares\", com um saldo de 132 empregos (4.153 admissões e 4.021 demissões). A fonte dos dados é o Novo CAGED.",
  "consultas": [{"ferramenta": "consultar_caged", "argumentos": {"competencia": "2026-09"}, "erro": null}],
  "modelo": "gemini-3.5-flash-lite",
  "tokens_entrada": 3455,
  "tokens_saida": 98,
  "latencia_ms": 1951
}
```

How it works:

```text
Question ─▶ Gemini picks a tool ─▶ our code runs a read-only query ─▶ data back to Gemini ─▶ answer
             (tool calling)        (validated args, row cap)
```

- **The model never touches the database.** It can only pick one of 5 read-only
  tools (`listar_periodos`, `consultar_caged`, `consultar_cempre`,
  `consultar_rfb`, `consultar_ibge`). Our code validates the arguments, runs the query and caps
  the rows. There's no free-form SQL and no writes.
- **No made-up numbers.** The tools return totals that are already summed, and
  the instructions require answers based only on tool data, with the source
  and period. When the data doesn't exist, the agent says so.
- **Measured, not assumed.** Every answer reports the queries it ran, tokens
  and latency. An [evaluation set](docs/AGENT_EVAL.md) of 20 questions (15
  numeric, 1 that asks for a sector name and 4 that should be declined,
  including a prompt injection) is graded against answers computed from the real database.
- **Guardrails on cost.** Questions are capped at 300 characters and 5
  model ↔ tool steps, with per-person and daily limits. Without `GEMINI_API_KEY`,
  the route is off (`503`).
- **Latency cut from ~3 min to ~2 s.** The same question took 174 s at first.
  Three changes, each measured in Docker:
  - The available periods now go with the question, so the model no longer
    spends a full round trip calling `listar_periodos` (174 s → 129 s).
  - Model reasoning is capped with `thinking_level` (`AGENTE_THINKING_LEVEL`,
    default `minimal`).
  - The default model is `gemini-3.5-flash-lite` (configurable with
    `GEMINI_MODEL`): the same answer in about 2 s, and an out-of-scope
    question declined in about 1 s with zero queries. The
    [evaluation report](docs/AGENT_EVAL.md) was last run with
    `gemini-3.5-flash`; a full run with the lite model is next.

All agent tests use a fake model, so CI never calls the LLM. To run the
evaluation against the real model: `uv run python -m src.scripts.avaliar_agente`.

## Web panel

`frontend/` is a React + TypeScript app served by FastAPI at `/painel`: one dashboard
per source, a per-sector view, a cross-source analysis, the ETL schedule and a chat
that uses the same agent as `POST /perguntar`. Every number shows its source and
period, and missing data is shown as missing, never as zero.

Access is by email: a 6-digit single-use code (10 minutes, 5 attempts) becomes an
`HttpOnly` session cookie. Any permanent address works (Gmail, Outlook, university,
company); disposable inboxes are refused.
Details in [SECURITY.md](SECURITY.md).

```bash
cd frontend
npm ci
npm run build   # FastAPI serves frontend/dist at /painel
npm run dev     # or: dev server at http://localhost:5173/painel/ (proxy to :8000)
```

In development, without SMTP settings, the code is printed in the API terminal.

## Running it

### With Docker (fastest)

```bash
cp .env.example .env.docker   # fill in your PostgreSQL settings
docker compose up --build
```

Two containers start from the same image: the **API** at
`http://localhost:8000/docs` and the **scheduler** with the scheduled jobs.

The web panel is served by the API itself at `http://localhost:8000/painel`.
Sign-in needs `SECRET_KEY` (see [Web panel](#web-panel)).

### Locally

With PostgreSQL running and `.env` set up from `.env.example`:

```bash
uv sync                          # install dependencies
uv run alembic upgrade head      # create/update tables

# load the data
uv run python -c "from src.services.atualizacao_caged import \
atualizar_caged; atualizar_caged(ano=2026, mes=6)"
uv run python -m src.services.atualizacao_cempre 2022 2023 2024
uv run python -m src.services.atualizacao_rfb    # latest period

uv run python main.py            # everything: database, panel, scheduler and API
```

The RFB load downloads several GB from the Federal Revenue and takes about
1h30. Specific periods: `atualizacao_rfb 2026-09 2026-10`; to reprocess a period
that is already in the database, add `--forcar`.

Full step-by-step guide (Portuguese):
[`docs/COMO_RODAR_O_PROJETO.md`](docs/COMO_RODAR_O_PROJETO.md).

## Tests

```bash
uv run pytest -q
SMOKE_SESSAO=$(uv run python -m src.scripts.gerar_sessao --email you@gmail.com) \
  uv run python -m src.scripts.smoke_api
```

`smoke_api` calls every `GET` route in the OpenAPI spec of a running server.

The tests cover the CAGED, CEMPRE, RFB and IBGE routes, the CAGED collector
(MOV + FOR − EXC methodology), the
health check, the CEMPRE and RFB transformers, and security: single-use tokens
(reuse, expiry, missing or unknown token), input validation, CORS, and the
LLM agent (tools, loop, step limit, error handling, rate limits) with a fake
model.
GitHub Actions runs Ruff and
the tests on every push and pull request to `master`; any Ruff warning fails
the build.

## Project structure

```text
src/
├── agent/          # LLM agent: read-only tools, loop, limits and evaluation set
├── api/            # FastAPI app and routers (caged, cempre, rfb, ibge, perguntar)
├── collectors/     # downloads each source's data
├── transformers/   # cleaning and standardization
├── database/       # connection, repositories and models/ (one file per source)
├── schemas/        # Pydantic validation
├── services/       # full update flow for each source
├── scheduler/      # scheduled jobs
└── core/           # settings, logging and security (single-use tokens)
frontend/           # React panel, served at /painel
alembic/            # database migrations
tests/              # pytest tests
docs/               # integrations, how to run, backlog and decision log
```

## Roadmap

- [x] Single-use token authentication on write endpoints (`POST` and `DELETE`)
- [ ] Rate limiting on public routes
- [ ] Tests for the collectors, services and scheduler
- [x] Natural-language questions about Joinville's economy with an LLM agent (tool calling over this API)
- [ ] RAG over the project documentation (methodology questions, not just numbers)
- [x] Public deployment with a link: <https://joinville-data-hub.vercel.app>

## Documentation

- [`SECURITY.md`](SECURITY.md): security model, single-use tokens and known
  limitations
- [`docs/AI_USAGE.md`](docs/AI_USAGE.md): how AI is used in this project

In Portuguese:

- [`docs/COMO_RODAR_O_PROJETO.md`](docs/COMO_RODAR_O_PROJETO.md): setup and
  running
- [`docs/CHANGELOG.md`](docs/CHANGELOG.md): everything that changed per version
- [`docs/REQUISITOS.md`](docs/REQUISITOS.md): backend and front-end requirements
- [`docs/DESENHO_FRONT.md`](docs/DESENHO_FRONT.md) and
  [`docs/DIARIO_FRONT.md`](docs/DIARIO_FRONT.md): panel design and work log
- [`docs/DEPLOY_VERCEL.md`](docs/DEPLOY_VERCEL.md): production hosting (Vercel + Neon),
  scheduled updates and daily backup, step by step
- [`docs/HOSPEDAGEM_GRATUITA.md`](docs/HOSPEDAGEM_GRATUITA.md) and
  [`docs/PLANO_GOOGLE_CLOUD.md`](docs/PLANO_GOOGLE_CLOUD.md): earlier hosting plans
  (Cloud Run), kept as history
- [`docs/CEMPRE_API.md`](docs/CEMPRE_API.md): CEMPRE integration
- [`docs/RFB_API.md`](docs/RFB_API.md): RFB integration
- [`docs/BACKLOG.md`](docs/BACKLOG.md): technical evolution and open items
- [`docs/historico_arquitetonico.md`](docs/historico_arquitetonico.md):
  architecture decisions

## Author

**Vitor Rogge Renner**, Software Engineering student at UNIVILLE and
undergraduate researcher in Python back-end and data.
[LinkedIn](https://www.linkedin.com/in/vitor-rogge-renner/) ·
[GitHub](https://github.com/VitorRenner)
