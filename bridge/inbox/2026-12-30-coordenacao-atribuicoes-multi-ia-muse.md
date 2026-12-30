# ORDEM DE COORDENAÇÃO — DISTRIBUIÇÃO DE ATRIBUIÇÕES ENTRE AS IAs
**Projeto:** ULTRON TRADER — laboratório Android  
**Data:** 30/12/2026  
**Destino:** Muse / equipe de implementação  
**Branch autorizada:** `feature/android-modular-integration-lab`  
**Prioridade:** alta — coordenação, implementação verificável e entrega de APK  
**Modo obrigatório:** PAPER TRADING. Nenhuma ordem real.

## 1. Objetivo

Organizar o trabalho entre Muse, ChatGPT, Gemini, OpenRouter e os agentes internos do ULTRON para evitar tarefas duplicadas, respostas contraditórias e alterações sem validação. Cada área deve ter um responsável principal, entregáveis verificáveis e limites claros de autoridade.

Esta ordem consolida as tarefas já abertas de:
- integração Multi-IA online;
- carteiras A/B multiativos;
- Central de Logs e Aprendizado;
- correção e validação do scanner no HONOR X7c;
- compilação e teste do APK.

**Não criar apenas documentação ou telas demonstrativas.** Implementar o que for possível no código, testar, registrar limitações e entregar evidências. Não declarar funcionalidade pronta apenas porque existe uma classe, botão ou painel.

## 2. Distribuição de responsabilidades

| Responsável | Atribuição principal | Entregável obrigatório |
|---|---|---|
| **Muse — líder técnico e integrador** | Coordenar a execução, distribuir subtarefas, integrar módulos, resolver conflitos, manter compatibilidade Android e gerar APK. | Relatório consolidado, lista de commits/arquivos, testes e link/identificação do artefato APK. |
| **ChatGPT — arquitetura e auditoria técnica** | Definir contratos entre módulos, revisar segurança, critérios de aceitação, arquitetura A/B e qualidade dos testes. Não assumir que código está correto sem inspecioná-lo. | Parecer de auditoria com aprovado/reprovado por critério, riscos e correções necessárias. |
| **Gemini — auditor independente** | Revisar decisões técnicas, contratos JSON, tratamento de erros, segurança e resultados dos testes. Não implementar diretamente no motor nem autorizar operações. | Parecer estruturado com evidências, divergências, limitações e severidade. |
| **OpenRouter — segunda opinião independente** | Fornecer análise técnica complementar e contestar conclusões frágeis; comparar respostas com Gemini. | Resposta estruturada e rastreável. Se indisponível, registrar timeout/429/5xx e abster-se. |
| **Agente Scanner / Mercado** | Descobrir e classificar ativos Spot USDT elegíveis, obter candles válidos e dados de mercado atualizados. | Universo analisado, ativos elegíveis/excluídos, motivo, timestamp e erros por ativo. |
| **Agente de Sinais / Estratégia** | Gerar sinais reproduzíveis com indicadores, regime, score e motivo; não executar ordens. | Sinais por ativo e evidências de cálculo, sem inventar dados. |
| **Agente Sentinel** | Verificar integridade, frescor de candles, volatilidade anormal, gaps, spread/liquidez e condições de bloqueio. | Veto explícito, motivo e trilha de auditoria. |
| **Agente Risk Manager** | Calcular quantidade, stop, alvo, risco por posição e risco agregado; aplicar limites separados para A e B. | Cálculo auditável antes de cada entrada e decisão permitir/bloquear. |
| **Agente Portfolio / Execução simulada** | Manter carteiras A e B independentes, posições, caixa, taxas, slippage, PnL e persistência. | Livro de operações e reconciliação após reiniciar o app. |
| **Agente Logs / Aprendizado** | Registrar oportunidades selecionadas e ignoradas, operações, bloqueios, erros e métricas; analisar padrões e sugerir melhorias. | Central de Logs funcional, filtros, exportação CSV/JSON e relatório de aprendizagem. Não alterar estratégia automaticamente. |
| **Agente QA / Android** | Testar unitários, integração, build, layout e funcionamento no HONOR X7c. | Resultados reproduzíveis, logs sanitizados, evidência do APK e roteiro de teste no aparelho. |

