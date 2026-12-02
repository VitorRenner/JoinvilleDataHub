# BACKLOG - CAGED API

## Objetivo

Este documento registra a evolução técnica do projeto CAGED API.

O objetivo é organizar as funcionalidades, melhorias e decisões arquitetônicas
adotadas durante o desenvolvimento, permitindo acompanhar a evolução do sistema
de forma semelhante ao fluxo de trabalho de equipes profissionais de engenharia
de software.

---

# Histórico de Desenvolvimento

## Sessão 01

### Concluído

- Estruturação inicial do projeto.
- Configuração do ambiente Python.
- Configuração do PostgreSQL.
- Integração inicial com FastAPI.
- Organização inicial da estrutura de diretórios.

---

## Sessão 02

### Concluído

- Organização da arquitetura em camadas.
- Separação entre Routers, Database, Collectors, Services e Transformers.
- Ajustes na inicialização da aplicação.
- Padronização da estrutura do projeto.

---

## Sessão 03

### Concluído

- Configuração da conexão com o banco de dados.
- Criação dos Models.
- Implementação do Repository.
- Primeiros testes de persistência dos dados.

---

## Sessão 04

### Concluído

- Implementação da API REST.
- Desenvolvimento do CRUD do CAGED.
- Integração com Swagger/OpenAPI.
- Ajustes nos endpoints e respostas HTTP.

---

## Sessão 05

### Concluído

- Implementação da estrutura BaseCollector.
- Criação do CagedCollector.
- Criação do IBGECollector.
- Organização da camada de coleta de dados.

---

## Sessão 06

### Concluído

- Implementação dos Transformers.
- Estruturação do pipeline de transformação.
- Validação dos registros.
- Preparação dos dados para persistência no banco.

---

## Sessão 07 (20/07/2026)

### Concluído

- Auditoria completa da arquitetura do projeto.
- Revisão técnica dos principais arquivos.
- Refatoração e padronização do código.
- Revisão dos Routers.
- Revisão dos Collectors.
- Revisão dos Transformers.
- Revisão do Repository.
- Revisão dos Models.
- Revisão dos Services.
- Padronização das responsabilidades entre as camadas.
- Definição da estratégia de evolução do projeto.
- Criação do BACKLOG.md.

### Decisões arquitetônicas

- O projeto deixa de ser tratado como um projeto universitário e passa a ser
  desenvolvido como um ecossistema profissional.
- Todas as decisões técnicas deverão possuir justificativa arquitetônica.
- Novas tecnologias serão adotadas apenas quando resolverem um problema real do
  projeto.
- O desenvolvimento seguirá uma evolução incremental, semelhante ao fluxo
  utilizado em equipes profissionais.

---

## Sessão 08 (04/08/2026)

### Concluído

- Implementação da coleta oficial dos dados do Novo CAGED via FTP do Ministério
  do Trabalho e Previdência (`ftp.mtps.gov.br/pdet/microdados/NOVO CAGED`).
- Download automático dos arquivos oficiais (CAGEDMOV, CAGEDFOR e CAGEDEXC) por
  competência, com cache local em `data/raw/caged`.
- Extração dos arquivos `.7z` oficiais (biblioteca `py7zr`).
- Correção do código do município de Joinville usado no filtro dos microdados (o
  arquivo oficial não usa o código IBGE completo, e sim o código sem dígito
  verificador).
- Correção do ano inicial de cobertura do coletor para 2020, início da série do
  Novo CAGED (o valor anterior correspondia ao CAGED antigo, de layout
  diferente).
- Implementação da agregação das movimentações individuais (uma linha por
  trabalhador) em saldo de admissões, demissões e saldo por competência e setor,
  combinando movimentações dentro do prazo, fora do prazo e exclusões — igual à
  metodologia oficial de apuração do Novo CAGED.
- Detecção automática da competência mais recente publicada, usada como padrão
  pelo coletor e pelo serviço de atualização quando nenhuma competência é
  informada.
