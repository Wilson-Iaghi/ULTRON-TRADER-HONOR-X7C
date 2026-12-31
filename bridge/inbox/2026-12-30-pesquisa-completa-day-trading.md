# ULTRON — Pesquisa completa de Day Trading: plano de auditoria e tarefas

Data: 2026-12-30
Solicitante: Wilson
Coordenação: ChatGPT + Muse
Branch autorizada: feature/honor-dashboard-keyboard-fix

## 1. Objetivo

Pesquisar, auditar e propor recursos de Day Trading para o ULTRON: Skills, MCPs, APIs, sites, documentação, bibliotecas Python, indicadores, estratégias, backtesting, dados de mercado, gestão de risco e pesquisa acadêmica.

A pesquisa deve produzir evidências e protótipos isolados. Não incorporar automaticamente ferramentas externas ao app.

## 2. Guardrails obrigatórios

- Paper Trading exclusivo; nenhuma ordem real.
- Não adicionar nem solicitar chaves de negociação Binance.
- Usar somente endpoints/dados públicos de mercado quando possível.
- Monte Carlo permanece desativado: não executar, não usar resultados e não apagar módulo/arquivos.
- Não alterar limites de risco, valores de carteira, exposição, stop diário ou parâmetros do Sentinel/Risk Manager.
- Sentinel, Risk Manager e Veto Gate continuam soberanos e fail-closed.
- Nenhuma IA, MCP, indicador ou estratégia pode autorizar execução.
- Não alterar main/master, não fazer merge e não compilar APK nesta fase.
- Trabalhar apenas na branch autorizada, com commits pequenos e separados.
- Não copiar código de terceiros sem licença compatível; registrar licença e origem.
- Não tratar sinais, win rate ou resultados promocionais como prova de rentabilidade.

## 3. Referências iniciais identificadas

### Dados e MCP
- CCXT MCP: https://docs.ccxt.com/docs/mcp
  - Serviço hospedado documenta ferramentas de dados públicos sem credenciais e sem execução de trading.
  - Auditar rate limits, cache, latência, exchanges suportadas, privacidade e limitações.
- Binance Market Data Only: https://developers.binance.me/en/docs/products/spot/faqs/market_data_only
  - Endpoints REST/WebSocket públicos, sem API key, para dados de mercado.
- CCXT Manual: https://docs.ccxt.com/docs/manual
  - Auditar rate limits e limites específicos por exchange.

### TradingView
- Pine Script v6: https://www.tradingview.com/pine-script-docs/
- Repainting: https://www.tradingview.com/pine-script-docs/concepts/repainting/
- Bar states: https://www.tradingview.com/pine-script-docs/concepts/bar-states/
- Strategies: https://www.tradingview.com/pine-script-docs/concepts/strategies/
  - Atenção: dados intrabar, request.security(), pivôs, calc_on_every_tick e timeframes superiores podem gerar divergência histórico/tempo real.
  - Usar candle fechado como regra-base; documentar exceções.

### Backtesting e bibliotecas
- Freqtrade Backtesting: https://www.freqtrade.io/en/stable/backtesting/
- Freqtrade Lookahead Analysis: https://www.freqtrade.io/en/latest/lookahead-analysis/
- Freqtrade Strategy 101 / dry-run: https://www.freqtrade.io/en/latest/strategy-101/
- Freqtrade Protections: https://www.freqtrade.io/en/stable/plugins/
- TA-Lib Python: https://github.com/TA-Lib/ta-lib-python
- backtesting.py: https://github.com/kernc/backtesting.py
- vectorbt: https://vectorbt.dev/
- Pandas TA (auditar projeto, manutenção e licença antes de selecionar): https://github.com/ovuncdinc/Pandas-ta

### Custos e educação de risco
- Binance Spot fees: https://www.binance.com/pt-BR/fee/trading
- CVM Caderno 15 — Day Trade: https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/cadernos/caderno-cvm-15-day_trade.pdf
- CVM materiais sobre Day Trade: https://www.gov.br/cvm/pt-br/assuntos/noticias/2023/cvm-lanca-serie-de-videos-educacionais-sobre-day-trade

