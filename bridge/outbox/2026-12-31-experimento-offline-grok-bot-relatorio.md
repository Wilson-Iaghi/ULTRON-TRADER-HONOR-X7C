# Experimento offline — ideias Grok Bot no ULTRON

## Identificação
- Data: 2026-12-31 (America/Fortaleza) | Agente: Muse (coordenação) | Tipo: experimento offline de pesquisa
- Código do experimento: `workspace/ultron-trader/experimento-grok-offline/` (fora do motor vivo; nenhuma branch do ULTRON alterada)
- Pré-registro: `PRE-REGISTRO.md`, gravado antes de baixar dados novos e antes de rodar variantes
- Paper trading apenas; dados públicos Binance; sem chave de negociação; sem ordem real; Monte Carlo desativado; Sentinel/Risk soberanos fail-closed; trava diária temporária de coleta 100% do saldo simulado e demais tetos preservados

## Resumo
Quatro variantes com o mesmo sinal base foram comparadas em walk-forward 60/40 sobre 30 dias de candles 5m congelados. **Nenhuma variante passou no critério pré-registrado.** Todas perderam na validação fora da amostra após custos. Nada entra no robô.

## Diagnóstico / desenho
- Universo: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, PEPEUSDT; 5m; 8.639 candles fechados por símbolo
- Período: 2026-12-02T02:35Z a 2027-01-01T02:25Z; split treino/validação no índice 5.183 (60/40); cada segmento recomeça 50+50 USDT
- Fonte: data-api.binance.vision, paginado, somente candles fechados; SHA-256 `4d4da22674e3871d2b5390aff5934554e9e29e358b0707caadb698a20d227d7e`; congelado em 2027-01-01T02:32:25Z
- Motor comum: indicators() score 6/6 em janela de 300 candles fechados (mesmo limit do scan vivo), Sentinel, size_position, risco A até 0,5% / B até 2% proporcional ao score, teto de valor 20%, tetos agregados, última porta open_position, até 10 posições/carteira
- Sem look-ahead: sinal no candle fechado, saída só em candle posterior, stop vence alvo no mesmo candle, gap abaixo do stop executa na abertura; taxas 0,1%/lado, slippage 0,05%/lado
- Variantes: (1) atual stop 1,5×ATR/alvo 2R; (2) filtro liquidez/qualidade volume ≥1,5× média20 e ATR/preço 0,05–1,5%; (3) advogado do diabo determinístico (veto RSI>65, ADX<25, separação EMA<0,1%, preço > média20+2ATR, volume >3× média20), sem LLM; (4) trailing por R/ATR (ativa em +1R, stop = máxima −1R, sem alvo fixo)
- Critério pré-registrado de aprovação para proposta: validação positiva nas duas carteiras, PF>1, ≥30 trades, drawdown não pior que atual +2 p.p. e melhora vs atual. Sem otimização olhando a validação.

## Implementação
Script de pesquisa importa módulos do motor em leitura e roda em memória (`ABPortfolios(path=None)`); sinais pré-computados uma vez e reutilizados nas variantes para entradas comparáveis. Candles normalizados para numérico antes de `indicators()`.

**Achado incidental (não corrigido aqui):** com klines crus da Binance (strings), `indicators()` levanta ValueError no ATR da Fase 1 e o chamador descarta o símbolo; o experimento normalizou os dados. Recomenda-se auditoria separada do caminho vivo/backtest_live para confirmar se o scan atual está gerando sinais.

## Testes
| Teste | Resultado | Evidência |
|---|---|---|
| Pré-registro antes dos dados/variantes | PASS | PRE-REGISTRO.md 2026-12-31 23:30 -03 |
| Download público e congelamento com hash | PASS | 8.639 candles/símbolo, SHA-256 acima |
| Gate das variantes 2/3 (unitário) | PASS | veto RSI e liberação conferidos |
| Execução das 4 variantes × treino/validação | PASS | resultados.json / run.log, 1.874 sinais buy |
| Critério de aprovação na validação | FAIL (todas) | tabela abaixo |
| Parecer OpenRouter gratuito | PASS | nvidia/nemotron-3.5-lightning:free, convergente com rejeição |
| Parecer Gemini | BLOCKED | HTTP 503, modelo sobrecarregado; nenhum parecer inventado |
| Validação física / dinheiro real | BLOCKED | fora de escopo; estratégia não validada |

