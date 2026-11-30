# Requisitos: backend e front-end

Levantado do código em 30/11/2026 (`master`, commit `f470f4a`, v1.3.0) e do banco
local; situação atualizada no mesmo dia, depois da implementação. Situação de cada item:

- ✅ **Existe**: está no código e foi conferido.
- 🔨 **Falta**: precisa ser construído.
- 👤 **Depende do Vitor**: conta, chave, custo ou decisão.

**Suposição registrada:** "no mesmo arquivo, se possível" foi lido como "no mesmo
repositório do server". O front ficará em `frontend/`.

---

## 1. Dados que existem hoje

| API | Rota | Registros | Períodos | Granularidade |
| --- | --- | --- | --- | --- |
| CAGED | `/caged` | 1.502 | 2020-01 a 2026-09 (81 meses) | mês × seção CNAE |
| CEMPRE | `/cempre` | 66 | 2022 a 2024 | ano × seção CNAE + Total |
| RFB (CNPJ) | `/rfb` | 42 | 2026-10 e 2026-11 | mês × seção CNAE + Total |
| IBGE | `/ibge` | 66 | 2001 a 2026 | ano × indicador, município inteiro |

Limites que os dashboards precisam respeitar:

- **Não existe dado por bairro em nenhuma API.** "Área" hoje só pode ser setor
  econômico (seção CNAE, A a U).
- O CAGED grava só a letra (`C`); CEMPRE e RFB gravam letra + nome
  (`C Indústrias de transformação`). A chave comum é a letra.
- RFB tem 2 meses: dá para comparar, não para falar em tendência. Aberturas do mês
  mais recente vêm subestimadas (registrado no BACKLOG).
- CEMPRE: `null` significa "não divulgado", nunca zero. Nas seções T e U o salário
  0,0 não é um salário real.
- IBGE: PIB vai até 2023, população até 2026, e há anos sem publicação.
- As fontes têm datas e conceitos diferentes (fluxo mensal, estoque anual, cadastro).
  A análise integrada mostra o período de cada número e nunca soma fontes.

## 2. Backend

### 2.1 Funcionais

| ID | Requisito | Situação |
| --- | --- | --- |
| B01 | Listar CAGED com filtros de competência e setor, paginação até 1.000 | ✅ `GET /caged/` |
| B02 | Série mensal do CAGED (admissões, demissões, saldo) | ✅ `GET /caged/serie` |
| B03 | Criar, atualizar e apagar CAGED com token de uso único | ✅ `POST`, `DELETE` |
| B04 | Listar CEMPRE por ano e setor, com ou sem Total | ✅ `GET /cempre/` |
| B05 | Listar RFB por competência e setor, com ou sem Total | ✅ `GET /rfb/` |
| B06 | Listar IBGE por indicador e ano; valor mais recente | ✅ `GET /ibge/`, `/ibge/joinville` |
| B07 | Resumo por fonte (total, períodos, último período) | ✅ `/{fonte}/stats/resumo` |
| B08 | Buscar registro por ID nas 4 fontes | ✅ |
| B09 | Saúde da API e do banco | ✅ `GET /health` |
| B10 | Agente em português com 5 ferramentas só de leitura | ✅ `POST /perguntar` (Gemini) |
| B11 | Atualização automática: CAGED diário 2h, CEMPRE dia 1 às 3h, IBGE dia 1 às 5h, RFB dia 15 às 4h | ✅ `src/scheduler` |
| B12 | Guardar o resultado de cada execução automática (início, fim, sucesso ou erro) | ✅ |
| B13 | Consultar agenda e última execução de cada automação | ✅ |
| B14 | Pedir código de acesso por email | ✅ |
| B15 | Trocar o código por sessão; sair; saber quem está logado | ✅ |
| B16 | Exigir sessão nas rotas de dados e no agente | ✅ |
| B17 | Garantir texto sem `{`, `}`, `[`, `]` na resposta do agente | ✅ |
| B18 | Backup do banco com verificação e restauração testada | ✅ local; envio à nuvem 👤 |
| B19 | Entregar o front compilado na mesma origem da API | ✅ |
| B20 | Dados por bairro | fase 2 (D1) |

Nenhuma mudança nas rotas de dados é necessária para os dashboards por setor: as
rotas atuais já entregam tudo (o CAGED completo cabe em duas páginas).