## 4. Achados técnicos iniciais

1. TradingView define repaint como diferenças entre cálculos históricos e em tempo real; alguns comportamentos são esperados, mas vazamento de futuro e sinais retroativos são inaceitáveis.
2. Freqtrade fornece lookahead-analysis, que compara resultados e mudanças de indicadores/sinais para detectar viés de futuro.
3. Freqtrade inclui taxas no backtest por padrão e recomenda forward/dry-run depois do backtest; os fills simulados ainda têm limitações.
4. CCXT alerta que exchanges impõem rate limits e que consultas agressivas podem resultar em restrição.
5. Binance publica endpoints somente de dados de mercado sem autenticação.
6. TA-Lib oferece uma biblioteca de indicadores de referência, mas compatibilidade de versão/arquitetura Android deve ser testada antes de adoção.
7. A CVM descreve day trade como atividade de alto risco; métricas históricas ou resultados de terceiros não garantem resultados futuros.

## 5. Tarefas para Muse

### Tarefa A — Inventário de Skills, MCPs e APIs
- Localizar Skills/MCPs para cripto, análise técnica, TradingView/Pine, dados de mercado, notícias, on-chain, derivativos, backtesting e risco.
- Classificar: oficial, comunidade, não oficial, experimental ou abandonado.
- Para cada item: URL, mantenedor, última atividade, licença, permissões, credenciais exigidas, endpoints, dados acessados, dependências, riscos e compatibilidade Android/Termux/Render.
- Diferenciar API oficial de endpoints privados/não documentados.
- Não instalar nem executar MCP externo antes da revisão de segurança.

### Tarefa B — Auditoria de MCPs candidatos
Prioridade inicial:
1. CCXT MCP hospedado/servidor oficial.
2. MCPs de indicadores cripto encontrados em repositórios públicos.
3. MCPs que anunciam integração TradingView.
4. MCPs de notícias e dados on-chain, se houver fontes verificáveis.

Para cada MCP, verificar código, licença, dependências, telemetria, coleta de dados, ferramentas read/write, execução de ordens, tratamento de segredos, SSRF, prompt injection e permissões excessivas.
Preferir somente leitura e dados públicos. Reprovar qualquer MCP que possa enviar ordens ou transferir fundos neste projeto.

### Tarefa C — Catálogo de indicadores
Criar matriz por família:
- Tendência: EMA/SMA, SuperTrend, ADX, Ichimoku.
- Momentum: RSI, MACD, Stochastic, ROC.
- Volatilidade: ATR, Bollinger, Keltner, Donchian.
- Volume: OBV, MFI, VWAP, Volume Profile/POC.
- Estrutura: swing highs/lows, BOS, CHoCH.
- Liquidez: sweep/reclaim, order blocks, FVG.
- Risco: ATR stop, trailing, position sizing, exposição/correlação.

Para cada indicador: fórmula, parâmetros, fonte, dependências, comportamento intrabar, repaint, warm-up, custo computacional, limitações, testes de paridade e licença.
Não selecionar por quantidade de indicadores ou popularidade.

### Tarefa D — Auditoria Pine Script/TradingView
- Selecionar scripts públicos somente para estudo.
- Registrar autor, licença, versão Pine, dependências, repaint, request.security(), lookahead, pivôs, offsets e uso de dados intrabar.
- Não copiar scripts protegidos nem redistribuir código.
- Traduzir somente conceitos com licença/permissão adequada e lógica reproduzível.
- Criar testes de paridade entre Pine (quando verificável) e Python.

### Tarefa E — Framework de backtest
Comparar Freqtrade, backtesting.py, vectorbt e motor atual do ULTRON.
Critérios:
- custo/taxa por lado, spread e slippage;
- execução no próximo candle versus fechamento;
- fills parciais e limites de liquidez;
- gaps e stop/target tocados no mesmo candle;
- funding apenas se houver estudo Futures separado;
- dados ausentes, duplicados, timezone e candles incompletos;
- walk-forward e holdout temporal;
- lookahead e recursive analysis;
- exportação de trades, equity curve e métricas.

