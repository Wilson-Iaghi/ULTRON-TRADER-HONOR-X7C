# Relatório: ULTRON CONNECT V1 — Cliente Termux de leitura da inbox

## Resumo da implementação

Cliente somente leitura em Python (biblioteca padrão), testado fora do
celular antes de qualquer instalação. Comandos `list`, `read <arquivo>`
e `draft <arquivo> [--force]`. Índice local das tarefas consultadas em
`.ultron_connect_index.json`, sem credenciais. Rascunhos em
`outbox_drafts/`, sem publicação automática e sem sobrescrever sem
`--force`. Erros claros para inbox vazia, falha de rede, limite de
requisições (HTTP 403/429) e conteúdo inválido. Download restrito a
hosts do GitHub; nome de arquivo validado contra path traversal;
conteúdo da inbox tratado como texto não confiável, nunca executado.

## Arquivos criados

- `termux/ultron_connect_v1.py`
- `termux/test_ultron_connect_v1.py`
- `termux/ULTRON_CONNECT.md` (instalação e uso no HONOR X7c)

Nenhum módulo do robô trader, Bridge V3.1 ou banco SQLite foi tocado.

## Instalação e uso

Ver `termux/ULTRON_CONNECT.md`. Resumo: baixar os dois arquivos .py do
GitHub para `~/ultron`, rodar os testes e usar `list`/`read`/`draft`.

## Resultado real dos testes

Fora do celular, em 2026-12-29:

- `python3 -m unittest test_ultron_connect_v1 -v` → 7 testes, OK
  (listagem, inbox vazia, leitura+índice, falha de rede, limite de
  requisições, rascunho sem sobrescrever, nome/conteúdo inválido).
- Suíte completa do projeto: 25 testes, OK.
- Leitura real da inbox pública: `list` mostrou as 2 tarefas;
  `read` exibiu esta tarefa; `draft` criou o rascunho local.

## Limitações conhecidas

- API pública sem token tem limite de requisições por IP; o cliente
  avisa e pede para esperar, sem tentar contornar.
- Só lê `bridge/inbox/` do branch `master` deste repositório.
- Não publica respostas: rascunho é local, publicação é manual e
  aprovada pelo usuário.

## Publicação

Publicado com autorização explícita do usuário em 2026-12-29, no
commit que contém este relatório, junto dos 3 arquivos acima.