### 2.2 Não funcionais

| ID | Requisito | Situação |
| --- | --- | --- |
| B30 | Falha de uma fonte não derruba as outras | ✅ |
| B31 | Cargas idempotentes e migrações versionadas | ✅ 8 migrações |
| B32 | Scheduler em processo próprio, um só | ✅ |
| B33 | Testes e lint no CI | ✅ 290 testes do backend e 29 do front, Ruff limpo |
| B34 | Tipos (mypy) | ⚠️ configurado, mas com 71 erros antigos e fora do CI; a v2.0.0 não aumentou esse número |
| B35 | Smoke test de todas as rotas GET | ✅ deve continuar funcionando, inclusive com login |
| B36 | Agente: 3 a 300 caracteres, 5 passos, 5/min, 200/dia | ✅ limite em memória por processo |
| B37 | Resposta do agente em até 5 s na maioria das perguntas | ⚠️ ~2 s no README; medir de novo |
| B38 | Nenhum segredo no código nem na imagem Docker | ✅ |
| B39 | Configuração só por variável de ambiente | ✅ |
| B41 | Um comando sobe o projeto inteiro e mostra o link do site | ✅ `uv run python main.py` |
| B40 | Estado compartilhável entre instâncias (sessões e limites no banco) | ⚠️ códigos, sessões e execuções sim; limites do chat ainda em memória |

## 3. Front-end

### 3.1 Funcionais

| ID | Requisito | Situação |
| --- | --- | --- |
| F01 | Entrar com email + código de uso único | ✅ |
| F02 | **Visão geral**: indicadores das 4 APIs, cada um com fonte e período | ✅ |
| F03 | **CAGED**: série mensal, saldo acumulado, filtro de período, ranking e detalhe por setor | ✅ |
| F04 | **CEMPRE**: unidades, pessoal ocupado e salário por setor e por ano | ✅ |
| F05 | **RFB**: ativas, aberturas, encerramentos, MEI e Simples por setor, comparação entre meses | ✅ |
| F06 | **IBGE**: população, PIB e participação no PIB de SC ao longo dos anos; PIB por habitante só em anos com os dois dados | ✅ |
| F07 | **Por área**: escolher um setor e ver CAGED, CEMPRE e RFB lado a lado | ✅ |
| F08 | **Análise integrada**: cruzar as 4 APIs por setor e no município | ✅ |
| F09 | **Automações**: agenda, última execução, erro e idade do dado | ✅ |
| F10 | **Chat** com o mesmo agente, em texto humano, com sugestões de pergunta | ✅ |
| F11 | Ver qualquer gráfico como tabela e baixar em CSV | ✅ |
| F12 | Estados claros: carregando, vazio, erro, fonte fora do ar, sessão vencida | ✅ |

Fora do escopo: editar ou apagar dados e disparar cargas pela tela. As escritas usam
token emitido só no servidor, e a carga da RFB baixa vários GB por cerca de 1h30.

### 3.2 Não funcionais

| ID | Requisito |
| --- | --- |
| F20 | React + TypeScript + Vite, na pasta `frontend/` |
| F21 | Nenhum dado simulado: valor ausente aparece como "não divulgado" ou "sem dado" |
| F22 | Funciona de 360 px a 1440 px sem rolagem lateral da página |
| F23 | Carga inicial de até 200 KB de JavaScript comprimido; gráficos carregados sob demanda |
| F24 | Contraste AA, navegação por teclado, cor nunca como único sinal |
| F25 | Números e datas no formato brasileiro |
| F26 | Falha em uma fonte não derruba as outras telas |
| F27 | Lint, tipos, testes e build no CI |
| F28 | Sem fontes, scripts ou rastreadores de terceiros |

## 4. Segurança e privacidade

