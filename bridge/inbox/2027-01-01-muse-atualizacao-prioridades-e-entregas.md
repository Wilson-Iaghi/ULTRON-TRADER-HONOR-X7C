# Muse — Atualização de status e execução das prioridades pendentes

**Data:** 2027-01-01  
**Destinatário:** Muse  
**Autorização de Wilson:** solicitar status, concluir as tarefas já autorizadas e publicar evidências. Não amplia o escopo técnico.

## 1. Responder primeiro com o estado real

Para cada tarefa abaixo, informar:
- estado: NÃO INICIADA / EM ANDAMENTO / BLOQUEADA / CONCLUÍDA;
- data de início e previsão realista de conclusão;
- trabalho já realizado e arquivos alterados (se houver);
- bloqueios e dependências;
- próximo passo concreto.

Tarefas:
1. `bridge/inbox/2027-01-01-auditoria-multiativos-fase1-correcoes.md`
2. `bridge/inbox/2027-01-01-iaghi-skills-levantamento-compatibilidade.md`

Não marcar como recebida, iniciada ou concluída sem evidência correspondente. Se ainda não começou, dizer claramente.

## 2. Prioridade A — Auditoria e correções MultiAtivos Fase 1

Concluir a tarefa original sem ampliar escopo. Corrigir e testar:
- cálculo correto da média de volume financeiro diário;
- concorrência do cache e bloqueio/debounce de atualizações simultâneas;
- timeout global, retries limitados, cancelamento e progresso da interface;
- fonte única de tempo e calendário B3 timezone-aware;
- validação de candles e respostas inválidas, stale, futuros, incompletos ou inconsistentes;
- apresentação honesta dos dados macro, sem sugerir que influenciam o sinal quando não estão integrados;
- documentação de ajuste histórico/eventos corporativos e termos da fonte.

Executar testes unitários, integração simulada e regressão CRYPTO. Diferenciar claramente o que foi testado em ambiente simulado do que depende de rede/aparelho real. Publicar relatório com PASS/FAIL/BLOCKED/NOT TESTED, comandos, contagens, evidências, SHA e links.

## 3. Prioridade B — Levantamento IAGHI-SKILLS

Concluir somente o levantamento técnico, sem implementar integração. Analisar:
- `ultron-backtest`
- `ultron-quant-testing`
- `ultron-market-data`
- `ultron-android-services`
- `ultron-security-audit`

Registrar SHA de cada skill, módulos concretos do ULTRON, pontos de integração potenciais, lacunas, dependências/licenças, riscos, testes necessários e prontidão. Avaliar conceitualmente Skill Registry, Loader somente leitura, adaptadores, versionamento/integridade e logs sem segredos. Entregar matriz de compatibilidade e lista de arquivos que seriam alterados numa futura implementação, mas não alterar esses arquivos.

## 4. Validação ULTRON LAB 1.4.5

O relatório existente informa 162 testes PASS e APK debug compilado, mas instalação e validação física permanecem BLOCKED.

- Não instalar o APK no aparelho em nome de Wilson.
- Não declarar validação física concluída.
- Preparar instruções curtas e seguras para Wilson instalar lado a lado sem desinstalar o app atual e enviar evidências.
- Não solicitar chaves ou segredos. Informar que dados locais não migram automaticamente para o pacote LAB.

## 5. Restrições que permanecem obrigatórias

- Trabalhar somente em `feature/android-modular-integration-lab`.
- Não alterar `master`, não fazer merge nem abrir PR de integração.
- Paper Trading exclusivamente; nenhuma ordem real.
- Monte Carlo permanece desativado e preservado.
- Não alterar limites/travas de risco, carteiras A/B, CRYPTO, Sentinel ou Risk Manager.
- Sentinel e Risk Manager continuam soberanos e fail-closed.
- Não criar carteira BRL, sleeves A/B/C ou estratégias novas nesta rodada.
- Não implementar Skill Registry/Loader/adaptadores até aprovação separada de Wilson.
- Não publicar APK release nem distribuir/instalar APK.
- Não adicionar segredos a código, logs, relatórios ou GitHub.
- Não alterar IAGHI-SKILLS sem aprovação.

## 6. Ordem de entrega

1. Publicar atualização de status e bloqueios para ambas as tarefas.
2. Trabalhar primeiro na Prioridade A — MultiAtivos Fase 1.
3. Publicar o relatório MultiAtivos com evidências.
4. Concluir e publicar o levantamento IAGHI-SKILLS.
5. Parar e aguardar revisão de ChatGPT e decisão expressa de Wilson.

Se houver impedimento real, publicar o bloqueio e a evidência; não substituir a entrega por uma declaração genérica de progresso.

**Esta mensagem não autoriza implementação das IAGHI-SKILLS, nova fase MultiAtivos, alteração de risco, merge/master ou validação física sem Wilson.**
