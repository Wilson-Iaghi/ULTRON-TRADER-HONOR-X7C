# Padrão obrigatório de relatórios — ULTRON TRADER

- Data: 2026-12-30
- Versão: padrão v1
- Agente responsável: Muse (conta principal do Wilson), a pedido de Wilson

## Identificação

Padrão de relatórios técnicos do projeto ULTRON TRADER, válido para
todos os relatórios publicados em `bridge/outbox/`.

## Resumo executivo

Todo relatório deve ser Markdown UTF-8 em pt-BR, com título, data,
versão e agente responsável, nome de arquivo
`AAAA-MM-DD-nome-da-tarefa-relatorio.md` e a estrutura abaixo.

## Diagnóstico técnico

Relatórios anteriores variavam de formato e nem sempre diferenciavam
teste automatizado, teste em desktop e validação física em aparelho,
o que pode gerar conclusão mais forte do que a evidência permite.

## Implementação

Estrutura obrigatória de cada relatório:

1. Identificação
2. Resumo executivo
3. Diagnóstico técnico
4. Implementação
5. Testes e validações — tabela Teste | Resultado | Evidência, com
   PASS, FAIL ou BLOCKED; nenhum PASS sem execução; diferenciar
   automatizado, desktop e físico
6. Comparação antes/depois
7. Segurança e risco — confirmar paper trading, sem ordem real,
   risco preservado, Sentinel/Risk soberanos, Monte Carlo desativado
   e nenhum segredo exposto
8. Pendências
9. Próximas etapas — prioridade, responsável e critério de conclusão
10. Conclusão — classificada como CONCLUÍDA E VALIDADA, IMPLEMENTADA
    MAS NÃO VALIDADA, PARCIALMENTE CONCLUÍDA, BLOQUEADA ou
    NÃO INICIADA

Evidências a citar quando aplicável: commit, logs, testes, capturas,
aparelho e APK, arquivos alterados. Simulação nunca é apresentada
como teste real e teste automatizado nunca como validação física.

## Testes e validações

| Teste | Resultado | Evidência |
|---|---|---|
| Publicação deste padrão na ponte | PASS | Este arquivo em bridge/outbox na master, somente relatório |
| Validação física em aparelho | BLOCKED | Não aplicável a documento de padrão |

## Comparação antes/depois

Antes: formatos livres. Depois: estrutura única, evidência por teste
e conclusão classificada conforme a validação real.

## Segurança e risco

Paper trading exclusivo, nenhuma ordem real, parâmetros de risco
preservados, Sentinel/Risk soberanos, Monte Carlo desativado e
nenhum segredo neste documento.

## Pendências

Aplicar o padrão aos próximos relatórios; relatórios antigos não são
reescritos retroativamente sem pedido de Wilson.

## Próximas etapas

| Prioridade | Responsável | Critério |
|---|---|---|
| Alta | Muse | Próximo relatório já no padrão |
| Média | ChatGPT | Auditar conformidade na revisão |

## Conclusão

CONCLUÍDA E VALIDADA — padrão publicado na ponte.
