# ULTRON — Pesquisa direcionada para evolução do robô Day Trading

Data: 2026-12-30
Solicitante: Wilson
Coordenação: ChatGPT + Muse
Branch autorizada: feature/honor-dashboard-keyboard-fix
Status: PESQUISA_ULTRON_EM_ANDAMENTO

## 1. Objetivo
Pesquisar Skills, MCPs, APIs, TradingView/Pine Script, indicadores, estratégias, scanner multiativos, dados Binance, bibliotecas Python, backtesting, risco, Android/Termux e Multi-IA, sempre ligados a problemas concretos do ULTRON. Para cada achado, identificar problema, módulo afetado, evidência, licença, riscos e teste isolado.

## 2. Guardrails obrigatórios
- Paper Trading exclusivo; nenhuma ordem real em qualquer exchange.
- Não criar, pedir, armazenar ou usar chaves Binance de negociação.
- Somente dados públicos e permissões read-only.
- Monte Carlo permanece desativado: não executar, não usar resultados e não apagar arquivos/módulo.
- Não alterar limites de risco, capital, tamanho, stop diário, exposição, posições, taxas ou slippage operacional sem autorização expressa de Wilson.
- Sentinel, Risk Manager e Veto Gate permanecem soberanos e fail-closed.
- IA/MCP/indicador não autoriza nem executa operações.
- Não alterar main/master, não fazer merge e não compilar APK nesta fase.
- Trabalhar somente na branch autorizada, com commits pequenos e auditáveis.
- Não copiar/redistribuir código externo sem licença compatível.
- Não instalar ou executar MCP/Skill de terceiros antes da auditoria de segurança.
- Se limites documentados/codificados divergirem, apenas reportar e bloquear expansão; não reconciliar automaticamente.

## 3. Estado de código observado — validar novamente
Arquivos consultados: ultron/ai_coordinator.py, main.py, ultron/sentinel.py, ultron/risk_manager.py e ultron/engine.py.
Observações preliminares:
1. engine.py calcula EMA, RSI, MACD, ATR/ADX aproximados e filtros de volume/preço; ignora o candle mais recente com klines[:-1].
2. ATR observado usa high-low, não True Range completo com previous close. ADX é aproximação; verificar paridade com definição formal.
3. RSI observado usa média simples dos ganhos/perdas, não a suavização de Wilder usual. Medir diferenças e impacto nos sinais.
4. Risk Manager define MAX_RISK_FRACTION=0.02 e size_position default risk_fraction=0.005; engine inicializa self.risk=0.005. Não mudar valores.
5. Sentinel define DEFAULT_DAILY_LOSS_LIMIT=1.50 USDT simulados sobre capital inicial 50 USDT.
6. dashboard_snapshot reporta daily_loss_fraction=0.15. Há aparente divergência com Sentinel; auditar fluxo real sem alterar limites.
7. ai_coordinator.py suporta cinco slots consultivos; provedores adicionais são injetados por callable e ausência resulta em abstenção. Confirmar conectividade real no runtime.
8. Rastrear símbolo/timeframe/candle usado no snapshot IA; verificar símbolo fixo, snapshot stale ou vínculo incorreto ao scanner.
9. Não corrigir essas observações sem testes, plano e autorização de escopo.

## 4. Referências técnicas
Binance somente dados públicos:
- https://developers.binance.me/en/docs/products/spot/faqs/market_data_only
- https://developers.binance.info/en/docs/products/spot/rest-api
- https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md
- https://github.com/binance/binance-spot-api-docs/blob/master/web-socket-streams.md
CCXT MCP:
- https://docs.ccxt.com/docs/mcp
- https://docs.ccxt.com/docs/mcp-terms
- https://github.com/ccxt/ccxt/tree/master/mcp
TradingView/Pine:
- https://www.tradingview.com/pine-script-docs/
- https://www.tradingview.com/pine-script-docs/concepts/repainting/
- https://www.tradingview.com/pine-script-docs/concepts/bar-states/
- https://www.tradingview.com/pine-script-docs/concepts/strategies/
Backtesting e bibliotecas:
- https://www.freqtrade.io/en/stable/backtesting/
- https://www.freqtrade.io/en/latest/lookahead-analysis/
- https://www.freqtrade.io/en/stable/recursive-analysis/
- https://github.com/TA-Lib/ta-lib-python
- https://github.com/kernc/backtesting.py
- https://vectorbt.dev/
- https://docs.ccxt.com/docs/manual

