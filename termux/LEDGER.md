# Ledger de tentativas — ULTRON TRADER

Regra (faixa A1): nenhuma variante entra sem registro prévio. Hipótese escrita
ANTES do resultado, janela de dados, resultado fora da amostra e decisão.
Número ruim se fala que é ruim. Sem dinheiro real, sem API, sem ordens.

| Data | Hipótese (antes) | Mudança | Janela/validação | Resultado OOS | Decisão |
|---|---|---|---|---|---|
| 2026-12-28 | Custo × frequência é o gargalo; barrar stop curto e medir direito reduz autoengano | Faixa A: veto custo/stop 3x, warmup 100, métricas+stress no backtest, proteções, kill switch, vetos registrados, polling alinhado | Backtest 15m + paper forward | BTC 15m, 3000 candles: DEPOIS expectancy -0,112R, PF 0,70, DD 8,8%; teste40% -0,061R; stress 2x -0,242R; breakeven de custo negativo (bruto também negativo nesta janela) | manter em simulação; não promover |
