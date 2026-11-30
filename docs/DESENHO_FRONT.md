# Desenho: front-end, login e preparação para o Google Cloud

Situação: **aprovado pelo Vitor em 30/11/2026**.
Detalhe de cada item em [`REQUISITOS.md`](REQUISITOS.md).

## Objetivo

Um painel web leve e profissional sobre a economia de Joinville, com dados reais das
4 APIs, login por email e o mesmo agente do Swagger, pronto para ir ao Google Cloud e
ser apresentado na candidatura.

Fora: edição de dados e disparo de cargas pela tela, aplicativo nativo, dados por
bairro na fase 1. Seria fracasso: número sem fonte e período, gráfico com dado
inventado, login só visual ou conta surpresa no Google Cloud.

## Caminhos avaliados

| Caminho | A favor | Contra |
| --- | --- | --- |
| **A. React + Vite servido pelo próprio FastAPI (recomendado)** | Uma origem só: cookie seguro sem CORS com credenciais; uma imagem no Cloud Run | Publicar o front exige publicar a imagem |
| B. React no Firebase Hosting + API no Cloud Run | CDN, deploys separados | Mais um serviço e mais configuração para o mesmo resultado |
| C. Next.js | Renderização no servidor | Um processo Node a mais; pesado para um painel fechado por login |

Login:

| Caminho | A favor | Contra |
| --- | --- | --- |
| **Código de 6 dígitos próprio (recomendado)** | Segue o padrão do `api_tokens`, testável no CI, funciona local | A segurança é responsabilidade nossa |
| Link mágico | Um clique | Abre em outro navegador no celular; antivírus de email consome o link |
| Firebase Auth / Identity Platform | Gerenciado pelo Google | Exige projeto Google Cloud criado agora; CI depende de emulador |

## Desenho

```text
Navegador ── /painel (React) ─┐
                              ├─ FastAPI ── PostgreSQL
            /auth /caged ...  ┘     └── Gemini
```

- `frontend/`: React, TypeScript, Vite, React Router, Recharts. Em desenvolvimento, o
  proxy do Vite aponta para a API. O painel fica em `/painel` para não colidir com
  `/caged`, `/rfb` e as outras rotas.
- Telas: Entrar, Visão geral, CAGED, CEMPRE, RFB, IBGE, Por área, Análise integrada,
  Automações, Chat.
- Visual: fundo claro neutro, azul-marinho como cor de trabalho, verde e vermelho só
  para saldo positivo e negativo (sempre com sinal), tema escuro, sem fonte externa.
  No celular, menu inferior e gráficos em uma coluna.
- Análise integrada: junta pela letra CNAE. Mostra cada medida com seu período e não
  calcula índice que misture conceitos incompatíveis.
- Chat: `POST /perguntar`, exibe `resposta` como texto puro; o servidor remove
  colchetes e chaves. Consultas e tokens não aparecem.
- Backend novo: tabelas `login_codigos`, `sessoes` e `execucoes_etl` (uma migração),
  rotas `/auth/*` e `GET /automacoes`, dependência de sessão. Formato das rotas de dados não muda.
- Email em desenvolvimento: sem provedor, o código sai no terminal do servidor; esse
  modo é recusado com `ENVIRONMENT=production`.
- Rotas de dados e `/perguntar` exigem sessão (D3); `/health` segue aberto e o Swagger
  também passa a exigir login.
- Smoke test: continua igual e passa a aceitar uma sessão por variável de ambiente.

```text
┌────────────────────────────────────────────────┐
│ Joinville Data Hub            Vitor   Sair     │
├──────────┬─────────────────────────────────────┤
│ Visão    │ Saldo CAGED   Ativas RFB  População │
│ CAGED    │   set/2026     nov/2026     2026    │
│ CEMPRE   ├─────────────────────────────────────┤
│ RFB      │ Saldo mensal de empregos (2020–26)  │
│ IBGE     │  ▂▃▁▅▇▃▂ …                          │
│ Por área ├──────────────────┬──────────────────┤
│ Integrada│ Setores: ranking │ Automações: ok   │
│ Chat     │                  │                  │
└──────────┴──────────────────┴──────────────────┘
```

## Google Cloud, só faixa gratuita (nada é criado sem autorização)

| Peça | Serviço | Limite gratuito por mês |
| --- | --- | --- |
| API + front | Cloud Run | 2 milhões de pedidos, 180 mil vCPU-s, 360 mil GB-s |
| PostgreSQL + automações | VM `e2-micro` em `us-central1` | 1 VM, 30 GB de disco padrão, 1 GB de saída |
| Backup (sem emails nem tokens) | Cloud Storage em `us-central1` | 5 GB; o banco tem 8,6 MB |
| Segredos | Secret Manager | 6 versões |
| Imagem | Artifact Registry | 0,5 GB |

Cloud SQL ficou fora: só tem teste de 30 dias. Um único servidor na VM seria mais
simples, mas perderia o HTTPS pronto e o Cloud Run, que pesam na apresentação.
Riscos (memória da RFB, IP externo, cobrança acima do limite) em `REQUISITOS.md`,
seção 5. Fonte dos limites:
<https://docs.cloud.google.com/free/docs/free-cloud-features>, lida em 30/11/2026.

## Ordem de trabalho

1. Login e execuções no backend, com testes.
2. Base do front + telas por API.
3. Por área, integrada, automações e chat.
4. Backup local com restauração testada e plano do Google Cloud.
5. Testes em desktop e celular, revisão independente do diff.

## Checks

`ruff`, `pytest` (120 atuais + novos), smoke, e no front `eslint`, `tsc`, `vitest` e
`vite build`.