## 5. Tarefas para Muse
### A — Diagnóstico de aderência ao ULTRON
- Mapear scanner, engine, indicadores, estratégias, carteiras A/B, Risk Manager, Sentinel, Veto Gate, dashboard, Multi-IA e Bridge.
- Registrar branch, commit e hashes dos arquivos auditados.
- Traçar fluxo: dados públicos → candles → indicadores → sinal → sizing → Sentinel → Veto Gate → Paper Portfolio → dashboard/diário.
- Identificar símbolo/timeframe/candle em cada decisão, duplicação, cache stale, timezone, candle incompleto e divergência de estado.
- Não alterar código durante inventário.

### B — Auditoria matemática dos indicadores atuais
- Comparar EMA, RSI, MACD, ATR, ADX, volume e filtros com fórmulas de referência.
- Avaliar RSI Wilder vs média simples; ATR True Range/Wilder vs high-low; ADX Wilder vs aproximação atual.
- Criar fixtures sintéticas, casos de borda e testes de paridade; medir quantos sinais mudariam.
- Documentar warm-up, NaN, divisão por zero, gaps, precisão e histórico insuficiente.
- Não trocar fórmulas/parâmetros no motor sem relatório e autorização.

### C — Indicadores candidatos
- Tendência: EMA200, EMA20/50, SuperTrend, ADX.
- Momentum: RSI, MACD, Stochastic, ROC.
- Volatilidade: ATR, Bollinger, Keltner, Donchian.
- Volume/liquidez: VWAP UTC para cripto 24/7, OBV, MFI, bookTicker, spread, depth, volume relativo.
- Estrutura: pivôs confirmados, BOS/CHoCH.
- Liquidez: sweep/reclaim, OB/FVG somente experimentais.
- Regime: tendência, range, alta volatilidade e baixa liquidez.
- Para cada candidato: fórmula, fonte, licença, parâmetros, timeframe, warm-up, repaint/lookahead, custo computacional, dependências, utilidade e teste de falsificação.

### D — MCPs, Skills, APIs e sites
- Pesquisar CCXT MCP oficial em modo hosted/public market data, Binance Market Data Only REST/WebSocket, MCPs de indicadores/screener, TradingView/Pine e integrações não oficiais, Freqtrade, dados de funding/open interest somente informativos e fontes de notícias/sentimento verificáveis.
- Para cada recurso: mantenedor, repositório, licença, atividade, permissões, credenciais, dados enviados, rate limits, telemetria, dependências, vulnerabilidades, prompt injection/SSRF e compatibilidade Android/Termux/Render.
- Separar API oficial, MCP oficial, projeto comunitário e endpoint não oficial.
- Não instalar/executar antes da aprovação da auditoria.

### E — Estratégias candidatas
Comparar separadamente: (1) TrendFlow Lite: EMA200 + SuperTrend + ADX + pullback EMA21 + RSI filtro + ATR stop; (2) breakout-retest com candle fechado, volume relativo e stop ATR; (3) mean reversion somente em regime lateral; (4) momentum/continuação com EMA e volume; (5) estrutura/liquidez após comprovar ausência de repaint.
Não combinar tudo. Não escolher por win rate isolado. Nenhuma hipótese vira estratégia operacional sem validação OOS.

