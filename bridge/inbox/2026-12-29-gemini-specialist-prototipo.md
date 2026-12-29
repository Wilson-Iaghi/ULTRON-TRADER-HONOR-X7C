# Tarefa: protótipo Gemini Specialist para sinais — ULTRON TRADER

Data: 2026-12-29
Prioridade: laboratório, após o handoff do Risk Manager
Responsáveis: Muse (implementação/testes), Gemini (especialista e auditor em papéis separados), ChatGPT (revisão)

## 1. Objetivo

Investigar e prototipar o Gemini como agente especialista que emite uma opinião estruturada sobre sinais de trading em PAPER TRADING. O Gemini pode recomendar CONFIRMAR, REJEITAR ou AGUARDAR, mas nunca executa ordens, nunca altera diretamente o estado do motor e nunca substitui o Master AI, Sentinel ou Risk Manager.

Esta tarefa é exclusivamente de laboratório. Não integrar no motor ativo, não instalar APK e não publicar código de produção.

## 2. Dependência e estado de Risk Manager

O relatório `bridge/outbox/2026-12-29-risk-manager-auditoria-gemini.md` informa que o módulo isolado passou 48 testes da suíte e recebeu parecer Gemini APROVADO (severidade baixa), mas o código ainda está somente local, sem validação no HONOR X7c e sem integração ao motor.

Antes de iniciar, Muse deve confirmar o estado real do código e testes do Risk Manager no ambiente local. Não presumir que o relatório equivale a revisão final do ChatGPT. Não integrar nem modificar o Risk Manager nesta tarefa. Se houver dependência técnica não resolvida, documentar e parar nessa parte; o protótipo Specialist pode usar uma interface simulada/contrato documentado.

## 3. Fluxo conceitual a avaliar

Scanner/dados públicos → análise local e Master AI → Gemini Specialist (opinião consultiva) → validação de schema e limites → Sentinel + Risk Manager (vetos obrigatórios) → decisão simulada.

Regras:
- Sentinel e Risk Manager têm veto final e obrigatório.
- Gemini Specialist não pode remover, contornar ou reverter veto.
- Gemini não envia ordens e não acessa APIs privadas nem credenciais de exchange.
- Gemini Specialist e Gemini Auditor são funções distintas; a auditoria independente não conta como segundo voto do especialista.
- Resposta ausente, timeout, erro, JSON inválido, schema inválido ou campos fora dos limites resultam em AGUARDAR/abstenção e nunca em aprovação automática.
- A resposta do modelo é entrada não confiável. Validar enumerações, tipos, limites numéricos, tamanho e campos permitidos.
- Não enviar dados pessoais, segredos, tokens, chaves, nem estado sensível desnecessário.
- Preservar paper-only por configuração e por código; não criar modo live.

## 4. Contrato de saída proposto

Criar e documentar um schema estrito com, no mínimo:
- decision: CONFIRMAR | REJEITAR | AGUARDAR
- confidence: número entre 0 e 1
- rationale: justificativa curta
- supporting_factors: lista limitada de fatores
- risks: lista limitada de riscos
- invalidation_conditions: condições que invalidariam a opinião
- data_quality: OK | INSUFFICIENT | INVALID
- model_id, timestamp e latency_ms preenchidos pelo wrapper, não confiados ao texto livre do modelo.

A opinião deve ser consultiva, não uma ordem nem uma previsão garantida. Não permitir que o modelo escolha quantity, leverage, stake, stop final ou parâmetros de risco. Esses valores pertencem ao Risk Manager/local engine.

## 5. Experimento e comparação

Usar apenas snapshots históricos/offline ou dados públicos e simulação. Comparar:
A) baseline sem Gemini Specialist;
B) mesma estratégia com Gemini Specialist habilitado como filtro consultivo.

Separar desenvolvimento e avaliação fora da amostra; evitar leakage. Reportar, no mínimo:
- número de sinais elegíveis, confirmados, rejeitados e aguardados;
- expectancy em R, profit factor, drawdown máximo, win rate;
- taxas/custos/slippage modelados;
- resultados por ativo e período;
- cobertura/abstenção do Gemini e latência;
- impacto dos vetos Sentinel/Risk e contagem de bloqueios;
- comparação com baseline, incluindo resultados negativos.

Não selecionar somente períodos favoráveis nem afirmar que Gemini melhora resultados sem evidência estatística suficiente. Se não houver dados suficientes, declarar inconclusivo.

## 6. Testes obrigatórios

- respostas válidas para os três estados;
- timeout, erro de rede, resposta vazia e JSON malformado;
- schema inválido, campos desconhecidos e tipos incorretos;
- confidence fora de [0,1], listas excessivas e texto excessivamente longo;
- resposta contraditória com data_quality INVALID/INSUFFICIENT;
- Gemini CONFIRMAR com Sentinel veto: decisão final bloqueada;
- Gemini CONFIRMAR com Risk Manager veto: decisão final bloqueada;
- falha de Sentinel ou Risk: fail-closed;
- chamadas concorrentes/estado compartilhado, sem race conditions;
- ausência de rede no conjunto de testes offline;
- confirmação de que nenhum caminho envia ordens ou altera o motor ativo.

Os testes devem ser automatizados, reproduzíveis e sem depender de chamada real ao Gemini. Chamadas reais, se feitas, devem ser separadas e identificadas no relatório; nunca registrar credenciais.

## 7. Auditoria independente Gemini

Se usar Gemini Auditor, mantê-lo separado do agente Specialist. O auditor deve revisar contrato, segurança, vieses, desenho experimental e resultados. Registrar modelo exato, se a chamada foi real ou mock, latência e limitações. Timeout/erro/saída inválida = auditoria inconclusiva. Não tratar aprovação do Gemini como prova; incluir revisão crítica do Muse e evidências dos testes.

## 8. Escopo e proibições

Permitido: protótipo isolado, schema, adaptador mock, testes, notebook/script offline e relatório.
Proibido: modificar `~/ultron/ultron_server.py`, `strategy_engine.py`, motor ativo, `main.py`, `ultron/engine.py`, Bridge V3/V3.1, ULTRON CONNECT, SQLite, backups, APK ou configurações de produção; não fazer merge/push para master de código; não instalar no HONOR X7c; não enviar ordens reais.

Usar branch de laboratório separada para qualquer código versionado. O arquivo desta tarefa na inbox é apenas comunicação e não autoriza alterações de produção.

## 9. Entregáveis e handoff

Criar:
- contrato/schema documentado;
- protótipo isolado e testes automatizados;
- relatório comparativo baseline vs Gemini, ou justificativa explícita se inconclusivo;
- parecer de auditoria Gemini separado;
- lista de arquivos criados/modificados, branch e commits exatos;
- comandos executados e resultados completos dos testes;
- limitações, riscos conhecidos e próximos passos.

Publicar relatório em:
`bridge/outbox/2026-12-29-gemini-specialist-prototipo.md`

No handoff, indicar claramente o que foi implementado, o que foi apenas simulado, evidências, resultados negativos e o que permanece pendente. Não integrar ao motor nem instalar no celular sem nova autorização específica do usuário.
