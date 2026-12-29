# Tarefa — auditoria e evolução da Mesa de Agentes ULTRON

## Objetivo
Retomar a evolução do ULTRON TRADER com foco em comprovar, de forma reproduzível, se a Mesa de agentes de IA está realmente implementada e integrada. Não presumir que nomes, telas, classes ou módulos correspondam a agentes funcionais.

## Contexto conhecido
- O projeto deve permanecer exclusivamente em paper trading/simulação.
- O STATUS anterior registra backtests negativos: 15m = -0,107R e experimento 1h = -0,043R. Não ocultar nem reinterpretar esses resultados.
- Foi mencionado um dashboard/Mesa e uma PR #6 com build/testes aprovados, além de uma PR #7 de Monte Carlo ainda sem CI/APK validados. Verificar o estado atual diretamente no repositório; não assumir que esses estados continuam atuais.
- A equipe planejada contém Master AI e agentes especialistas: Predict, Trend, Volume, Momentum, Pattern, Levels, Volatility, Sentinel, Risk, Learning e Monte Carlo.

## Etapa 1 — auditoria do estado atual
1. Inspecionar código, testes, workflows, PRs e documentação relevantes.
2. Mapear para cada agente: arquivo/classe, entradas, método de análise, saída estruturada, integração com Master, testes existentes e limitações.
3. Separar claramente:
   - agente implementado e executável;
   - componente heurístico/regra simples com nome de IA;
   - interface visual sem lógica funcional;
   - planejado ou ausente.
4. Verificar se a Master realmente coleta votos/resultados e consolida uma decisão.
5. Verificar se Sentinel e Risk têm veto efetivo e testado, inclusive quando os demais agentes recomendam entrada.
6. Verificar se Monte Carlo recebe dados corretos, documenta premissas e não é tratado como previsão garantida.
7. Verificar se Learning AI aprende de dados de treino sem vazamento de dados futuros e se há separação treino/validação/teste. Não alegar aprendizado real se for apenas armazenamento de resultados.
8. Confirmar que os agentes usam dados coerentes, timestamps alinhados e tratamento de dados ausentes/atrasados.

## Etapa 2 — plano de evolução e testes
Preparar plano incremental, priorizado, com critérios de aceite. No mínimo, propor testes automatizados para:
- cada agente isoladamente, com entradas conhecidas e saída verificável;
- votação da Master, incluindo empate, ausência de voto e erro de agente;
- veto Sentinel/Risk, que deve impedir qualquer entrada simulada;
- limites de risco e trava diária;
- Monte Carlo com semente reproduzível e validação de distribuição;
- persistência/histórico das decisões, se aplicável;
- falhas de rede/dados e prevenção de decisões com dados inválidos.

## Etapa 3 — execução autorizada
- Pode executar auditoria, testes locais e preparar correções/patches em ambiente de desenvolvimento.
- Não publicar, fazer push ou mesclar código-fonte sem autorização específica posterior do usuário.
- Não modificar Bridge V3/V3.1, banco SQLite da ponte, ULTRON CONNECT ou arquivos de backup.
- Não instalar nem atualizar nada no HONOR X7c. Fornecer comandos apenas para revisão e execução manual posterior pelo usuário.
- Não adicionar chaves, tokens, segredos ou dados pessoais.
- Não ativar ordens reais, endpoints privados, API keys, execução automática de comandos ou qualquer modo com dinheiro real.
- Não alterar parâmetros para mascarar os backtests negativos.
- Não apagar arquivos, tarefas, histórico ou backups.

## Entregáveis
1. Relatório em `bridge/outbox/2026-12-29-auditoria-mesa-agentes.md`.
2. Matriz dos 12 componentes (Master + 11 agentes), com estado real e evidências.
3. Lista dos testes executados, comandos, resultados e ambiente (máquina do Muse ou HONOR X7c). Não misturar resultados.
4. Patches/correções preparados para revisão, sem push do código.
5. Plano da próxima etapa com escopo pequeno e critérios de aceite.
6. Atualização de `bridge/STATUS.md` somente se houver informação comprovada; manter claramente separados testes locais e validação no celular.

## Formato do relatório
Marcar cada item como APROVADO, PARCIAL, PENDENTE ou BLOQUEADO. Incluir commit/arquivos inspecionados e evidências. Se algo não puder ser verificado, dizer isso explicitamente.

## Critério de conclusão
A tarefa só estará concluída quando o relatório permitir identificar exatamente quais agentes funcionam, quais são apenas protótipos e qual é o menor próximo passo seguro. Nenhuma alegação de funcionamento baseada apenas em nomes de classes, telas ou intenção de projeto.