## Resultados (carteira A; B idêntica em retorno pelo teto de valor, avgR B na validação: v1 −0,139, v2 −0,163, v3 −0,177, v4 −0,131)
| Variante | Segmento | Retorno | DD máx | Trades | Win | PF | avgR | PnL USDT | Taxas saída | Sharpe~ | Sortino~ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 Atual | treino | −17,16% | 17,68% | 353 | 30,9% | 0,546 | −0,361 | −8,579 | 3,181 | −12,20 | −9,25 |
| 1 Atual | validação | −13,00% | 14,03% | 249 | 31,7% | 0,384 | −0,426 | −6,499 | 2,296 | −13,61 | −7,33 |
| 2 Filtro liquidez | treino | −16,37% | 16,37% | 259 | 27,4% | 0,436 | −0,444 | −8,184 | 2,356 | −15,66 | −10,32 |
| 2 Filtro liquidez | validação | −11,99% | 12,58% | 195 | 28,7% | 0,326 | −0,480 | −5,997 | 1,814 | −15,06 | −7,29 |
| 3 Advogado do diabo | treino | −7,27% | 8,77% | 162 | 30,9% | 0,619 | −0,337 | −3,633 | 1,568 | −7,85 | −5,07 |
| 3 Advogado do diabo | validação | −7,45% | 7,56% | 109 | 27,5% | 0,314 | −0,495 | −3,727 | 1,048 | −11,79 | −5,64 |
| 4 Trailing R/ATR | treino | −21,72% | 21,98% | 405 | 25,4% | 0,374 | −0,410 | −10,861 | 3,565 | −16,91 | −12,19 |
| 4 Trailing R/ATR | validação | −14,38% | 15,58% | 295 | 24,7% | 0,322 | −0,406 | −7,190 | 2,727 | −13,39 | −7,78 |

Rejeições na validação: v2 volume abaixo de 1,5× = 374; v3 RSI>65 = 271, ADX<25 = 178, preço esticado = 29, spike = 14, EMA sem separação = 37; porta de risco sem caixa: v1 48, v2 10, v3 2, v4 44.

## Comparação antes/depois
Não há antes/depois no robô: nenhuma variante foi incorporada. Contra o atual na validação, filtro e advogado do diabo perderam menos em retorno absoluto apenas por operar menos; PF e avgR pioraram, ou seja, a qualidade média do trade não melhorou. Trailing piorou retorno, drawdown e número de trades.

## Segurança e risco
Sem chave, sem ordem real, sem alteração de motor/estratégia/risco/branch. Resultado negativo após custos reforça: dinheiro real fora de questão. Sharpe/Sortino anualizados de curva 5m são aproximações e só servem para comparação relativa.

## Pendências e próximas etapas
1. Rejeitar as quatro variantes como estão; não incorporar filtro, advogado do diabo nem trailing com esses parâmetros.
2. Auditar o achado incidental de klines em string × indicators() no caminho vivo.
3. Se Wilson quiser nova hipótese, pré-registrar de novo com janela maior e critério igual; não ajustar parâmetro olhando esta validação.
4. Repetir parecer Gemini quando o serviço normalizar.

## Conclusão classificada
**EXPERIMENTO CONCLUÍDO — TODAS AS VARIANTES REJEITADAS FORA DA AMOSTRA.** Estratégia segue não validada após custos; ULTRON permanece em paper trading e nada entra no robô sem nova hipótese pré-registrada, vitória fora da amostra e autorização de Wilson.
