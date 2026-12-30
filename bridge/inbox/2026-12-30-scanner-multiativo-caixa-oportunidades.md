# Requisito de produto — Scanner multiativo, operações simuladas e Caixa de Oportunidades
**Data:** 30/12/2026  
**Solicitante:** Wilson  
**Branch exclusiva:** `feature/android-modular-integration-lab`

## Correção de escopo
O usuário esclareceu que as funcionalidades desejadas ainda não estão presentes no ULTRON. Não se trata apenas de persistência: o produto precisa analisar os ativos negociáveis da Binance, identificar oportunidades em vários ativos e apresentar as melhores entradas numa área visível do dashboard para acompanhamento.

## Objetivo funcional
Evoluir o ULTRON de um scanner limitado com execução simulada concentrada em PEPE para uma plataforma multiativo de análise e Paper Trading Spot Binance, com uma **Caixa de Oportunidades** que apresente, de forma contínua e compreensível, os candidatos de entrada e o estado das operações simuladas.

## Requisitos obrigatórios

### 1. Universo de ativos Binance
- Descobrir dinamicamente os pares Spot negociáveis com cotação USDT via `exchangeInfo`; não manter apenas uma lista fixa nem limitar silenciosamente a análise aos 20 maiores.
- Aplicar filtros de elegibilidade e segurança: status TRADING, Spot permitido, liquidez/volume mínimo configurável, spread quando disponível, dados suficientes, exclusão de tokens alavancados e stablecoin/stablecoin quando aplicável.
- Exibir quantos pares foram descobertos, quantos passaram nos filtros, quantos foram analisados e motivos de exclusão.
- Projetar análise em lotes, cache e limites de chamadas para não exceder rate limits; lidar com falhas por símbolo sem interromper o ciclo inteiro.
- Não afirmar cobertura de “todas as moedas” quando houver filtros, falhas ou limites: mostrar cobertura real e timestamps.

### 2. Análise e seleção de entradas
- Analisar cada ativo elegível com a estratégia existente e indicadores documentados; avaliar se o timeframe atual de 5m e confirmação 1h serão mantidos, sem mudar os parâmetros de risco por conta própria.
- Gerar oportunidades classificadas por score/qualidade e explicar os fatores do sinal, tendência, volume, volatilidade, liquidez e riscos.
- Não transformar todo sinal COMPRA em operação. Exigir aprovação dos controles soberanos Sentinel + Risk Manager e veto fail-closed.
- Calcular preço de entrada simulado, stop, alvo, relação risco/retorno, quantidade, valor/notional, risco estimado, taxas e slippage, com precisão de lote/tick da Binance.
- Tratar dados insuficientes, spread alto, volatilidade anormal e ativos ilíquidos como bloqueios/abstenções.

### 3. Caixa de Oportunidades no dashboard
Criar painel dedicado, visível no dashboard principal, com atualização automática e estado claro. Cada oportunidade deve mostrar:
- símbolo/par e preço atual;
- direção/sinal e score;
- preço de entrada planejado e condição de ativação;
- stop-loss e take-profit;
- relação risco/retorno;
- quantidade simulada e valor da posição;
- risco estimado em USDT e percentual;
- taxas/slippage estimadas;
- justificativa resumida e alertas/bloqueios;
- horário da análise e idade dos dados;
- estado: OBSERVANDO, OPORTUNIDADE, ENTRADA SIMULADA ABERTA, BLOQUEADA, EXPIRADA ou ENCERRADA.

A caixa deve permitir acompanhar várias oportunidades simultaneamente, ordenar por qualidade/risco e abrir detalhes. Separar claramente oportunidade detectada de entrada efetivamente simulada. Não usar texto “entrada” como se a operação já tivesse ocorrido quando for apenas um preço planejado.

### 4. Paper Trading multiativo
- Implementar portfólio multiativo, permitindo posições simuladas em mais de um par ao mesmo tempo.
- Registrar abertura, alteração de stop (se suportada), fechamento, taxas, slippage, PNL realizado/não realizado e auditoria por símbolo/trade_id.
- Aplicar limites globais e por operação usando os controles de risco existentes. Propor limite configurável de posições simultâneas e exposição total; não inventar nem alterar os limites atuais sem apresentar proposta ao usuário.
- Evitar entradas duplicadas no mesmo sinal/candle e impedir duas posições conflitantes no mesmo símbolo.
- Reinicialização deve restaurar posições, caixa, histórico e estado das oportunidades.
- Continuar estritamente PAPER TRADING: sem API key da Binance, sem ordens reais, sem execução live.

### 5. Persistência e acompanhamento
- Persistir oportunidades e trades em armazenamento local íntegro e versionado; não salvar apenas o último snapshot em memória.
- Tela/aba de Operações: abertas, encerradas e histórico completo.
- Tela/aba de Scanner: universo, filtros, cobertura e ranking.
- Exportação do histórico paper em JSON/CSV sem chaves ou segredos.
- Indicar claramente última sincronização e falhas de persistência.

## Critérios de aceite
1. Demonstrar descoberta dinâmica de pares e relatório de cobertura.
2. Demonstrar análise de mais de 20 pares, em lotes, com controle de rate limits.
3. Mostrar várias oportunidades na Caixa de Oportunidades com campos acima e estados corretos.
4. Criar pelo menos dois trades simulados em símbolos diferentes num teste controlado e demonstrar saldo/exposição/PNL.
5. Reiniciar e comprovar recuperação das posições e do histórico.
6. Testar filtros, vetos Sentinel/Risk, duplicidade, precisão de filtros Binance, dados ausentes, rate limits e falhas de persistência.
7. Separar resultados de testes automatizados dos testes físicos em HONOR X7c e Xiaomi Redmi Note 14.
8. Publicar relatório, capturas e commit em `bridge/outbox`; não declarar funcionalidade concluída sem evidência.

## Restrições de projeto
- Somente branch `feature/android-modular-integration-lab`; não alterar master e não fazer merge.
- Não instalar APK sem autorização do usuário.
- Preservar PAPER TRADING ONLY e a ausência de ordens reais.
- Não ativar nem executar Monte Carlo; módulo deve permanecer preservado e desativado.
- Não reduzir controles de segurança nem ignorar Sentinel/Risk.
- Não alterar parâmetros de risco, timeframe-base ou estratégia sem documentar e pedir aprovação.
- Não apagar nem sobrescrever histórico/portfólio existente.
- Se arquitetura atual de `PaperPortfolio` for single-position, planejar migração compatível e com backup antes de migrar dados.

## Observação técnica inicial
A inspeção estática do código atual identificou em `ultron/engine.py`:
- `symbols_limit = 20`;
- análise de pares do ranking e inclusão de PEPE;
- estratégia `indicators` para gerar sinais do scanner;
- `_paper_pepe` e `_try_entry` operam apenas PEPEUSDT;
- `PaperPortfolio` armazena uma única `position` no schema atual.

Portanto, o pedido exige evolução real do universo, motor de execução paper e modelo de portfólio, não apenas ajustes visuais no dashboard.

## Entrega
Primeiro, entregar desenho técnico e plano de migração compatível; depois implementar em etapas pequenas com testes. Relatório em `bridge/outbox/2026-12-30-scanner-multiativo-caixa-oportunidades.md`. Aguardar revisão antes de qualquer merge ou distribuição de APK.
