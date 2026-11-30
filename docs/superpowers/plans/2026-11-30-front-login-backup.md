# Front, login, automações e backup: plano de implementação

> Execução nativa, nesta sessão, com revisão independente no fim. O Vitor aprovou o
> desenho e mandou começar; commits ficam para quando ele pedir.

**Goal:** painel React com dados reais das 4 APIs, login por email, chat em texto puro e backup.

**Architecture:** SPA em `frontend/`, servida pelo FastAPI em `/painel`; sessão em cookie;
códigos e sessões no PostgreSQL. Formato das rotas de dados não muda.

**Tech Stack:** FastAPI 0.139, SQLAlchemy, React 19.3, Vite 8.4, React Router 8.5,
Recharts 3.11, TypeScript 6.0 (o `typescript-eslint` 8.74 exige `<6.1`), Vitest 5.1.

**Spec:** `docs/DESENHO_FRONT.md` e `docs/REQUISITOS.md`

## Global Constraints

- Sem dado simulado. `null` aparece como "não divulgado", nunca como 0.
- Código de 6 dígitos, 10 min, uso único, 5 tentativas; HMAC no banco.
- Cookie `HttpOnly`, `SameSite=Strict`, `Secure` fora de desenvolvimento, 8 h.
- Escritas do CAGED continuam só com `X-API-Token`.
- Nenhuma dependência Python nova; `uv.lock` não muda.
- Interface de 360 px a 1440 px; JavaScript inicial até 200 KB comprimido.

## Review Focus

- Fonte fora do ar: a tela mostra o erro só dela.
- Sessão vence no meio do uso: volta ao login sem laço.
- Setor sem linha numa fonte (U na RFB, O e T no CAGED): "sem dado", não zero.
- Email retirado da lista: sessão aberta deixa de valer.
- Resposta do modelo com JSON, markdown ou colchetes: sai texto limpo.

## Tasks

### 1. Login e sessão
Files: `src/core/{settings,sessao,cabecalhos,email}.py`, `src/database/models/login.py`,
`src/database/repositorio_login.py`, `src/api/routers/auth.py`, `src/schemas/auth.py`,
migração `d1a7c4e9b3f6`, `src/scripts/gerar_sessao.py`, `tests/test_auth.py`.
Produces: `exigir_sessao(request, db) -> SessaoAtiva(email, expira_em)`,
`exigir_sessao_na_leitura`, rotas `/auth/codigo|entrar|sair|eu`.
Check: `uv run --frozen pytest -q tests/test_auth.py`.

### 2. Rotas fechadas, Swagger com login, cabeçalhos, painel estático, smoke
Files: `src/api/app.py`, `src/api/painel.py`, `src/scripts/smoke_api.py`,
`tests/conftest.py`, `tests/test_seguranca.py`, `tests/test_rotas_fechadas.py`.

### 3. Automações
Files: `src/scheduler/{agenda,scheduler}.py`, `src/services/execucoes.py`,
`src/database/models/execucao.py`, `src/api/routers/automacoes.py`,
`tests/test_automacoes.py`. Produces: `GET /automacoes`.

### 4. Chat em texto humano
Files: `src/agent/texto.py`, `src/agent/agente.py`, `tests/test_texto_agente.py`.
Produces: `texto_humano(texto: str) -> str`, sem `{ } [ ]`.

### 5. Backup
Files: `src/scripts/backup_banco.py`, `tests/test_backup.py`.
Check: restauração real num banco temporário com contagens iguais.

### 6. Front: base e login · 7. Telas por API · 8. Por área, integrada, automações, chat
Files: `frontend/`. Cálculos em `src/dominio/`, com teste; telas em `src/telas/`.
Check: `npm run lint && npm run tipos && npm test && npm run build`.

### 9. Docker, CI, documentação, conferência visual e revisão independente
