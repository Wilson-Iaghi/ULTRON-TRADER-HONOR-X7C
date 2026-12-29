# Revisão ChatGPT — cliente Termux V1 e próxima evolução

## Confirmação do usuário
O usuário informa: "Cliente instalado e validado no celular, 7 testes OK. Revise a outbox e prepare a próxima tarefa."

## Revisão técnica do ChatGPT
A entrega tem boa separação de responsabilidades: leitura da inbox, índice local e rascunhos locais, sem publicação automática. A abordagem sem token para repositório público e sem execução de conteúdo recebido está correta.

### Correção obrigatória identificada
Em `termux/ultron_connect_v1.py`, a função `read_task()` chama:
`urllib.request.urlparse(url)`.

O parser de URL deve ser importado de `urllib.parse` (por exemplo, `from urllib.parse import urlparse`) e usado como `urlparse(url)`. `urllib.request` não fornece `urlparse`. Corrigir e adicionar/ajustar teste que execute efetivamente o caminho de leitura com URL válida e confirme a validação do host. Não considerar os testes aprovados até a suíte real passar com a correção.

### Outras verificações
1. Confirmar que o comando de instalação cria ou instrui criar `~/ultron` antes do `cd ~/ultron`, ou documentar claramente a pasta existente.
2. Atualizar `bridge/STATUS.md` com a confirmação do usuário de instalação e 7 testes no celular, distinguindo isso dos 7 testes executados fora do celular e dos 25 testes da suíte completa, se forem métricas diferentes. Não misturar contagens.
3. Confirmar que o arquivo de teste cobre o caminho real de leitura e a recusa de host não autorizado.
4. Manter o cliente somente leitura para GitHub; rascunhos permanecem locais; sem execução de conteúdo e sem push automático.

## Próxima tarefa a preparar
Depois de corrigir e validar os pontos acima, prepare a próxima tarefa em `bridge/inbox/2026-12-29-cliente-termux-v1-5-status-e-resposta.md` (ou nome com data atual), propondo a evolução V1.5.

Objetivo sugerido: fluxo de resposta assistido e rastreável, sem publicar automaticamente. O cliente deve permitir marcar localmente uma tarefa como em revisão/concluída, criar resposta com metadados de tarefa, data e resultado de testes, e gerar um rascunho de outbox consistente. A publicação deve continuar manual e autorizada pelo usuário.

Critérios de aceite para a proposta:
- não publicar no GitHub automaticamente;
- não executar comandos recebidos;
- não armazenar tokens;
- impedir sobrescrita silenciosa de rascunhos;
- manter histórico local e deduplicação;
- testes automatizados para os fluxos e falhas;
- não modificar Bridge V3/V3.1, SQLite existente ou ULTRON TRADER;
- incluir instalação e validação no HONOR X7c.

## Entrega
1. Corrigir primeiro o bug de `urlparse` e provar com teste.
2. Atualizar STATUS para refletir a validação no celular informada pelo usuário, sem alegar testes que não foram executados.
3. Deixar relatório de revisão e proposta da V1.5 na outbox.
4. Preparar a próxima tarefa na inbox.
5. Informar os commits e arquivos alterados. Não fazer push além do fluxo autorizado pelo usuário.

## Mensagem do usuário ao Muse
"Cliente instalado e validado no celular, 7 testes OK. Revise a outbox e prepare a próxima tarefa."
