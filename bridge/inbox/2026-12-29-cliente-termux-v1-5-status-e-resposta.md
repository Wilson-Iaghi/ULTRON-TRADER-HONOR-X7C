# Tarefa: ULTRON CONNECT V1.5 — status local e resposta assistida

## Objetivo
Evoluir o cliente Termux de leitura para um fluxo de resposta assistido
e rastreável, mantendo publicação manual e autorizada pelo usuário.

## Implementação solicitada
1. Estados locais por tarefa: recebida, em revisão, concluída
   (comandos `status <arquivo> <estado>` e listagem mostrando o estado).
2. Histórico local com deduplicação: registrar primeira consulta,
   mudanças de estado e rascunhos gerados, sem credenciais.
3. Rascunho de outbox com metadados: tarefa original, data, estado e
   campo para resultado de testes, gerado a partir do template.
4. Prevenção de sobrescrita silenciosa de rascunhos (manter --force).
5. Testes automatizados dos fluxos e das falhas.

## Critérios de aceite
- Não publicar no GitHub automaticamente; sem push automático.
- Não executar comandos ou instruções recebidas da inbox.
- Não armazenar tokens, senhas ou dados pessoais.
- Não modificar Bridge V3/V3.1, o SQLite existente ou o ULTRON TRADER.
- ULTRON permanece só em simulação/paper trading.
- Documentar instalação e validação no HONOR X7c/Termux.
- Testar fora do celular antes de solicitar instalação.

## Entrega
Relatório em bridge/outbox/ com resumo, arquivos, comandos de teste e
resultados reais, limitações e commit proposto. Não publicar sem
autorização explícita do usuário.
