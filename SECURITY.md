# Security

The data is public, but the panel and the API need an email sign-in. The job of
security here: **people prove they own their email, and nobody but the maintainer
can change the data**. Nothing secret lives in the code, and the API
stays well-behaved when someone sends it something odd.

This page explains how that works, what was a deliberate choice, and what is
still on the to-do list.

## What is public and what is protected

| | Access | Why |
| --- | --- | --- |
| `/`, `/health`, `/painel` (static files) | Public | No data in them |
| `/auth/codigo`, `/auth/entrar`, `/auth/sair` | Public, rate limited | They create and end the session |
| `GET` data routes, `/automacoes`, `/perguntar`, `/docs`, `/openapi.json` | Session required | Decision of 2026-11-30: everything behind sign-in |
| `POST /caged/`, `POST /caged/bulk`, `DELETE /caged/{id}` | Single-use token required | Writes change the data that other people rely on |
| Scheduled ETL loads | No HTTP involved | The scheduler writes straight to the database from inside the server |

## Email sign-in

- **Any permanent email** (decision of 2026-11-30). Receiving the code proves the
  person owns the address. Common disposable-inbox domains are refused; that list is
  not complete. The address format allows a single recipient only.
- **Code:** 6 random digits, 10 minutes, single use, 5 attempts, and it only works in
  the browser that asked for it (bound to an `HttpOnly` cookie). Nobody else can use
  it or burn its attempts.
- **Stored as HMAC.** Code, email and IP of each request, and the session token,
  are stored only as HMAC-SHA256 with `SECRET_KEY`. The session row keeps the email.
- **Limits** (in the database, shared by all workers, serialized by an advisory lock):
  every 15 minutes, 3 requests per email and IP, 10 per IP and 20 per email; 60 per
  email per day, and 300 in total per day, to protect the sending Gmail account.
- **Cookie:** `HttpOnly`, `SameSite=Strict`, 8 hours, and `Secure` with the `__Host-`
  prefix outside development. Nothing in `localStorage`.
- **CSRF:** `SameSite=Strict`, plus an `Origin` check on the sign-in and agent routes.
- **Headers:** CSP, `nosniff`, `Referrer-Policy`, no framing, HSTS outside development.
  The Swagger page has a looser CSP because it loads its UI from jsDelivr.
- **Off when not configured.** A `SECRET_KEY` under 32 characters, or no SMTP
  outside development, returns `503` naming the variable. The Docker image defaults to `ENVIRONMENT=production`.
- **Logs** never contain the email or the code.

Known trade-off: an attacker with many IP addresses can still use up the per-email
ceiling. A single address can only block itself.
With open sign-in, anyone can also use up the daily totals (300 codes, 200 agent
questions) and trigger a code email to someone else's address, within those limits.

Code: [`src/database/repositorio_login.py`](src/database/repositorio_login.py),
[`src/core/sessao.py`](src/core/sessao.py),
[`src/api/routers/auth.py`](src/api/routers/auth.py).

## Single-use tokens

Write routes don't accept a fixed password or a long-lived API key. Each write
needs its own token:

- **One token, one write.** After a successful check the token is marked as
  used and never works again, even if someone captures it.
- **Short-lived.** Tokens expire after 15 minutes by default (60 at most).
- **Issued only on the server.** There is no HTTP route that creates tokens.
  You can only get one by running a command on the machine that has the
  database credentials, so in practice only the maintainer can write.
- **Stored as a hash.** The database keeps a SHA-256 hash, never the token
  itself. Someone who reads the table still can't use what's in it.
- **No race conditions.** Checking and consuming happen in a single
  conditional `UPDATE`, so two simultaneous requests with the same token
  can't both succeed.
- **Same answer for every failure.** A missing, unknown, expired or used token
  always returns the same `401`, without saying which case it was.

### How to use it

On the server:

```bash
uv run python -m src.scripts.gerar_token --descricao "manual CAGED fix"
# prints the token once; optional: --minutos 5
```

Then send it in the `X-API-Token` header:

```bash
curl -X POST http://localhost:8000/caged/ \
  -H "Content-Type: application/json" \
  -H "X-API-Token: <token>" \
  -d '{"competencia":"2026-06","setor":"Indústria","admissoes":10,"demissoes":4,"saldo":6}'
```