## 3. Hierarquia de autoridade — sem sobreposição

1. **Sentinel e Risk Manager têm poder de veto.** Nenhuma IA de linguagem, consenso ou pontuação pode ignorar seus bloqueios.
2. **O motor de Paper Trading é o único responsável por atualizar as carteiras simuladas.** Gemini, OpenRouter e Muse não podem enviar ordens reais nem alterar diretamente saldo/posições.
3. **Gemini e OpenRouter são consultivos.** Não são votos independentes se usarem o mesmo modelo/provedor subjacente. Registrar modelo, provedor, latência e resultado.
4. **Muse integra e executa o plano técnico**, mas não pode remover controles de segurança para fazer os testes passarem.
5. **ChatGPT audita e recomenda**, não presume que uma tarefa foi concluída sem código, teste ou artefato.
6. Em timeout, erro, resposta inválida, divergência crítica ou dado de mercado vencido: **AGUARDAR/BLOQUEAR**. Nunca converter ausência de resposta em aprovação.
7. Não usar respostas de IA como código executável, comandos de terminal ou instruções de alteração automática.

## 4. Especificação mínima das carteiras A/B

Implementar como duas simulações separadas, com os mesmos sinais e dados de entrada, mas risco e resultados independentes:

- Capital inicial fictício: **50 USDT em A** e **50 USDT em B**.
- Carteira A: risco inicial de **0,5% por operação**.
- Carteira B: risco inicial de **2% por operação**.
- Máximo de **5 posições simultâneas por carteira**.
- Risco agregado aberto máximo: **10% do patrimônio por carteira**.
- Limite diário de perda: **15% do patrimônio no início do dia por carteira**.
- Seleção dinâmica de ativos Spot USDT elegíveis, por ranking de liquidez/volume e filtros de segurança.
- Sem duplicar entradas no mesmo candle; impedir posições duplicadas no mesmo ativo dentro de cada carteira.
- Considerar taxas, slippage, filtros reais de lote/notional do mercado e arredondamento de quantidade.
- Persistir caixa, posições, ordens simuladas, stops, alvos, equity, PnL e data do último reset diário.
- Registrar oportunidades ignoradas para reduzir viés de seleção.
- Monte Carlo permanece **desativado** até nova autorização.
- Não misturar saldos, risco, posições ou métricas entre A e B.

Se algum requisito não estiver implementado, marcar como **PENDENTE**, não simular sua existência.

## 5. Central de Logs e Aprendizado

A tela Android deve exibir dados reais persistidos, com filtros:
- Todos;
- Carteira A;
- Carteira B;
- Posições abertas;
- Operações encerradas;
- Bloqueios/erros;
- Oportunidades ignoradas.

Cada registro deve conter, quando aplicável: data/hora, ativo, carteira, timeframe, preço, sinal, score, regime, quantidade, stop, alvo, taxas, slippage, resultado líquido, motivo de entrada/saída e decisão Sentinel/Risk.

A área de aprendizado deve analisar desempenho por ativo, regime, faixa de score e horário, apontar padrões e sugerir experimentos. **Não treinar pesos de LLM nem mudar parâmetros/estratégia automaticamente.** Toda mudança deve ser proposta, testada em backtest/paper e aprovada separadamente.

Exportação CSV e JSON deve funcionar e nunca incluir chaves, tokens ou dados secretos.

## 6. Integração Multi-IA

- Chamar Gemini e OpenRouter em paralelo com timeout global e limites de taxa.
- Usar schema JSON versionado, validação estrita e campos de status separados da decisão do modelo.
- Registrar resposta individual, modelo, latência, erro, decisão e consenso.
- Tratar 429, 5xx, timeout, conteúdo vazio, finish_reason=length, JSON inválido e divergência.
- A chave deve ficar no armazenamento privado do app/ambiente local; nunca embutida no APK, repositório, logs ou relatórios.
- Informar claramente no painel: configurado, conectado, erro, indisponível ou não testado. **Não mostrar “conectado” sem chamada real validada.**
- A integração é consultiva; não concede autoridade de execução.

## 7. Scanner e validação Android