- Ajuste do intervalo padrão do Scheduler (antes 30 segundos, incompatível com
  uma fonte de dados publicada mensalmente) para verificação diária.
- Validação do pipeline completo (Collector → Transformer → Repository →
  PostgreSQL) com dados reais da competência 2026/06, incluindo teste de
  idempotência do upsert.

## Sessão 09 (01/10/2026 – 15/10/2026) — Integração do CEMPRE (IBGE)

### Concluído

- Integração do CEMPRE (Cadastro Central de Empresas, IBGE) como segunda fonte
  de dados, no mesmo servidor do CAGED.
- Coleta via API do SIDRA, tabela 9510 (CEMPRE por seção da CNAE 2.0), com as
  variáveis unidades locais (706), pessoal ocupado (707) e salário médio mensal
  (10143).
- Transformer com pivot do formato "esticado" do SIDRA (uma linha por variável)
  para o formato "achatado" do projeto (uma linha por ano + setor).
- Tratamento dos símbolos especiais do IBGE: `-` (zero absoluto) vira 0; `X`
  (sigiloso), `...` (não disponível) e `..` (não se aplica) viram NULL.
- Tabela `cempre_emprego` criada via Alembic (primeiro uso de migrações no
  projeto), com uma segunda migração liberando NULL nas colunas numéricas.
- Repositório próprio (`repositorio_cempre.py`) com upsert idempotente pela
  chave ano + setor.
- Service de atualização com carga histórica pela linha de comando (`python -m
  src.services.atualizacao_cempre 2022 2023`), processando cada ano de forma
  independente.
- Router somente leitura em `/cempre` (listagem com filtros, resumo e busca por
  ID), incluindo o filtro `incluir_total` para evitar soma dobrada com a linha
  "Total".
- Registro protegido do router no `app.py`: se o CEMPRE falhar, a API sobe sem a
  rota `/cempre` e o CAGED segue funcionando.
- Job mensal do CEMPRE no scheduler, com gatilho de data fixa (`cron`, dia 1º às
  3h) e tratamento de erro próprio, isolado do job do CAGED.
- Testes do router e do transformer (18 testes passando).
- Validação do pipeline completo com dados reais de 2022, 2023 e 2024, incluindo
  teste de idempotência do upsert e teste do downgrade da migração.

### Decisões arquitetônicas

- Cada fonte de dados fica isolada nos próprios arquivos (collector,
  transformer, repositório, service, router), no mesmo servidor, para que a
  falha de uma não derrube a outra.
- Valores não divulgados pelo IBGE são gravados como NULL, e não como 0, para
  não confundir "não sabemos" com "zero".
- Rotas do CEMPRE são somente leitura: o dado é oficial e apenas o service grava
  no banco.
- Agendamentos de fontes com publicação esparsa usam data fixa no calendário, e
  não intervalo, porque o intervalo recomeça a cada reinício do servidor.

## Sessão 10 (20/10/2026 – 10/11/2026) — Integração da RFB (CNPJ)

### Concluído

- Integração da base de CNPJ da Receita Federal como terceira fonte de dados, no
  mesmo servidor do CAGED e do CEMPRE.
- Coleta via WebDAV do servidor de arquivos da RFB, com descoberta automática da
  competência mais recente (`PROPFIND`).
- Leitura dos arquivos Estabelecimentos, Empresas e Simples em blocos, filtrando
  Joinville (código RFB `8179`) sem carregar os arquivos inteiros na memória.
- Download com retry e timeout, validação de tamanho e assinatura do zip antes
  da leitura, e pasta temporária apagada ao final de cada execução.
- Transformer com mapa divisão da CNAE → seção, usando os mesmos nomes de setor
  do CEMPRE, e agregação em ativas, aberturas, encerramentos, ativas MEI e
  ativas Simples.
