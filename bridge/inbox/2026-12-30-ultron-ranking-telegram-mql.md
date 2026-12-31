# ULTRON — Ranking Telegram MQL4/MQL5 para adaptação

Data: 2026-12-30. Wilson autorizou leitura no Telegram Web e download somente de fonte/documento. Nada executado. Sem .exe/.ex4/.ex5/.dll/.zip/.rar baixado nesta análise.

## Ranking
1. TrendFlowStrategy.mq5 — SuperTrend, RSI, EMA, ADX, VWAP, volume, SL/TP ATR, trailing ratchet. Adaptar arquitetura/saídas simplificando.
2. TOOP1_Swing_MT5.mq5 + preset .set — risco por %, EMA200, ATR stop/RR, sessão, spread, trailing, 1 operação. Limite perda diária vem desligado no padrão; no ULTRON deve vir ligado.
3. Breakout Lines + TP SL.txt — rompimento, SL ATR, TP1/2/3 por RR.
4. Indicator Order Block Holding Power.txt — OB com Kaplan-Meier, estado no fechamento.
5. Market Structure Break and Order Block v3.mq4 — BOS/CHoCH/OB, mas importa DLL de notificação; reimplementar limpo, sem DLL.
6. RK FractalLevelsLT.tpl — conceito fractal/RSI/ATR apenas.

Descartar: Mirage Trend Tracker (binária M1 martingale), R2 caixa-preta/gale, sinais binários, XML dígitos/Soros. Bot XML/XLM não localizado nos canais autorizados.

## Tarefa equipe
Criar módulo candidato: TrendFlow simplificado + risco TOOP1 + breakout RR + MarketState BOS/CHoCH/OB. Reimplementar conceitos, não copiar código sem licença. Backtest com custos, walk-forward, fora da amostra, repaint/lookahead proibidos. Paper trading, Sentinel/Risk soberanos, sem merge/master além da ponte sem autorização de Wilson. Relatório padrão ULTRON.