### F — Backtest
- Comparar motor atual com Freqtrade, backtesting.py e vectorbt.
- Primeiro experimento isolado: BTC/USDT Spot, sinal 15m, contexto 1h, candle fechado, baseline atual versus uma candidata.
- Incluir taxas por lado, spread e slippage conservador; execução no próximo candle/preço disponível segundo regra explícita.
- Resolver stop e alvo tocados na mesma barra com regra conservadora.
- Walk-forward temporal, holdout intocado, teste lookahead e paridade incremental candle-a-candle.
- Métricas: número de trades, expectancy líquida, profit factor, drawdown, avgR, MAE/MFE, exposição, turnover, win rate, sequência de perdas e estabilidade por ativo/período.
- Não usar Monte Carlo. Não otimizar no holdout. Não declarar lucratividade por um backtest único.

### G — Risco e exposição multiativos
- Auditar correlação móvel, exposição por fator, risco até stop, liquidez e concentração.
- Verificar correlação entre até 10 posições; distinguir exposição nocional, margem e perda potencial no stop.
- Reportar divergência Sentinel/dashboard sem alterar valores.
- Não implementar novos limites sem aprovação de Wilson.

### H — Multi-IA e Bridge
- Confirmar conectividade real de Muse, ChatGPT, Gemini, OpenRouter e Groq.
- Registrar modelo, status, snapshot_id, símbolo, timeframe, candle fechado, timestamp, latência, erro e schema.
- Ausente, timeout, JSON inválido, dado stale ou snapshot incompatível = AGUARDAR/ABSTENÇÃO.
- Pareceres consultivos; nenhuma autoridade de execução.
- Auditar Bridge e validação física Xiaomi Redmi Note 14 e Honor X7C.
- Não incluir credenciais em arquivos, logs ou commits.

### I — Android/Termux/Render
- Medir memória, CPU, rede, dependências nativas e tempo de cálculo.
- Verificar compatibilidade Python/Kivy/Android e comportamento com rede instável, timeout e rate limit.
- Não adicionar dependências pesadas sem benchmark.
- Nenhuma compilação APK nesta fase.

## 6. Entregáveis
1. docs/ULTRON_DIAGNOSTICO_ARQUITETURA_TRADING.md
2. docs/ULTRON_AUDITORIA_INDICADORES_ATUAIS.md
3. docs/ULTRON_MATRIZ_INDICADORES_ESTRATEGIAS.md
4. docs/ULTRON_MATRIZ_MCP_SKILLS_APIS.md
5. docs/ULTRON_AUDITORIA_SEGURANCA_MCP.md
6. docs/ULTRON_PROTOCOLO_BACKTEST.md
7. docs/ULTRON_RISCO_CORRELACAO_E_DIVERGENCIAS.md
8. docs/ULTRON_PLANO_ANDROID_TERMUX.md
9. Testes automatizados e fixtures para cálculos atuais, sem alterar comportamento operacional.
10. bridge/outbox/2026-12-30-resposta-pesquisa-ultron.md

## 7. Critérios de aceite
- Cada recomendação ligada a problema real do ULTRON e módulo afetado.
- Fórmulas verificadas; testes candle-a-candle; repaint/lookahead auditados.
- Backtests incluem custos/slippage, holdout e baseline.
- Dados, parâmetros, versões e hashes registrados.
- MCPs com permissões/licenças auditadas; nenhum segredo exposto.
- Provedores Multi-IA só marcados conectados com evidência real.
- Nenhuma alteração de limites ou modo operacional.
- Paper Trading mantido; Monte Carlo desligado; main/master intacta; sem merge e sem APK.
- Resultados negativos também publicados.

## 8. Ordem de execução
1. Inventário e rastreamento do fluxo de decisão.
2. Auditoria matemática dos indicadores e divergências de risco (somente diagnóstico).
3. Pesquisa/auditoria de MCPs, Skills e APIs.
4. Matriz de estratégias e hipóteses falsificáveis.
5. Protocolo de backtest e baseline.
6. Testes isolados e relatório.
7. Plano de integração futura, sem integrar até autorização de Wilson.

Cada etapa deve ter commit separado nesta branch. Se algo não puder ser testado, marcar BLOCKED e explicar o motivo.
Não considerar concluído sem documentos, hashes, testes e evidências.