- Tabela `rfb_empresas` criada via Alembic, com chave única competência + setor.
- Repositório próprio (`repositorio_rfb.py`) com upsert idempotente e checagem
  de competência já processada.
- Service de atualização com competências e flag `--forcar` pela linha de
  comando.
- Router somente leitura em `/rfb` (listagem com filtros, resumo com
  competências disponíveis e busca por ID), com registro protegido no `app.py`.
- Job mensal da RFB no scheduler (`cron`, dia 15 às 4h), com tratamento de erro
  próprio e `max_instances=1`.
- Documentação da fonte em `docs/RFB_API.md`.

### Decisões arquitetônicas

- A RFB é gravada agregada por competência + setor, e não empresa por empresa:
  mantém o padrão do projeto e evita armazenar dados pessoais.
- O arquivo de sócios não é baixado, por risco de LGPD e por não agregar ao
  objetivo do projeto.
- As colunas numéricas da RFB são `NOT NULL` com padrão 0: a contagem é feita
  pelo próprio projeto, então não existe valor sigiloso ou indisponível.
- Competências já processadas são puladas, para não baixar vários GB sem
  necessidade.

## Sessão 11 (11/11/2026) — Validação ponta a ponta da v0.4

### Concluído

- Execução da suíte de testes automáticos (`uv run pytest -q`): 18 testes
  passando.
- Teste manual da API pelo Swagger (`/docs`) com o PostgreSQL local: `/health`
  respondendo 200 com o banco conectado e as quatro rotas (`/caged`, `/ibge`,
  `/cempre`, `/rfb`) registradas.
- Validação do CAGED (`/caged/stats/resumo`): 118 registros no banco.
- Validação do CEMPRE (`/cempre/stats/resumo` e `/cempre/`): 66 registros (3
  anos x 22 linhas); filtro por `ano` funcionando; `incluir_total=false`
  removendo a linha "Total"; soma dos setores de 2022 igual à linha "Total"
  (44.425 unidades locais).
- Primeira carga real da RFB no banco local (competência 2026-10), em cerca de
  92 minutos: 302.338 estabelecimentos de Joinville filtrados dos arquivos
  nacionais, 293.558 CNPJs básicos, todos encontrados no arquivo Empresas, e
  225.457 registros no Simples.
- Retry do download validado na prática: a conexão com a RFB caiu na primeira
  tentativa do `Estabelecimentos0.zip` e a segunda tentativa concluiu o arquivo.
- Pasta temporária `data/rfb_temp` apagada ao final da execução, como planejado.
- Validação da RFB na API (`/rfb/stats/resumo` e `/rfb/`): 21 registros (20
  setores + Total); soma dos setores igual à linha "Total" em todas as colunas
  (134.732 ativas, 781 aberturas, 478 encerramentos, 68.936 MEI, 35.702
  Simples).
- Conferência de coerência dos dados: setores K (financeiro) e L (imobiliário)
  sem MEI, o que está de acordo com a legislação do MEI; setor U ausente por não
  ter empresas em Joinville.

### Problemas encontrados

- O retry do download da RFB recomeça o arquivo do zero quando a conexão cai
  (cerca de 8 minutos perdidos no `Estabelecimentos0.zip`, de 2,2 GB).
- O `criado_em` dos registros da RFB marca o início da execução (14:00) e não o
  momento da gravação (15:32): a sessão do banco fica com uma transação aberta
  durante todo o download.
- O router `/ibge` é um placeholder: `/ibge/municipios` devolve Joinville fixo
  no código e `/ibge/` responde "Em desenvolvimento". Os dados reais do IBGE
  entram pelo CEMPRE.
- Na listagem do CEMPRE, a linha "Total" aparece entre os setores T e U, por
  causa da ordenação alfabética.
## Sessão 12 (12/11/2026) — Testes no Swagger e correção do CAGED

### Concluído

