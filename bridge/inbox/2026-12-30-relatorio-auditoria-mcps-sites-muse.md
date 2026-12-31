# Relatório de pesquisa e tarefas — três MCPs para o ULTRON TRADER
**Data:** 30/12/2026  
**Destino:** Muse  
**Repositório:** `Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C`  
**Branch autorizada:** `feature/honor-dashboard-keyboard-fix`  
**Status:** pesquisa documental inicial; auditoria técnica ainda pendente.

## 1. Objetivo
Avaliar três servidores MCP que podem apoiar pesquisa, análise técnica e validação independente do ULTRON TRADER:

1. TraderSpy MCP
2. TradingView MCP oficial (e, separadamente, alternativas comunitárias)
3. Crypto Indicators MCP, da KukaPay

A entrega deve recomendar, para cada opção, uma das decisões: **APROVAR PARA TESTE ISOLADO**, **APROVAR COM RESTRIÇÕES** ou **REPROVAR**. Não integrar ao motor de negociação nesta fase.

## 2. Links para análise

### A. TraderSpy MCP
- Site e guia: https://traderspy.app/mcp
- Repositório: https://github.com/target1m/traderspy-mcp
- Endpoint publicado: https://mcp.traderspy.app/mcp
- README: https://github.com/target1m/traderspy-mcp/blob/master/README.md

**O que o projeto declara:** ferramentas de consulta read-only, dados públicos de mercado, indicadores técnicos, screener, sinais, posições/atividade de grandes participantes, funding/open interest e event-study/backtest. A documentação consultada descreve foco importante em mercados futuros/perpétuos e múltiplas exchanges.

**Tarefas de auditoria:**
- Fixar versão/tag e SHA exatos; revisar código, licença, dependências, histórico de releases e política de segurança.
- Mapear todas as ferramentas e schemas; confirmar que nenhuma permite ordens, transferências, saques, alteração de conta ou escrita.
- Verificar origem, cobertura, frequência, atraso, limites, quotas, disponibilidade e custos dos dados.
- Separar dados de Futures/perpétuos dos dados Spot. Não usar como substituto do feed público Spot da Binance.
- Validar funding, open interest e dados de posições como contexto informativo, não como prova de fluxo institucional ou previsão.
- Inspecionar autenticação OAuth/chaves, armazenamento de tokens, logs, telemetria e risco de prompt injection.
- Avaliar o event-study como pesquisa exploratória: não o tratar como backtest completo nem como evidência de rentabilidade.

### B. TradingView MCP oficial
- Documentação oficial: https://www.tradingview.com/mcp/docs/
- Endpoint oficial documentado: https://mcp.tradingview.com/mcp
- Termos de uso: https://www.tradingview.com/policies/
- Alternativa comunitária para comparação, não preferência: https://github.com/ranjan98/tradingview-mcp

**Ponto crítico dos termos:** a documentação oficial consultada informa restrições de uso pessoal, compartilhamento/redistribuição, coleta em massa/armazenamento, treinamento de IA e uso dos dados para trading automatizado ou decisões de trading. Também distingue ferramentas read-only de ferramentas de escrita. Portanto, **não presumir que o MCP oficial possa alimentar o ULTRON, seu scanner, seus agentes, backtests ou decisões automatizadas, mesmo em Paper Trading**. Antes de qualquer uso no projeto, verificar os termos completos e obter confirmação de que o caso de uso é permitido. Se não for permitido, limitar a análise à consulta manual pessoal ou descartar a integração.

**Tarefas de auditoria:**
- Priorizar o servidor oficial e listar ferramentas disponíveis, permissões e scopes OAuth.
- Classificar cada ferramenta como read-only ou write; bloquear/desabilitar todas as ferramentas write.
- Não chamar ferramentas de Paper Trading do TradingView, não criar conta, não enviar ordens simuladas e não alterar watchlists, alertas ou scripts.
- Verificar limitações de plano, chamadas por dia/minuto, cobertura de símbolos, histórico e atrasos dos dados.
- Confirmar por escrito se os termos permitem qualquer uso pretendido no ULTRON. Se houver proibição de automação, armazenamento, treinamento ou redistribuição, registrar **NÃO ELEGÍVEL PARA INTEGRAÇÃO AO ULTRON**.
- Avaliar o repositório comunitário separadamente: identificar endpoints não documentados, scraping, browser automation, cookies/sessões, dependências e riscos de violação de termos. Não usar credenciais ou sessão do usuário.
- Auditar scripts Pine apenas como referência de lógica: repaint, lookahead, uso de dados intrabar e chamadas multi-timeframe.

### C. Crypto Indicators MCP — KukaPay
- Repositório: https://github.com/kukapay/crypto-indicators-mcp
- README: https://github.com/kukapay/crypto-indicators-mcp/blob/main/README.md
- Licença declarada no projeto: MIT (confirmar no arquivo LICENSE e no commit fixado).
- Dependências e instalação: revisar package.json e lockfile; documentação indica Node.js 18+ e uso de CCXT.

**O que o projeto declara:** mais de 50 indicadores, estratégias com sinais -1/0/1 e fonte de dados padrão Binance, configurável para exchanges suportadas pelo CCXT.

