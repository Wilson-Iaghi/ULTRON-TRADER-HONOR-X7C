# ULTRON Multiativos — desenho inicial

Data: 2026-12-31
Autor da ideia: Wilson Iaghi
Status: desenho, sem implementação, paper/análise apenas

## Objetivo
Versão/módulo separado do ULTRON cripto para analisar ações B3, FIIs, ETFs, commodities, dólar, índices e títulos, sem misturar carteira, risco ou motor com o robô Binance atual.

## Classes
- Ações B3: PETR4, VALE3, ITUB4, BBAS3, WEGE3 etc.
- FIIs: HGLG11, MXRF11, KNRI11, XPML11 etc.; yield, P/VP, vacância quando dado confiável.
- ETFs: BOVA11, IVVB11, SMAL11, HASH11.
- Commodities/índices: ouro, petróleo, soja, milho, Ibovespa, S&P500, dólar.
- Renda fixa/Tesouro: só acompanhamento de taxa/vencimento no início.

## Scanner
SuperTrend, RSI, EMA200, ADX, ATR, volume, distância da máxima/mínima, força relativa vs Ibovespa, liquidez mínima. FII soma yield/P/VP. Ação soma dividendos quando fonte confiável.

## Carteira simulada
Separada da cripto, saldo fictício em reais, risco por operação, teto por ativo/classe, correlação, perda diária, Sentinel/Risk fail-closed. Sem ordem real, sem chave de corretora.

## Dados
Começar público/atrasado e histórico para backtest. Tempo real só depois avaliar custo, licença e qualidade. Dado vencido veta.

## Fases
1. Desenho + lista inicial + fonte de dados.
2. Scanner leitura e dashboard.
3. Backtest walk-forward com custos/impostos aproximados.
4. Paper carteira simulada.
5. Central Multi-IA consultiva sobre MarketState multiativos.

## Regras
Não quebrar ULTRON 1.4.3, não misturar A/B cripto, não prometer retorno, não recomendar compra como certeza, relatório padrão ULTRON.
