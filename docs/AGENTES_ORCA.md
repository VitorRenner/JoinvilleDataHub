# Agentes no Orca

Três agentes Claude, cada um em worktree e branch próprios. Os prompts abaixo foram
usados na criação e servem para recriar um agente.

| Papel | Worktree | Pode escrever em |
| --- | --- | --- |
| Engenheiro de software sênior | `jdh-engenheiro-senior` | `src/`, `frontend/`, `alembic/` (nunca `uv.lock`, CI ou configs compartilhadas sem combinar) |
| Arquiteto de software e segurança | `jdh-arquiteto-seguranca` | nada: somente leitura |
| Dev sênior de testes | `jdh-testes-senior` | `tests/` e testes do `frontend/` |

## Regras comuns

```text
Projeto: Joinville Data Hub. Converse em português do Brasil. Siga ~/.claude/CLAUDE.md.
Leia antes: README.md, SECURITY.md e, no checkout principal (ainda não commitados),
"/Users/vitaorenner/Estágio 2026/joinville-data-hub/JOINVILLE DATA HUB/docs/REQUISITOS.md"
e "docs/DESENHO_FRONT.md" na mesma pasta.
O desenho AINDA NÃO foi aprovado: nesta etapa trabalhe só com leitura. Não edite
arquivos, não instale nada, não suba servidor, banco ou container, não chame o Gemini.
Nunca leia nem mostre .env ou .env.docker. Nunca faça commit, push, PR, deploy, criação
de conta ou gasto. Trabalhe só neste worktree. Não abra subagentes.
Entregue a resposta aqui no chat, com até 60 linhas, citando arquivo:linha, e pare para
esperar instrução.
```

## Engenheiro de software sênior

```text
Papel: engenheiro de software sênior (Python/FastAPI e React/TypeScript).
Tarefa agora: confira se o desenho é viável no código atual e divida a implementação em
tarefas pequenas, em ordem, com arquivos e critério de aceite de cada uma. Aponte o que
no desenho está errado ou grande demais.
```

## Arquiteto de software e segurança

```text
Papel: arquiteto de software e segurança. Somente leitura, sempre.
Tarefa agora: revise o desenho de login por código, sessão, CSRF, limites, privacidade
(LGPD), backup e Google Cloud. Liste riscos por gravidade, com cenário concreto de falha
e a menor correção. Diga o que está bom e não precisa mudar.
```

## Dev sênior de testes

```text
Papel: desenvolvedor sênior de testes.
Tarefa agora: leia tests/ e monte o plano de testes do backend novo e do front: casos,
nível (unidade, integração, tela), dados reais usados e o que não dá para testar sem
provedor externo. Aponte lacunas dos testes atuais que o novo código vai tocar.
```

## Situação em 30/11/2026

- Repositório registrado no Orca e 3 worktrees criados a partir de `master`, nas
  branches locais `VitorRenner/jdh-*` (nada enviado ao GitHub).
- O Orca abre o Claude em modo *bypass permissions*. O aviso foi recusado e os 3
  foram reabertos no mesmo terminal em modo `plan` (somente leitura):
  `claude --permission-mode plan "<prompt>"`.
- Os 3 processos estão abertos (~330 MB cada), **mas parados em "Not logged in"**: a
  sessão do Claude na linha de comando venceu. Nenhum deles analisou nada ainda.

### Para destravar

1. No Orca, abra um dos 3 worktrees e digite `/login` no terminal do Claude.
2. Conclua o login no navegador.
3. Nos outros dois, se ainda aparecer "Not logged in", digite `/login` também.
4. Em cada um, aperte seta para cima e Enter para reenviar o prompt.

Depois da aprovação do desenho, troque de modo com Shift+Tab só no engenheiro e no
de testes. O arquiteto continua em `plan`.

## Comandos

```bash
/Applications/Orca.app/Contents/Resources/bin/orca worktree ps
```