Não substituir o motor atual antes de benchmark reproduzível e proposta aprovada.

### Tarefa F — Primeiro experimento de estratégia
Criar protótipo isolado, sem integração ao app:
- BTC/USDT Spot como ativo inicial;
- timeframe de sinal 15m, contexto 1h;
- EMA200 + SuperTrend + ADX + RSI como filtro + ATR para stop;
- candle fechado;
- sem OB, FVG, BOS/CHoCH, sweep, VWAP ou ML no primeiro teste;
- custos reais configuráveis, spread e slippage conservador;
- comparar baseline simples e estratégia candidata;
- walk-forward temporal e holdout intocado;
- relatório com número de operações, expectancy líquida, profit factor, drawdown, avgR, MAE/MFE, exposição, turnover, taxa de acerto, sequência de perdas e sensibilidade.

Não otimizar parâmetros repetidamente no holdout. Não declarar estratégia lucrativa com base em um único recorte.

### Tarefa G — Correlação e risco agregado
- Auditar como o ULTRON calcula exposição por símbolo, risco até stop e risco agregado.
- Propor medição de correlação móvel e agrupamento por fator de mercado.
- Não alterar limites existentes.
- Não implementar novos limites nem mudar configurações sem aprovação explícita de Wilson.
- Produzir apenas diagnóstico e proposta.

### Tarefa H — Integração Multi-IA consultiva
- Manter cinco slots: Muse, ChatGPT, Gemini, OpenRouter e Groq.
- Registrar status real por provedor, modelo, snapshot_id, símbolo, timeframe, candle fechado, timestamp, schema, timeout e erro.
- Provedores ausentes/timeout/JSON inválido devem resultar em AGUARDAR/ABSTENÇÃO.
- Pareceres não podem substituir sinal determinístico, Sentinel, Risk Manager ou Veto Gate.
- Nenhuma IA pode executar ordens.
- Não afirmar que um provedor está conectado sem chamada real bem-sucedida e evidência auditável.

## 6. Critérios de aceite

- Relatório de inventário com fontes e licenças.
- Matriz de riscos/permissões para cada MCP/Skill.
- Nenhum segredo ou API key incluído em commit/log.
- Testes unitários e integração documentados.
- Reprodutibilidade dos dados e parâmetros.
- Teste de repaint/lookahead sem falhas conhecidas.
- Backtest inclui custos e slippage.
- Holdout preservado.
- Resultado comparado a baseline.
- Nenhuma alteração de risco ou modo de operação.
- Paper Trading mantido.
- Monte Carlo permanece desligado.
- Nenhuma mudança em main/master ou APK nesta etapa.

## 7. Entregáveis

1. `docs/PESQUISA_COMPLETA_DAY_TRADING_2026-12-30.md`
2. `docs/MATRIZ_MCP_SKILLS_APIS.md`
3. `docs/MATRIZ_INDICADORES_REPAINT_LICENCAS.md`
4. `docs/PLANO_BACKTEST_BASELINE.md`
5. `docs/RELATORIO_SEGURANCA_MCP.md`
6. Protótipo de backtest isolado, se possível sem dependências invasivas.
7. Testes e evidências.
8. Relatório final em `bridge/outbox/2026-12-30-resposta-pesquisa-completa-day-trading.md`.

## 8. Proibições

- Não fazer merge.
- Não tocar main/master.
- Não compilar APK.
- Não enviar ordens reais.
- Não adicionar chaves Binance.
- Não ativar Monte Carlo.
- Não mudar limites de risco.
- Não incorporar estratégia nova ao motor operacional.
- Não instalar ou executar código de terceiros sem auditoria.

## 9. Ordem de execução

Primeiro inventário e auditoria de segurança; depois catálogo de indicadores e frameworks; em seguida protótipo de backtest; por último proposta de integração. Cada etapa deve ser commitada separadamente nesta branch e acompanhada de evidências.

**Status esperado inicial:** PESQUISA_EM_ANDAMENTO. Não marcar como concluído sem os entregáveis e testes.