**Tarefas de auditoria:**
- Fixar commit SHA; revisar integralmente index.js, diretórios indicators/strategies/utils, LICENSE, package.json e lockfile.
- Inventariar ferramentas, parâmetros, respostas, dependências e chamadas de rede.
- Confirmar se executa apenas consulta/cálculo ou se existe qualquer caminho de ordem/escrita. Bloquear qualquer caminho de execução.
- Verificar fórmulas, inicialização/warm-up, NaN, precisão, timezone, candles incompletos, candle em formação, lookahead e repaint.
- Comparar EMA, RSI, ATR/True Range, ADX, MACD, VWAP e demais indicadores usados pelo ULTRON contra implementações de referência e fixtures reproduzíveis.
- Identificar divergências entre fórmulas do MCP e do motor atual; não alterar o motor para “combinar” resultados sem análise.
- Avaliar consumo de memória/CPU, compatibilidade com Termux/Android 14 e impacto de instalar Node.js no ambiente.
- Considerar primeiro usar o código como benchmark offline e implementar localmente apenas fórmulas auditadas, em vez de adicionar dependência remota em runtime.

## 3. Testes comparativos obrigatórios
Preparar fixtures locais, determinísticas e sem conexão a contas:
- Mesmo ativo, exchange, intervalo, timezone e janela de candles.
- Comparar apenas candles fechados; documentar explicitamente o tratamento do candle mais recente.
- Comparar valores de indicadores com tolerâncias numéricas definidas.
- Testar histórico curto, gaps, volume zero, valores ausentes, NaN, alta volatilidade e mudanças de timeframe.
- Verificar ausência de lookahead/repaint e consistência após reiniciar o processo.
- Registrar latência, limites, erros, disponibilidade e comportamento fail-closed.
- Não usar resultados de MCP para treinar modelos nem para alterar estratégia, risco ou parâmetros nesta fase.

## 4. Critérios de segurança e arquitetura — obrigatórios
- ULTRON permanece **Paper Trading exclusivo**; nenhuma ordem real.
- Não criar, solicitar, armazenar ou usar chaves de negociação da Binance ou de outra exchange.
- Usar somente dados públicos e permissões read-only. Se a ferramenta exigir acesso a conta, rejeitar nesta fase.
- MCPs e respostas externas são fontes de dados não confiáveis: validar schema, tamanho, tipos, timestamp, símbolo e origem; sanitizar conteúdo e impedir prompt injection.
- MCP/IA/indicadores são consultivos. Não podem chamar executor, alterar posições, escolher tamanho de ordem ou contornar regras.
- Sentinel, Risk Manager e Veto Gate continuam soberanos e fail-closed.
- Não alterar capital, risco por operação, limite diário, exposição, sizing, stops, slippage, taxas ou limite de posições.
- Monte Carlo continua desativado: não executar, não consumir resultados e não apagar o módulo/arquivos.
- Não alterar main/master, não fazer merge e não compilar APK nesta fase.
- Trabalhar somente na branch `feature/honor-dashboard-keyboard-fix`, com commits pequenos, separados e auditáveis.
- Não colocar tokens, cookies, chaves, URLs com segredo ou dados privados em arquivos, commits, logs ou Bridge.
- Não instalar nem conectar qualquer MCP sem autorização expressa posterior do usuário.

## 5. Entregáveis solicitados ao Muse
Criar, após auditoria:
1. `docs/ULTRON_AUDITORIA_TRADERSPY_MCP.md`
2. `docs/ULTRON_AUDITORIA_TRADINGVIEW_MCP.md`
3. `docs/ULTRON_AUDITORIA_CRYPTO_INDICATORS_MCP.md`
4. `docs/ULTRON_COMPARATIVO_TRES_MCPS.md`
5. Fixtures e testes offline, sem modificar o motor de negociação.
6. `bridge/outbox/2026-12-30-parecer-tres-mcps-ultron.md`

Cada relatório deve conter:
- SHA/tag/versão auditada e data da consulta.
- Links e arquivos efetivamente inspecionados.
- Ferramentas e permissões encontradas.
- Licença, dependências, riscos e limitações.
- Testes realizados, comandos, resultados e evidências.
- Compatibilidade com Android/Termux e arquitetura atual.
- Decisão final: APROVAR PARA TESTE ISOLADO / APROVAR COM RESTRIÇÕES / REPROVAR.
- Itens não testados claramente marcados como PENDENTE ou BLOQUEADO; não declarar sucesso sem evidência.

## 6. Parecer preliminar do levantamento documental
- **TraderSpy:** merece auditoria prioritária como fonte auxiliar de contexto de Futures, derivativos e smart-money; não substitui o feed Spot.
- **TradingView oficial:** documentação e ferramentas são abrangentes, mas as restrições de termos podem impedir uso dentro de um bot/app e para decisões automatizadas. A elegibilidade legal/contratual deve ser resolvida antes de qualquer integração.
- **Crypto Indicators:** candidato interessante para benchmark matemático offline; a integração runtime não está aprovada.

Este parecer é preliminar e não equivale a auditoria de código, teste de segurança ou validação de desempenho.

## 7. Resposta esperada
Muse: confirme apenas quando tiver efetivamente lido esta tarefa. Depois entregue os relatórios e evidências na `bridge/outbox`. Não instale, conecte, autentique ou integre os MCPs. Aguarde autorização do usuário para qualquer etapa operacional posterior.
