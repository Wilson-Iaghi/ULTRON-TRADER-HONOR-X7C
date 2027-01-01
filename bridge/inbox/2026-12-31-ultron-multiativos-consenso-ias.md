# ULTRON Multiativos — consenso das IAs

Data: 2026-12-31
Ideia: Wilson Iaghi
Pareceres: Groq aprovação com correções; OpenRouter reprova escopo amplo, aprova direção modular; Gemini sem resposta por alta demanda 503.

## Consenso
- Separar do cripto, carteira paper em reais separada, Sentinel/Risk fail-closed.
- Não começar com todos ativos/indicadores. MVP: 1 classe primeiro, ações B3 líquidas ou ETFs, depois FIIs com filtro fundamental separado, depois commodities/dólar/índices.
- Scanner simples: SuperTrend + RSI + EMA200 + ATR/volume/liquidez. ADX só se provar valor em ablation.
- FII yield/P/VP fora do scanner técnico, camada fundamental pré-filtro, cuidado look-ahead.
- Dados atrasados só paper/backtest, nunca justificar real. Custos, emolumentos, spread, slippage e IR aproximados no paper.
- Fail-closed objetivo: perda diária, exposição por ativo/classe, dado vencido, liquidez mínima.

## Fases
1. Fonte dados + lista restrita B3/ETF + scanner leitura.
2. Backtest walk-forward custos + ablation indicador.
3. Paper carteira reais + Sentinel.
4. FIIs fundamental + técnico.
5. Commodities/dólar/índices/Tesouro acompanhamento.
6. Central Multi-IA consultiva.

## Cortar agora
Todos ativos de uma vez, ADX obrigatório, P/VP no scanner, tempo real pago, ordem real/corretora.

## Telegram 2026-12-31
Fontes: TraderEB Finance melhor B3; MT4 Indicator Free/Biblioteca só conceitos texto, descartar compilados/cracked/grid/martingale/sinais/binárias.
Estratégias: scanner rompimento regressão+ATR multi-símbolo fechamento; concordância multi-TF SuperTrend reteste; BOS/OB/FVG definição rígida; ORB 2R WIN/WDO líquidos 1 tentativa/dia; FIIs DY qualidade + P/VP filtro calibrar; risco ~1% tamanho pelo stop halt diário/semanal teto correlacionado; backtest R drawdown walk-forward custos/slippage B3.
