# Diário: front, login e preparação para o Google Cloud

Registro do que foi feito, por quê e com qual verificação. Nada aqui foi commitado até
o Vitor pedir.

## 30/11/2026 — Levantamento e desenho

- Código lido por inteiro; banco local conferido (CAGED 1.502, CEMPRE 66, RFB 42,
  IBGE 66 linhas). Linha de base: 120 testes, Ruff limpo, mypy com 71 erros antigos.
- `REQUISITOS.md`, `DESENHO_FRONT.md` e `AGENTES_ORCA.md` criados.
- Decisões do Vitor: setor agora e bairro depois; lista de emails + Gmail SMTP; tudo
  fechado com login; Google Cloud só na faixa gratuita.
- 3 agentes criados no Orca em modo `plan`; parados até o `/login` do Vitor.
- Desenho aprovado. Plano em `superpowers/plans/2026-11-30-front-login-backup.md`.

### Decisões técnicas e motivos

| Decisão | Motivo |
| --- | --- |
| Painel em `/painel`, mesma origem da API | `/caged`, `/rfb` etc. já são rotas da API; mesma origem dispensa CORS com cookie |
| Banco guarda HMAC do email e do código, não o texto | Vazamento da tabela não entrega código nem lista de quem tentou entrar |
| Resposta igual para email autorizado ou não, envio em segundo plano | Nem o texto nem o tempo de resposta revelam quem está na lista |
| Lista de emails conferida a cada requisição | Tirar alguém da lista derruba a sessão aberta |
| Escritas do CAGED seguem só com `X-API-Token` | É mais forte que a sessão e mantém o fluxo do `SECURITY.md` |
| `SECRET_KEY` do `.env` reaproveitada | Já existia sem uso; não precisa de variável nova |
| TypeScript 6.0, não 7.0 | `typescript-eslint` ainda não aceita 7 |

## 30/11/2026 — Implementação

### Backend

- Login por código (`/auth/*`), sessão em cookie, cabeçalhos de segurança, Swagger e
  dados atrás do login. Migração `d1a7c4e9b3f6` testada nos dois sentidos no banco local.
- Scheduler: os quatro jobs viraram uma lista única (`src/scheduler/agenda.py`), usada
  também pela rota `/automacoes`. Cada execução é gravada em `execucoes_etl`; guarda só
  o tipo do erro, porque a mensagem pode conter credencial.
- Agente: `texto_humano` limpa JSON, markdown, chaves e colchetes no servidor. O limite
  de perguntas passou de por IP para por pessoa.
- `gerar_sessao`: sessão curta para o smoke test, só no servidor.
- Backup com lista fechada de tabelas; um teste quebra se surgir tabela não classificada.

### Front

- React 19, Vite 8, React Router 8, Recharts 3, TypeScript 6. Barras horizontais feitas
  em HTML (mais leves e legíveis no celular); Recharts só para séries, carregado depois
  dos números.
- Mudança em relação ao desenho: saldo positivo e negativo em **azul e vermelho** nos
  gráficos, não verde e vermelho, que se confundem no daltonismo. A paleta passou no
  validador. Verde e vermelho ficaram só no texto de variação, com seta e sinal.
- PIB mostrado em reais (a API publica em mil reais).

### Verificações

| O quê | Resultado |
| --- | --- |
| Smoke test com o banco real | 18 rotas, 0 com problema |
| Backup e restauração real | contagens iguais; banco temporário apagado |
| Números da tela contra SQL direto | iguais (saldo 12 meses, mês, setor J, população, PIB) |
| Login real no navegador | entrou com código mostrado no terminal (sem email enviado) |
| 360 px | nenhuma rolagem lateral nas 10 telas |
| Desktop claro e escuro | conferidos |
| Chat real com o Gemini | 1 pergunta, resposta em texto puro com fonte e período |
| Imagem Docker | construída e testada: painel 200, dados 401, HSTS, usuário sem root |
| JavaScript inicial | 86 KB comprimidos; gráficos 128 KB sob demanda |
| `vite dev` | proxy e conferência de origem funcionam |

