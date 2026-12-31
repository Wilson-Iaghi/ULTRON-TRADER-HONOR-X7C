# ULTRON — Dossiê completo Telegram: indicadores, EAs, MQL4/MQL5 e estratégia

Data: 2026-12-30. Solicitante: Wilson Iaghi. Coordenação: Muse.
Método: Telegram Web conectado por Wilson via QR. Leitura autorizada. Download somente fonte/documento. Nada executado. Sem .exe/.ex4/.ex5/.dll/.zip/.rar baixado nesta análise. Código de terceiros NÃO redistribuído neste dossiê por licença não verificada; equipe deve reimplementar conceitos e pedir os arquivos originais a Wilson/Muse se precisar auditar linha a linha localmente.

## Canais/chats analisados
- DADOS E LINKS: arquivo pessoal/grupo. Itens: link ULTRON-TRADER-ANDROID 27/dez/2026; Indicator Automater MT4 & MT5 v14.2 Fix.zip 4,2MB 10/mar/2024 não baixado por zip; Freqtrade backtest/money management/otimização 19/fev/2024; Perceptrader AI v1.73_nodll.zip 1,1MB; R2 Combiner Free Pack.zip 19,7MB; EAs compilados dgtrader520.ex4, IA INTELIGENTTE TARGET GO.ex5, TraderEB Ultimate IA.ex5, FUTUREBOTPRO.rar, EA chat IA.rar, AI_TradingBot.exe alto risco; indicadores RSI/MACD+Stochastic/tendência H4 em M5-M1/ZigZag/pivot/força moeda/alerta vela. Money Manager não encontrado; Pine não encontrado; backtest só Perceptrader/Freqtrade. Alerta: histórico antigo contém credenciais salvas; Wilson deve apagar/trocar senhas, valores não reproduzidos.
- MT4 Indicator Free (@mt4indicatorfree): fonte principal. Adaptar: Risk Reward MT5, TOOP1 Swing, SuperTrend+RSI conceito, Market Structure BOS/CHoCH/liquidity, SAFA painel. Backtest: ICT liquidity sweep, OB/FVG/SMC, breakout-retest, pullback, momentum, volume profile/POC. Descartar martingale, scalping M1, PRO sem licença, promessa AI/Quantum.
- R2 Traders — Robôs e Indicadores (@R2Traders_Canal): binárias/Quotex, .ex4 caixa-preta, gale/winrate não auditado. Aproveitar só hipóteses: S/R fractal+volume, MA100/EMA, Bollinger/TMA sem repaint, filtro notícias, painel backtest. Descartar R2 Kombiner/TMA/One Minute sem licença/fonte, MHI/probabilístico, gale.
- Biblioteca MT4/MT5: recentes quase todos .rar, não baixados. Bot XML/XLM não localizado nos canais autorizados; XML busca geral era dígitos/Soros, descartado.

## Arquivos fonte baixados e hashes SHA-256
1. TOOP1_Swing_MT5.mq5, 46KB, 1351 linhas, sha256 3adf3f9bcbb9ea7a7621cfa9f387950a76b69b64331e9328c349bbd97409031c
2. TrendFlowStrategy.mq5, 40KB, 1045 linhas, sha256 7285310812ee7763f492f27e1bed94a595d26e0af1bedab82d26be78d6a471d8
3. Indicator_Order_Block_Holding_Power_for_TradingView.txt, 47KB, 802 linhas, sha256 9c46e55a3b36998ecc8fc6146ff04c4cd7f3351e0ecc2a706066523077194b0c
4. Breakout_Lines___TP_SL.txt, 18KB, 388 linhas, sha256 797fed6d6ad2a0d7b6f3fa8e63b8384eb04d997035c6dbac8b5536bec262fd32
5. Market_Structure_Break_and_Order_Block_v3.mq4, 158KB, 5298 linhas, sha256 ca8b9ff61f798224719ff2445bfdc65ece58c626cecef986c6066a1322ee183f
6. Mirage_Trend_Tracker.txt, 6,3KB, 107 linhas, sha256 8c92a616556de2f59315ace4d182c014096cf1748a0a214d2ccc2f0e7fa77823 — DESCARTAR martingale binária.
7. TOOP1_SWING_v2_0_Old_Default.set, 7,1KB, 93 linhas, sha256 25737512a0e908d682ad4e0953c72b41e0dbdb695b2a014ac73f9164bfab2ca9
8. RK_FractalLevelsLT.tpl, 33KB, 2035 linhas, sha256 ad15f569d2e594a0b1f4de95441a5f3a92e8ddf307fe4d62b896710948db6f36