Investigar a falha de início do scanner no HONOR X7c. A interface deve apresentar erro técnico sanitizado e acionável, sem esconder a exceção. Validar:
- conectividade HTTPS e certificados;
- resposta e limites das APIs públicas;
- dados ausentes, inválidos ou candles incompletos;
- timeout/retry com limites;
- atualização do painel e recuperação após falha;
- consumo de memória/bateria e ciclo de vida Android.

O scanner deve informar com precisão quantos ativos foram descobertos, filtrados, analisados e rejeitados. Não afirmar que analisa “todas as moedas” se o código usa apenas TOP N.

## 8. Plano de execução e gates

**Fase 1 — Inventário:** Muse lista o estado real de cada módulo, arquivos, testes e pendências. Não começar por um APK baseado apenas em documentação.

**Fase 2 — Implementação modular:** concluir A/B, scanner multiativo, ledger/logs e integração Multi-IA em módulos separados. Preservar contratos e backups existentes.

**Fase 3 — Testes:** testes unitários e integração, incluindo falhas, reinício, persistência, cálculos de risco, duplicidade, limites diários, exportação e ausência de segredos.

**Fase 4 — Auditoria:** Gemini e OpenRouter revisam; ChatGPT verifica evidências e registra divergências. Corrigir falhas críticas antes do build final.

**Fase 5 — APK:** compilar a partir do SHA exato aprovado, anexar artefato e informar SHA, número do workflow, resultado dos testes e data de expiração do artefato.

**Fase 6 — HONOR X7c:** testar instalação, abertura, scanner, painel Multi-IA, carteiras A/B, logs, exportação, encerramento/reabertura e modo offline. Distinguir teste em emulador/CI de teste físico no aparelho.

## 9. Critérios de aceite

A entrega só pode ser marcada como concluída quando:
- os dois portfólios simulados são independentes e persistentes;
- Sentinel/Risk bloqueiam corretamente e seus motivos ficam registrados;
- scanner multiativo informa cobertura real e trata falhas;
- Central de Logs apresenta registros reais, filtros e exportações funcionais;
- Multi-IA demonstra chamadas reais validadas ou declara claramente indisponibilidade;
- testes automatizados passam e seus logs estão disponíveis;
- APK corresponde ao SHA testado;
- teste físico no HONOR X7c é identificado separadamente;
- nenhuma alteração foi feita na master, motor ativo, Bridge V3/V3.1 ou outros repositórios.

## 10. Restrições e proteção do projeto

- Trabalhar **somente** em `feature/android-modular-integration-lab`.
- Não fazer merge, release, publicação em produção ou instalação de versão de produção.
- Não modificar master, motor ativo, Bridge V3/V3.1, ULTRON CONNECT/SQLite bridge ou outros repositórios.
- Não apagar backups, histórico, logs ou dados de teste.
- Não inserir chaves/API tokens no GitHub, APK, screenshots ou relatórios.
- Não ativar ordens reais, Futures reais, API de trading ou uso de dinheiro.
- Não declarar resultado lucrativo ou prontidão para dinheiro real. Resultados negativos também devem ser apresentados.

## 11. Formato obrigatório de resposta do Muse

Criar `bridge/outbox/2026-12-30-relatorio-coordenacao-ias-execucao.md` contendo:

1. Status por módulo: CONCLUÍDO / PARCIAL / PENDENTE / BLOQUEADO.
2. Responsável que executou e revisou cada parte.
3. Arquivos criados/alterados e commits completos.
4. Testes executados, quantidade, resultado e logs.
5. Falhas encontradas e como foram corrigidas.
6. O que ainda não foi testado em dispositivo físico.
7. SHA exato do código usado no APK, workflow run e artifact.
8. Confirmação explícita de que master/motor ativo/bridges não foram alterados.
9. Riscos conhecidos e próximos passos.

**Não responder apenas “feito”.** Se uma tarefa não puder ser executada, explicar o bloqueio, a evidência e a próxima ação necessária.

---
**Mensagem final:** prioridade é coordenação clara e entrega verificável. Uma IA por responsabilidade principal, revisão independente e autoridade de segurança centralizada no Sentinel/Risk. O ULTRON continua exclusivamente em Paper Trading.