Para testar a imagem, o Docker foi ligado e desligado em seguida. Os containers antigos
do Vitor religaram sozinhos nesse intervalo (política `unless-stopped`) e pararam junto
com ele. A imagem deles não foi substituída.

### Não verificado

- Envio real de email pelo Gmail (precisa da senha de app do Vitor).
- Envio do backup à nuvem e qualquer recurso do Google Cloud (sem autorização).
- Execução real de uma atualização pelo scheduler novo com as fontes externas.
- Celular físico: a conferência foi por emulação de tela.

## 30/11/2026 — Revisão independente e correções

Um revisor separado, só leitura, apontou 17 defeitos confirmados e 5 prováveis.

| Achado | Correção |
| --- | --- |
| Terceiro podia bloquear o login de outra pessoa | código preso ao navegador por cookie; limite por email **e** IP |
| Backup restaurado ficava sem as tabelas de login | estrutura vai, linhas não; a restauração confere |
| Resposta atrasada do chat aparecia para a próxima pessoa | conversa descartada ao sair |
| Trocar de tela permitia pergunta duplicada (paga) | estado do chat fora da tela |
| Rajada passava dos limites de pedido | trava no PostgreSQL |
| `texto_humano` perdia sinal de negativo e deixava JSON | reescrito, com casos de teste |
| Backup incompleto em silêncio; SSL ignorado | `--strict-names`; opções de SSL mantidas |
| Execução morta ficava "em execução" por até um mês | fechada quando o scheduler inicia |
| Erro de SQL levava email para o log; 422 devolvia o enviado | `hide_parameters`; 422 sem o valor |
| Isolamento de import pior que antes | imports dentro do job; rota protegida |
| "Total oficial" na RFB, que é calculado por nós | "total do município" |
| Fonte fora do ar parecia falta de dado na integrada | cartão some e a fonte diz "não carregou" |
| Tela seguia aberta após 8 h | volta ao login no vencimento |
| `?setor=` inválido, smoke em produção, email não ASCII, tempo do chat | corrigidos |
| `ENVIRONMENT` aberto por padrão | padrão `production` |

Aceitos por ora: atrás de proxy, o IP real depende de `FORWARDED_ALLOW_IPS` (no plano do
Google Cloud); proxy que troca o `Host` faz o login recusar (falha fechada); um backup
testado durante uma carga pode acusar diferença falsa (basta repetir).

Conferido de novo: 224 + 29 testes, smoke 18/18, backup restaurado e uma rajada de 12
pedidos simultâneos no PostgreSQL real, em que só 3 passaram, como manda o limite.

## 30/11/2026 — "Não está mandando o código por email"

- **Causa:** `.env` sem `AUTH_EMAILS` (lista vazia, todo pedido é "não autorizado") e sem
  `SMTP_USUARIO`/`SMTP_SENHA_APP`. A API estava certa em recusar, mas respondia "o
  código chega em instantes" e não dava pista a quem administra.
- **Correção:** lista vazia agora responde 503 dizendo o que falta; sem SMTP, a tela diz
  que o código está no terminal; em desenvolvimento, o terminal avisa quando o email
  está fora da lista (sem mostrar o email). Quatro testes novos (228 no total).
- **Continua valendo:** com a lista preenchida, email dentro e fora recebem a mesma
  resposta.
- **Pendente:** envio real pelo Gmail, que depende da senha de app do Vitor.

## 30/11/2026 — Login para qualquer email, comando único e hospedagem

- **Qualquer email** (pedido do Vitor): saiu a lista `AUTH_EMAILS`. O formato do email
  ficou mais rígido, porque `a,b@c.com` viraria dois destinatários. Teto de 300 códigos
  por dia, porque o Gmail bloqueia contas que enviam demais. `Date`, `Message-ID` e nome
  do remetente entraram para a mensagem não cair no spam do Outlook e da universidade.