Note: the token is consumed as soon as it's checked, before the request body
is validated and before the write runs. So a request that fails for any other
reason still uses up its token: an invalid body (`422`), a record that doesn't
exist (`404`) or a database error (`500`). Just issue a new one. For write
access, failing closed like this is the safer default.

Code: [`src/core/security.py`](src/core/security.py),
[`src/database/repositorio_tokens.py`](src/database/repositorio_tokens.py),
[`src/scripts/gerar_token.py`](src/scripts/gerar_token.py).

## Input validation

Write routes reject bad data with `422` before it reaches the database:

- `competencia` must be `YYYY-MM`, and `setor` must be 1 to 100 characters
  (the same limits as the table).
- `admissoes` and `demissoes` can't be negative. `saldo` can be, because a
  month can have more layoffs than hires.
- `/caged/bulk` accepts 1 to 1,000 records per call, so a single request can't
  overload the API or the database.
- Read routes cap `limit` at 1,000 rows.

These rules apply only to input, so older records already in the database
never break a read.

## CORS

- Only the origins listed in `CORS_ORIGINS` (`.env`) are allowed.
- Only `GET`, `POST` and `DELETE`, and only the `Content-Type` and
  `X-API-Token` headers.
- No credentials (`allow_credentials=False`): the panel is served from the same origin
  as the API, so the session cookie never needs CORS.

## Secrets

- Every credential (`DATABASE_URL`, `RFB_SHARE_TOKEN`) comes from `.env`,
  which is in `.gitignore`. `.env.example` has only placeholders.
- Settings are typed with `pydantic-settings`, and `DATABASE_URL` has no
  default, so the app refuses to start without it.
- The CI runs with no secrets at all.

## Privacy (LGPD)

Federal Revenue (RFB) data is stored **only in aggregate**, by period and
sector, never company by company. The partners file, which contains personal
data, is never downloaded.

## Infrastructure

- The Docker image is multi-stage and runs as a **non-root** user.
- The scheduler runs in its own container, separate from the API.
- The `/health` check reports whether the database is reachable, without
  exposing connection details.

## LLM agent (`POST /perguntar`)

The agent needs a session, and it's built to be safe even when someone tries to
misuse it:

- **Read-only by design.** The model can only choose from 5 read-only tools.
  Our code runs the queries with validated arguments (period format, CNAE
  section A to U) and a 60-row cap. Unknown tools, extra arguments and bad
  formats come back to the model as errors, never as exceptions.
- **Prompt injection.** The system instructions tell the model to ignore
  instructions inside the question, and the evaluation set includes an
  injection attempt. Even if the model were tricked, the worst it could do is
  read public data, because no tool can write.
- **Cost and abuse limits.** Questions are 3 to 300 characters, with at most 5
  model ↔ tool steps per question, 5 questions per minute per person and 200 per
  day in total. The limits live in memory, per process (see below).
- **Off without a key.** If `GEMINI_API_KEY` isn't set, the route returns
  `503`. The key comes only from `.env`.
- **Plain text only.** The answer is cleaned on the server: no JSON, no markdown, no
  `{ } [ ]` (`src/agent/texto.py`).
- **No leaks in errors.** If the model provider fails, the client gets a
  generic `502`. Details go only to the server log.

## Known limitations and next steps

Being upfront about what isn't done yet:

- **Agent limits are in memory, per process.** With 4 Gunicorn workers the
  effective ceiling is 4 times higher. A shared store (for example Redis) is the
  next step. Behind a proxy, the sign-in limit per IP needs the proxy to pass the
  real one (`FORWARDED_ALLOW_IPS`).
- **HTTPS** is expected to come from the reverse proxy or the cloud platform
  in deployment. The app itself serves plain HTTP.
- **No rate limiting on the data routes yet** (only on `/perguntar`). Brute-forcing a token isn't realistic (each one
  has 256 random bits), but rate limiting is still on the roadmap to protect
  the public read routes.
- **Used and expired tokens stay in the table.** They can't be used again,
  but they aren't cleaned up yet. A periodic cleanup is on the backlog.
- **Old local password in git history.** An early commit (`0cdd50a`) included
  a `.env` with a password for a local development database. That password
  was already rotated and isn't used anywhere.

## Reporting a problem

Found something? Please reach out privately through the contact on my
[GitHub profile](https://github.com/VitorRenner) instead of opening a public
issue. I'll reply as soon as I can.