- Bateria de testes manuais no Swagger das três fontes:
    - RFB: 8 de 8 cenários aprovados (`stats/resumo`, `incluir_total`
      false/true, filtro por setor, competência inválida → 422, `limit=0`
      barrado, id inexistente → 404, id 21 → linha "Total").
    - CEMPRE: `stats/resumo` (66 registros), filtro por setor e id inexistente →
      404.
    - CAGED: `stats/resumo` e listagem.
- Cruzamento RFB x CEMPRE na indústria: 13.318 ativas na RFB, sendo 8.518 MEI;
  sem MEI restam cerca de 4.800, próximo das 3.847 unidades locais do CEMPRE
  2024 (as duas fontes são coerentes).
- Correção do bug de sobrescrita do CAGED (branch
  `fix/caged-sobrescrita-competencias`):
    - Causa raiz: o collector agregava MOV + FOR + EXC pela `competênciamov`;
      declarações atrasadas de meses anteriores (FOR/EXC) viravam linhas desses
      meses, e o upsert (`ON CONFLICT DO UPDATE`) substituía os valores
      completos já gravados por valores parciais.
    - Teste escrito antes da correção (`tests/test_collector_caged.py`),
      falhando (vermelho) e depois passando (verde).
    - `_agregar_movimentacoes` passou a receber a competência e a descartar
      registros de outras competências.
    - Backup da tabela em `caged_backup_20261112` (118 linhas) antes da limpeza.
    - Recarga de 202605 (18 setores, 436 registros FOR/EXC descartados) e 202606
      (19 setores, 370 descartados).
    - Validação: 37 registros; indústria em 202605 com 3.724 admissões (antes
      13); `admissoes − demissoes = saldo` em todas as linhas.
- Suíte de testes: 20 testes passando.

### Problemas encontrados

- Registro de teste manual no CAGED (`setor = "TECNOLOGIA"`, competência
  202608), removido na limpeza.
- Listagens do CAGED e do CEMPRE sem `order_by` (os anos do CEMPRE vieram como
  2024, 2022, 2023).
- A rota `/caged` não valida o formato da competência (AAAAMM), diferente da
  `/rfb`, que devolve 422.
- O `stats/resumo` do CAGED e do CEMPRE não lista as competências/anos
  disponíveis, diferente da RFB.

## Sessão 13 (16/11/2026) — Separação dos models por fonte

### Concluído

- `src/database/models.py` dividido no pacote `src/database/models/`, um arquivo
  por fonte (`caged.py`, `cempre.py`, `rfb.py`).
- `models/__init__.py` reexporta as três classes: nenhum import do projeto
  precisou mudar.
- Validação: 20 testes passando, Black e Ruff sem erros na pasta nova e `alembic
  check` sem diferença nas três tabelas.
- README atualizado com a RFB, o CI e a nova estrutura.
- Avisos do Ruff zerados (76 → 0): migrações fora do lint, imports
  arrumados e 34 linhas longas quebradas.
- Lint do Ruff passou a ser obrigatório no CI (sem `continue-on-error`).

### Problemas encontrados

- O `alembic check` acusa a tabela `caged_backup_20261112`, que existe no banco
  mas não tem model. Não gerar migração com `--autogenerate` antes de apagá-la,
  senão ela entra como `drop_table`.
- `ruff check .` encontra 76 avisos antigos em outros arquivos.

## Sessão 14 (18/11/2026) — Token da RFB no .env e testes da RFB

### Concluído

- `RFB_SHARE_TOKEN` saiu do `settings.py` e passou a vir do `.env`
  (padrão vazio, para a API e o CI subirem sem ele).
- `RfbCollector` recusa rodar com o token vazio (`ValueError` com mensagem
  clara, em vez de um 401 no meio do download).
- `.env.example` e `.env.docker` atualizados com a variável.
- Token validado com o `inspecionar_rfb`: 30 colunas, 131.707 estabelecimentos
  de Joinville no `Estabelecimentos0` (todos SC), arquivo de 14/11/2026.
