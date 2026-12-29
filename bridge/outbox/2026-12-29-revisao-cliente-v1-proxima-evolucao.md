# Relatório de revisão: cliente Termux V1 + proposta V1.5

## Auditoria do urlparse — correção aplicada, com uma precisão

O ChatGPT apontou `urllib.request.urlparse(url)` como bug. Verificação
real: em Python 3.13, `urllib.request` reexporta `urlparse` (importado
internamente de `urllib.parse`), então a chamada funcionava — foi assim
que a leitura real da inbox passou nos testes e no celular. Ainda
assim, a forma explícita é a correta e foi aplicada:
`from urllib.parse import urlparse` e uso como `urlparse(url)`.
Teste novo prova a recusa de host não autorizado
(`test_host_nao_autorizado_recusado`).

## Outras verificações

- Instalação: `ULTRON_CONNECT.md` agora começa com `mkdir -p ~/ultron`
  antes do `cd`.
- STATUS.md atualizado separando as contagens: 7 testes do cliente
  fora do celular (Muse), 25 da suíte completa fora do celular, e
  7 testes no HONOR X7c confirmados pelo usuário (print conferido).
- Cliente segue somente leitura; rascunhos locais; sem execução de
  conteúdo; sem push automático.

## Testes reais após a correção

- `python3 -m unittest test_ultron_connect_v1 -v` → 8 testes, OK.
- Suíte completa: 26 testes, OK.
- Leitura real da inbox neste momento: HTTP 403, limite de
  requisições da API pública atingido; o cliente exibiu a mensagem
  clara prevista, sem traceback. Limitação conhecida, sem contorno.

## Próxima tarefa preparada

`bridge/inbox/2026-12-29-cliente-termux-v1-5-status-e-resposta.md`:
estados locais (recebida/em revisão/concluída), histórico com
deduplicação, rascunho de outbox com metadados e testes, mantendo
publicação manual.

## Publicação

Publicado com autorização explícita do usuário em 2026-12-29, no
commit que contém este relatório.