| ID | Requisito | Situação |
| --- | --- | --- |
| S01 | Código de 6 dígitos, 10 min, uso único, no máximo 5 tentativas, válido só no navegador que pediu; banco guarda só HMAC | ✅ |
| S02 | Qualquer email permanente entra, provando a posse pelo código; caixas temporárias comuns recusadas | ✅ |
| S03 | Limite de pedidos de código por email, por IP e total do dia | ✅ |
| S04 | Sessão em cookie `HttpOnly`, `Secure`, `SameSite=Strict`, 8 h, revogável; nada em `localStorage` | ✅ |
| S05 | Proteção CSRF: `SameSite=Strict` + conferência de `Origin` nas escritas | ✅ |
| S06 | Cabeçalhos de segurança (CSP, `nosniff`, `frame-ancestors 'none'`, `Referrer-Policy`) | ✅ |
| S07 | Código e email nunca aparecem em log de produção | ✅ |
| S08 | Apagar códigos e sessões vencidos | ✅ códigos e sessões; `api_tokens` segue no BACKLOG |
| S09 | Escritas só com token de uso único | ✅ |
| S10 | RFB só agregada, sem sócios | ✅ |
| S11 | Aviso de privacidade: quais dados pessoais (só email), para quê e por quanto tempo | ✅ |
| S12 | Backup sem emails, códigos, sessões nem tokens | ✅ |
| S13 | HTTPS em produção | 👤 vem com o Cloud Run |
| S14 | Aviso no chat: não digitar dado pessoal (a pergunta vai para o Gemini) | ✅ |

## 5. Backup e Google Cloud

| ID | Requisito | Situação |
| --- | --- | --- |
| G01 | `pg_dump` das tabelas de dados, com SHA-256 e teste de restauração em banco separado | ✅ |
| G02 | Envio ao Cloud Storage: bucket privado, versões, retenção | ✅ código (não executado); 👤 bucket e custo |
| G03 | API + front em uma imagem no Cloud Run (cota gratuita) | ✅ imagem construída e testada; 👤 deploy |
| G04 | PostgreSQL em VM `e2-micro` gratuita (Cloud SQL não tem faixa gratuita permanente) | 👤 criação |
| G05 | Automações na mesma VM do banco, com o processo do scheduler atual | 👤 criação; medir memória da RFB |
| G06 | Segredos no Secret Manager | 👤 |
| G07 | Região dos EUA (`us-central1`): a VM e o armazenamento gratuitos só existem lá | decidido (D4) |
| G08 | Alerta de orçamento antes de criar qualquer recurso | 👤 |
| G10 | Hospedagem gratuita na internet | ✅ plano em `HOSPEDAGEM_GRATUITA.md`; 👤 contas e autorização |
| G09 | Plano de migração com volta atrás documentado | ✅ |

Riscos já identificados:

- A carga da RFB baixa arquivos de mais de 2 GB. No Cloud Run o disco comum é memória,
  por isso ela vai para a VM (30 GB de disco). Falta medir se cabe na memória da
  `e2-micro`; se não couber, a RFB roda no Mac e só o resultado sobe.
- "Faixa gratuita" não é trava: exige conta de faturamento, e o que passar do limite
  é cobrado. O alerta de orçamento avisa, mas não bloqueia.
- A página oficial não fala do custo do IP externo da VM: confirmar antes de criar.
- Emails de login ficarão nos EUA: dizer isso no aviso de privacidade.

## 6. Agentes no Orca

| ID | Requisito | Situação |
| --- | --- | --- |
| O01 | Engenheiro de software sênior, em worktree próprio | ver `docs/AGENTES_ORCA.md` |
| O02 | Arquiteto de software e segurança, somente leitura | idem |
| O03 | Dev sênior de testes, escreve só em testes | idem |

## 7. Decisões do Vitor (30/11/2026)

| ID | Decisão |
| --- | --- |
| D1 | Setor econômico agora; bairro na fase 2, com tabela e rota próprias |
| D2 | **Revista no mesmo dia:** qualquer email entra (Univille, Gmail, Outlook...); envio por Gmail SMTP, senha de app posta pelo Vitor no `.env` |
| D3 | Fechar tudo com login (dados e chat). Nexus e outros consumidores sem login deixam de ler |
| D4 | Google Cloud só na faixa gratuita |
| D5 | Em aberto: cota do Gemini na apresentação. O BACKLOG registra 20 pedidos/dia por modelo no plano gratuito (cerca de 10 perguntas); conferir no AI Studio |

## 8. Divergências encontradas na documentação

Corrigidas na v2.0.0 (README, `SECURITY.md` e `API_DESCRIPTION`): contagem de testes,
migrações, pipelines e ferramentas do agente; raciocínio padrão do agente; formato da
competência. Lista completa em [`CHANGELOG.md`](CHANGELOG.md).