- Criados `tests/test_transformer_rfb.py` (6 testes) e
  `tests/test_rfb_router.py` (6 testes), sem baixar nada da Receita.
- Suíte: 20 → 32 testes passando; Ruff sem erros.

### Problemas encontrados

- O `inspecionar_rfb` baixa o `Estabelecimentos0.zip` inteiro (~2,2 GB,
  ~19 min) e não apaga no fim; usar só para inspeção, não como teste rápido.

## Sessão 15 (19/11/2026) — Revisão das configurações (v1.0.0)

### Concluído

- `settings.py` passa a ser a fonte única das configurações: título,
  descrição e versão da API saem do `app.py` e passam a ser lidos do
  settings.
- Nome da API atualizado para "Joinville Data Hub", com a descrição
  citando as três fontes (CAGED, CEMPRE/IBGE e RFB).
- CORS configurável pelo `.env` (`CORS_ORIGINS`, lista em JSON), para
  liberar o front Nexus sem mexer no código.
- `CAGED_BASE_URL` (Portal da Transparência, sem uso) substituído por
  `CAGED_FTP_HOST` e `CAGED_FTP_DIRETORIO`, que são de fato usados pelo
  collector.
- Códigos de Joinville centralizados no settings:
  `CAGED_MUNICIPIO_JOINVILLE` (420910), `IBGE_MUNICIPIO_JOINVILLE`
  (4209102) e `RFB_MUNICIPIO_JOINVILLE` (8179).
- Collectors do CAGED, CEMPRE e IBGE lendo endereços e códigos do
  settings, sem valores fixos no código.
- Comentários do bloco da RFB no settings reescritos: um comentário
  técnico por variável.
- `.env.example` reorganizado por fonte, com `CORS_ORIGINS` e as
  variáveis da RFB.
- Validação: 32 testes passando, Ruff sem erros e API subindo com o
  Swagger em `/docs`.

## Sessão 16 (19/11/2026) — Segurança da API (v1.1.0)

### Concluído

- Rotas de escrita (`POST /caged/`, `POST /caged/bulk`, `DELETE /caged/{id}`)
  passaram a exigir token de uso único no header `X-API-Token`; leitura segue
  pública.
- Tokens emitidos só no servidor (`python -m src.scripts.gerar_token`), sem
  rota HTTP; validade de 15 min (máx. 60); banco guarda só o hash SHA-256;
  consumo atômico com um `UPDATE` condicional (nova tabela `api_tokens`,
  migration `5e8c1f0a9b2d`).
- Validação de entrada no `CagedCreate`: competência `YYYYMM`, setor de 1 a
  100 caracteres, admissões e demissões não negativas; `/bulk` limitado a
  1.000 registros.
- CORS fechado: sem credenciais, só `GET`/`POST`/`DELETE` e os headers
  `Content-Type` e `X-API-Token`.
- `SECURITY.md` e `docs/AI_USAGE.md` criados; README atualizado.
- Suíte: 32 → 58 testes passando; Ruff sem erros.

### Problemas encontrados

- `POST /caged/` e `/caged/bulk` davam 500 desde sempre: o router passava
  dicts para `upsert_caged`, que espera schemas. Corrigido; as rotas nunca
  tinham sido testadas.
- Qualquer escrita que falhe (422, 404 ou 500) também consome o token, porque
  ele é consumido na dependência, antes do corpo e da escrita. Aceito: falha fechada.
- O commit `0cdd50a` do histórico tem um `.env` com a senha de um Postgres
  local já trocada. Histórico não reescrito.

## Sessão 17 (19/11/2026) — Agente /perguntar com LLM (v1.2.0)

### Concluído

- `POST /perguntar`: perguntas em português respondidas por um agente com
  Gemini (`google-genai`) usando tool calling manual sobre 4 ferramentas só de
  leitura (`listar_periodos`, `consultar_caged`, `consultar_cempre`,
  `consultar_rfb`) em `src/agent/`.