- **"Seguros"** foi lido como: recusar caixas temporárias comuns. A lista não é completa.
- **`main.py`** sobe tudo e mostra o link; conferido ligando e encerrando de verdade, sem
  processo sobrando. A imagem Docker com o novo `gunicorn.conf.py` **não** foi testada.
- **Hospedagem:** recomendação Cloud Run + Neon; Render descartado por bloquear SMTP.
- 243 testes do backend e 29 do front.

- **Chave de exemplo:** a `SECRET_KEY` local era o texto `CHANGE_ME...`, público e com mais
  de 32 caracteres, então passava na conferência. Fora de desenvolvimento, agora o login
  responde 503 com ela (teste novo; 244 no total). Trocar a chave encerra as sessões.
- **Senha do banco:** uma senha com `@` quebrava a `DATABASE_URL`. Criado
  `src/scripts/trocar_senha_banco.py`: gera uma senha aleatória, troca no PostgreSQL e
  nos `.env` sem mostrar, e troca a `SECRET_KEY` de exemplo.

## 30/11/2026 — "O agente não respondeu"

- **Causa:** `GEMINI_API_KEY` do `.env` incompleta (12 caracteres); o Gemini respondeu
  400 "API key not valid". A do `.env.docker` é válida.
- **Correção no código:** chave recusada responde 503 e cota esgotada 429, com mensagem
  própria; o texto do provedor fica só no log. Quatro testes novos (259 no total).

## 30/11/2026 — Preparação do envio real de email

- `src/scripts/testar_email.py`: envia um email de teste e explica a falha (senha, rede ou
  destinatário). Quem executa é o Vitor: nenhum email foi enviado por esta sessão.
- `SMTP_SENHA_APP` aceita a senha colada com espaços, como o Google mostra.
- 265 testes do backend, com servidor de email falso. **Pendente:** senha de app e envio
  real para Gmail, Outlook e Univille.

## 30/11/2026 — Postgres local passou a exigir senha

- Autorizado pelo Vitor: em `pg_hba.conf`, as linhas `host` foram de `trust` para
  `scram-sha-256`. As linhas `local` (socket) continuam, e o teste de backup usa elas.
- Conferido: sem senha e com senha errada, recusado; com a do `.env`, entra; API saudável;
  backup e restauração funcionando.
- Volta atrás: copiar `pg_hba.conf.antes-scram-20261130` por cima e rodar
  `select pg_reload_conf()`.
- `configurar_email`: pergunta o Gmail e a senha de app (sem mostrar), testa o envio e só
  então grava nos `.env`. 269 testes.
- A colagem no terminal falhava sem pista: `configurar_email` passou a ler da área de
  transferência, limpar caracteres invisíveis e dizer quantos chegaram. 274 testes.
- **Email configurado pelo Vitor:** `smtp.gmail.com` aceitou o primeiro envio real e os
  dados foram gravados nos `.env` (fora do git). Pendente: confirmar a chegada em Gmail,
  Outlook e Univille e trocar a senha de app, que apareceu na conversa.
- `configurar_email --esperar`: reconhece sozinho a senha de app copiada no Google, testa,
  grava e limpa a área de transferência. 276 testes.
- 13:58: senha de app nova reconhecida pelo vigia, envio aceito pelo Gmail e gravada. Falta
  confirmar a entrega em Outlook e Univille e apagar as senhas antigas no Google.

## 30/11/2026 — Preparação da hospedagem

- Vitor pediu a hospedagem. Preparado: IP real no Cloud Run, aviso de privacidade,
  restauração no Neon por vigia da cópia, publicação e backup em scripts.
- Ensaio real da restauração num banco local vazio: contagens iguais; a segunda tentativa
  foi recusada. 290 testes.
- **Não executado:** `gcloud` (não instalado), Neon, publicação e envio do backup.
