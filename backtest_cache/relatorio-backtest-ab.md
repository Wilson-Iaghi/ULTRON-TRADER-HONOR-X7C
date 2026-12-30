# Backtest do motor vivo A/B — ULTRON (paper trading)

Símbolos: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, PEPEUSDT | 5m | fonte: binance_publica_5m | sha256: 703d427452dba9c3… | candles/símbolo: 999 | split treino/validação: 599
Mesma lógica do motor vivo (score 6/6, Sentinel, Risk, teto 20%, tetos A/B), taxas 0,1%/lado, slippage 0,05%/lado, gap pior no stop, sem look-ahead, saída só em candle posterior.

## treino
- A: retorno -4.31% equity 47.84 DDmax 4.42% trades 58 win 20.7% PF 0.213 avgR -0.634 PnL -2.1568 taxas saída 0.5672 Sharpe~-32.83 Sortino~-25.05
- B: retorno -4.31% equity 47.84 DDmax 4.42% trades 58 win 20.7% PF 0.213 avgR -0.19 PnL -2.1568 taxas saída 0.5672 Sharpe~-32.83 Sortino~-25.05

## validacao
- A: retorno -2.38% equity 48.81 DDmax 2.40% trades 46 win 30.4% PF 0.378 avgR -0.456 PnL -1.1887 taxas saída 0.4531 Sharpe~-19.46 Sortino~-13.26
- B: retorno -2.38% equity 48.81 DDmax 2.40% trades 46 win 30.4% PF 0.378 avgR -0.13 PnL -1.1887 taxas saída 0.4531 Sharpe~-19.46 Sortino~-13.26

## Conclusão honesta
A: validação NÃO positiva após custos (-2.38%, 46 trades) — estratégia não validada, dinheiro real fora de questão | B: validação NÃO positiva após custos (-2.38%, 46 trades) — estratégia não validada, dinheiro real fora de questão

Paper trading apenas. Monte Carlo desativado. Resultado passado não garante futuro.