- Ferramentas padronizam setores pela seção CNAE (o CAGED grava só a letra; o
  CEMPRE e a RFB gravam letra + nome), validam argumentos, limitam a 60 linhas
  e já devolvem os totais somados.
- Guardrails: pergunta de 3 a 300 caracteres, até 5 passos, 5 perguntas por
  minuto por IP, 200 por dia; sem `GEMINI_API_KEY` a rota fica em 503; falha
  do provedor vira 502 genérico.
- Conjunto de avaliação com 20 casos (16 numéricos e 4 recusas, incluindo
  prompt injection), com gabarito calculado do banco na hora
  (`src/agent/avaliacao.py`, `src/scripts/avaliar_agente.py`), retomável.
- Suíte: 58 → 95 testes, todos com modelo falso (o CI não chama o LLM).
- README, SECURITY.md, AI_USAGE.md e `.env.example` atualizados.

### Problemas encontrados

- `gemini-2.5-flash` não está mais disponível para contas novas (404).
- `gemini-3.8-flash` levou mais de 100 s por chamada; `gemini-3.5-flash`
  respondeu em ~8 s e virou o padrão.
- Os modelos atuais não aceitam o papel `tool`: as respostas das ferramentas
  voltam com o papel `user`.
- Cota gratuita: 5 pedidos por minuto e 20 por dia por modelo. A avaliação
  completa (~40 pedidos) precisa de 2 dias no plano gratuito; parcial: 9/9.
- Revisão independente: CAGED sem período devolvia os meses mais antigos
  (agora usa o mais recente e separa totais por mês); `truncado` errado no
  limite exato; avaliador aceitava saldo com sinal trocado e recusa que chutava
  número; IPs nunca saíam da memória do limitador; erro de banco numa
  ferramenta virava 500. Todos corrigidos e com teste.

## Sessão 18 (24/11/2026) — Server v1.3.0 pronto para o front

### Concluído

- Auditoria do banco (`src/scripts/auditoria_dados.sql`): nulos, duplicados,
  formatos e meses faltando em todas as fontes.
- CAGED: série completa de 2020-01 a 2026-09 (81 competências, 1.502
  registros), com a metodologia oficial MOV + FOR − EXC. O job baixa todo mês
  que falta e recalcula a série inteira numa única transação.
- CAGED: cache só com o recorte de Joinville (`data/raw/caged_joinville/`);
  os arquivos oficiais de ~500 MB por mês são apagados depois de filtrados.
- CAGED validado contra os números publicados (diferença abaixo de 5%).
- Competência do CAGED no formato `AAAA-MM`, igual à RFB (migration
  `b8e3f5a1d2c7`); `/caged` recusa outro formato com 422.
- Migration do índice `ix_caged_movimentacao_id`; tabela
  `caged_backup_20261112` apagada.
- RFB: competência 2026-11 carregada; ETL idempotente conferido.
- IBGE real: população estimada e PIB municipal (SIDRA), com tabela, ETL,
  job e rotas próprios (`/ibge`, `/ibge/joinville`, `/ibge/stats/resumo`).
- API: `/caged/serie`, `stats/resumo` padronizado nas 4 fontes, ordenação
  com a linha "Total" no fim e CORS para o Vite (porta 5173).
- Agente: ferramenta `consultar_ibge`, raciocínio `minimal`, limite de 10 s
  por chamada (mínimo aceito pelo Gemini) com nova tentativa e resposta em
  linhas (`resposta_linhas`).
- `src/scripts/smoke_api.py`: chama todas as rotas GET do OpenAPI.
- Aviso de `utcfromtimestamp` removido; testes: 98 → 120.

## Sessão 19 (30/11/2026) — Painel web, login por email e backup

### Concluído

