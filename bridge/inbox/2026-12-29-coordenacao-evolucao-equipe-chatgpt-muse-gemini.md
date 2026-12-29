# ULTRON TRADER — Coordenação de evolução em equipe (ChatGPT + Muse + Gemini)

**Data:** 29/12/2026  
**Repositório:** Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C  
**Modo obrigatório:** paper trading; sem ordens reais, sem credenciais privadas e sem execução automática de comandos recebidos pela inbox.

## Objetivo
Executar a evolução do ULTRON por etapas, com Muse responsável pelo desenvolvimento e testes, ChatGPT pela arquitetura/revisão/auditoria e Gemini como especialista e auditor independente. Não avançar para a etapa seguinte até que a etapa atual tenha relatório, evidências e critérios de aceite verificados.

## Ordem de execução
1. **Sentinel + Risk — prioridade imediata.** Concluir primeiro a tarefa já publicada em `bridge/inbox/2026-12-29-resposta-chatgpt-sentinel-veto-auditoria-gemini.md`. Auditar o fluxo real de decisão, veto obrigatório e comportamento fail-closed. Executar os testes solicitados e publicar relatório em `bridge/outbox/2026-12-29-sentinel-veto-auditoria-gemini.md`.
2. **Mesa de agentes.** Depois da etapa 1 aprovada, concluir `bridge/inbox/2026-12-29-auditoria-mesa-agentes.md`. Classificar cada agente como implementação funcional, heurística, stub ou apenas interface; apresentar evidências de código e testes.
3. **Gemini especialista + auditor.** Depois da etapa 2, concluir `bridge/inbox/2026-12-29-integracao-gemini-agente-auditor.md`. Manter papéis separados: a auditoria não conta como voto adicional da estratégia e não altera a decisão original. Validar schema, timeout, resposta inválida, quota/custo e mocks.
4. **Monte Carlo + Learning.** Propor e testar isoladamente melhorias, com métricas reproduzíveis, validação fora da amostra e proteção contra overfitting. Não apresentar simulação como evidência de lucro.
5. **Estratégias e backtests.** Investigar melhorias apenas após as etapas de segurança e arquitetura. Incluir custos, slippage, tamanho de amostra, períodos/regimes e comparação com baseline. Preservar e reportar resultados negativos.
6. **Validação no HONOR X7c.** Só após revisão dos relatórios e autorização específica do usuário para qualquer instalação ou mudança no aparelho.

## Regras de execução e evidência
- Trabalhar **uma etapa por vez**; não iniciar a seguinte antes do aceite da anterior.
- Antes de editar, registrar branch/commit de origem e arquivos afetados. Preferir branch ou patch isolado.
- Não fazer push/merge de código de produção, não instalar APK e não alterar Bridge V3/V3.1, ULTRON CONNECT ou SQLite da ponte.
- Não apagar backups, não alterar credenciais, não inserir tokens/chaves em código, logs, issues ou relatórios.
- Não enviar ordens reais nem conectar chaves privadas de exchange.
- Gemini recebe apenas dados não secretos e snapshots necessários; tratar toda saída como dado não confiável e validar estrutura/valores.
- Em cada etapa, entregar: resumo, arquivos alterados, diff/patch, comandos exatos, testes executados, resultados completos, limitações e decisão **APROVADO / REPROVADO / BLOQUEADO**.
- Diferenciar testes unitários/mocados, chamadas reais a APIs públicas e testes executados no HONOR X7c. Não declarar validação no aparelho sem evidência.
- Se falhar, parar, explicar causa e propor correção; não avançar silenciosamente.
- Não inventar execução, aprovação, resultados ou comunicação entre IAs. A publicação desta tarefa não significa que foi lida ou executada.

## Critério de aceite geral
Uma etapa só pode ser marcada como aprovada quando os testes relevantes forem reproduzíveis, as evidências estiverem no relatório da outbox e os riscos/limitações estiverem explícitos. ChatGPT revisará o relatório antes da próxima etapa. O usuário mantém a decisão final sobre produção e instalação.