## Análise por arquivo
### TrendFlowStrategy.mq5 — candidato nº1
EA MT5 convertido de Pine. Modos EMA cross 5/21, RSI21, SuperTrend 14/3.0, squeeze/VPVR; filtros ADX, VWAP sessão, volume/CMF/Weis; MACD manual; SL ATR, TP mult 1.25 sem trailing, trailing ratchet ATR sem TP quando ligado; broker min stop; recomputação SuperTrend/Weis/MACD. Adaptar simplificado: MarketState SuperTrend+EMA+RSI+ADX, saída ATR/trailing, volume só se dado confiável. Risco: all-in-one, tick, overfit, VWAP cripto 24/7 precisa sessão UTC definida.
### TOOP1_Swing_MT5.mq5 — risco/proteção
Cloud length56 confirm2 gap8; EMA200; auto lot risco1% padrão, min0.01 max1.0; ATR10 SL mult8.5 RR6.0; fixed SL/TP points; max1 trade; sessão 14:15-16:46 timezone2; spread/news opcionais desligados; trailing; daily loss 5% desligado padrão. VolumeForRisk usa OrderCalcProfit/tick value, fallback lote fixo se tick indisponível — no ULTRON fallback deve ser fail-closed, não lote fixo. RR6 e risco1% não adotar sem backtest; ULTRON A0,5% B2%, perda diária15% teto, mas revisar.
### Breakout Lines + TP SL.txt
Pine v6. SL ATR14x1.5 ou %, TP RR1/2/3, linhas entrada/SL/TP. Adaptar breakout-retest com fechamento, reteste, invalidação, parciais TP1/2/3 e BE após TP1 a testar.
### Order Block Holding Power.txt
Pine v6. OB com Kaplan-Meier survival, Greenwood, idade/risco, estado só bar close sem repaint declarado. Adaptar métrica probabilidade zona segurar; validar definição OB, mitigação, expiração, amostra mínima.
### Market Structure Break and Order Block v3.mq4
MQL4 grande, estrutura/SMC/OB/breaker/mitigation/buffers. Importa AdvancedNotificationsLib.dll e shell32.dll: não incorporar, reimplementar limpo sem DLL. Verificar repaint/lookahead/swing confirmation delay.
### RK FractalLevelsLT.tpl
Template parâmetros fractal, KC ATR10x2, RSI7/14 70/30. Conceito S/R fractal+volatilidade/RSI apenas.
### Mirage
HMA16+EMA50 binária M1 martingale. Descartar.

## Estratégia candidata ULTRON vNext
MarketState: SuperTrend ATR + EMA200/EMA5-21 + RSI21 + ADX + BOS/CHoCH swings fechados + liquidity zones + OB score Kaplan-Meier opcional.
Entradas candidatas separadas: A SuperTrend flip+EMA; B breakout-retest RR; C liquidity sweep+reclaim+CHoCH; D pullback EMA/zona. Não misturar tudo no primeiro backtest.
RiskManager: risco A0,5 B2, agregado A10 B20, max10 posições/carteira 1/símbolo, teto20% equity, SL ATR obrigatório, RR mínimo a definir por teste, perda diária15% bloqueio, spread/sessão/notícias, trailing ratchet após gatilho, fail-closed sem dado fresco/tick/risco calculável.
Backtest: custos spread/slippage/comissão, walk-forward, fora amostra, múltiplos ativos/TF, expectancy, PF, DD, MAE/MFE, sequência perdas, sensibilidade parâmetros, sem repaint/lookahead/candle aberto. Rejeitar overfit.
IAs: Central Multi-IA consultiva Muse/ChatGPT/Gemini/OpenRouter/Groq, Sentinel/Risk soberanos, Bridge MCP Honor/Xiaomi, dashboard parecer/veto/motivo/histórico.
Regras: paper trading, sem chave Binance/ordem real, Monte Carlo desativado, sem merge/master além ponte sem Wilson, relatório padrão, compilar APK só depois IA pronta/testada.