- Painel React em `frontend/`, servido em `/painel`, com as 4 APIs, visão por setor,
  análise integrada, automações e chat. Detalhe em `docs/DIARIO_FRONT.md`.
- Login por código de email e sessão em cookie; dados, Swagger e agente fechados.
- Histórico das execuções automáticas (`execucoes_etl`) e rota `/automacoes`.
- Resposta do agente garantida em texto puro.
- Backup dos dados com restauração testada; plano do Google Cloud.
- Requisitos completos em `docs/REQUISITOS.md`.

### Problemas encontrados

- Só duas competências da RFB: não dá para falar em tendência.
- Nenhuma API tem dado por bairro (fase 2).

---

### Backlog Atual

## Prioridade P0 (Versão 1.0)

- [x] Implementar coleta oficial dos dados do CAGED.
- [x] Implementar download automático dos arquivos.
- [x] Processar os arquivos oficiais.
- [x] Integrar Collector → Transformer → Repository.
- [x] Finalizar o fluxo automático do Scheduler.
- [x] Validar todo o pipeline de atualização.
- [x] Concluir a integração prática com o IBGE (CEMPRE).
- [x] Disponibilizar o CEMPRE na API (`/cempre`).
- [x] Agendar a atualização automática do CEMPRE.
- [x] Concluir a integração prática com a RFB (CNPJ).
- [x] Disponibilizar a RFB na API (`/rfb`).
- [x] Agendar a atualização automática da RFB.
- [x] Revisar configurações da aplicação.

---

## Prioridade P1

- [ ] Melhorar tratamento de erros.
- [ ] Melhorar documentação técnica.
- [ ] Revisar desempenho das consultas.
- [ ] Revisar tratamento de exceções da API.
- [ ] Avaliar a carga dos anos do CEMPRE anteriores a 2022 (outras tabelas do
      SIDRA, possível mudança de metodologia).
- [x] Separar `models.py` por fonte de dados (`src/database/models/`:
      `caged.py`, `cempre.py`, `rfb.py`).
- [x] Zerar os avisos do Ruff (76 → 0 em 16/11/2026) e tornar o lint
      obrigatório no CI.
- [x] Mover o `RFB_SHARE_TOKEN` do `settings.py` para o `.env`.
- [x] Autenticação das rotas de escrita com token de uso único.
- [ ] Rate limiting nas rotas públicas de dados.
- [ ] Dados por bairro: tabela e rota próprias a partir das planilhas revisadas.
- [ ] Conferir a primeira carga completa da RFB no GitHub Actions (competência
      2026-12): tempo e disco do runner. Em 02/12/2026 a conexão com a Receita a
      partir do GitHub funcionou, mas 2026-11 já estava no banco e nada foi baixado.
      (Substitui "medir com 900 MB antes do Google Cloud": a RFB não roda mais em VM.)
- [ ] Painel na raiz do site, sem `/painel` (exige mover a API para `/api`).
- [ ] Vercel Hobby é só para uso não comercial: mudar para o Pro se o uso for da empresa.
- [ ] Confirmar a entrega do código de login em Outlook e Univille a partir da Vercel.
- [ ] Limites do agente em armazenamento compartilhado (Redis), não por processo.
- [ ] Completar a avaliação do agente (casos pendentes por cota).
- [ ] Limpeza periódica dos tokens usados ou vencidos na tabela `api_tokens`.
- [ ] Avaliar reprocessar as últimas 2–3 competências da RFB a cada execução
      (aberturas do mês mais recente vêm subestimadas).
- [ ] Avaliar a carga da série histórica de aberturas da RFB a partir de um
      único arquivo mensal.
- [x] Criar migração para o índice `ix_caged_movimentacao_id`.
- [ ] Fazer o retry do download da RFB continuar de onde parou (cabeçalho HTTP
      `Range`), em vez de recomeçar o arquivo do zero.
- [x] CAGED: tratar FOR/EXC nos meses de origem (somar FOR, descontar EXC).
- [x] Adicionar `order_by` nas listagens do CAGED e do CEMPRE.
- [x] Validar o formato da competência na rota `/caged`.
- [x] Padronizar o `stats/resumo` das fontes.
- [x] Apagar a tabela `caged_backup_20261112`.
---

## Prioridade P2

- [ ] Implementar testes unitários.
- [ ] Implementar testes de integração.
- [ ] Configurar Docker.
- [ ] Configurar Docker Compose.
- [ ] Implementar GitHub Actions.
- [x] Implementar Alembic.
- [ ] Adicionar Logging estruturado.
- [ ] Implementar Health Check.
- [ ] Configurar Observabilidade.
- [ ] Planejar Deploy.
- [ ] Avaliar troca de `httpx` por `httpx2` (aviso de depreciação do Starlette
      nos testes).
- [ ] Adicionar teste para a leitura dos anos pela linha de comando no service
      do CEMPRE.
- [x] Criar testes do transformer e do router da RFB (`test_transformer_rfb.py`,
      `test_rfb_router.py`), com CSV pequeno de exemplo.
- [ ] Abrir a sessão do banco no service da RFB só na hora de gravar, para não
      manter uma transação aberta durante o download.
- [x] Implementar o router `/ibge` de verdade (população e PIB do SIDRA).
- [x] Ordenar a listagem do CEMPRE com a linha "Total" sempre no fim.
- [x] Trocar `datetime.utcfromtimestamp()` em `src/core/logging.py`.

---

# Objetivo Final

Construir um ecossistema de engenharia de software que represente um sistema
profissional, aplicando boas práticas de arquitetura, qualidade de código e
escalabilidade, servindo como portfólio para oportunidades em empresas nacionais
e internacionais.

# Changelog

| Data | Versão | Descrição |
|------|---------|-----------|
| 20/07/2026 | v0.1 | Conclusão da primeira auditoria arquitetônica. |
| 04/08/2026 | v0.2 | Coleta oficial do Novo CAGED implementada e validada com dados reais. |
| 15/10/2026 | v0.3 | Integração do CEMPRE (IBGE) como segunda fonte de dados, isolada do CAGED. |
| 10/11/2026 | v0.4 | Integração da RFB (CNPJ da Receita Federal) como terceira fonte de dados, isolada do CAGED e do CEMPRE. |
| 11/11/2026 | v0.4.1 | Validação ponta a ponta das três fontes (CAGED, CEMPRE e RFB) com dados reais, incluindo a primeira carga da RFB. |
| 12/11/2026 | v0.4.2 | Correção do CAGED: declarações FOR/EXC sobrescreviam meses já carregados; recarga de 202605 e 202606 e testes do collector. |
| 16/11/2026 | v0.4.3 | Models separados por fonte (`src/database/models/`) e README atualizado. |
| 16/11/2026 | v0.4.4 | Avisos do Ruff zerados e lint obrigatório no CI. |
| 19/11/2026 | v1.0.0 | Configurações centralizadas no settings, CORS pelo `.env` e P0 concluído: primeira versão estável do servidor. |
| 19/11/2026 | v1.1.0 | Segurança: token de uso único nas rotas de escrita, validação de entrada, CORS fechado, SECURITY.md e AI_USAGE.md. |
| 19/11/2026 | v1.2.0 | Agente `/perguntar` com Gemini, ferramentas só de leitura, guardrails e conjunto de avaliação. |
| 24/11/2026 | v1.3.0 | CAGED 2020+ com MOV + FOR − EXC, IBGE real, `/caged/serie`, `stats/resumo` padronizado e agente com IBGE: servidor pronto para o front. |
| 30/11/2026 | v2.0.0 | Painel web, login por email com as rotas fechadas, histórico das automações, chat em texto puro e backup. Detalhe em [`CHANGELOG.md`](CHANGELOG.md). |
