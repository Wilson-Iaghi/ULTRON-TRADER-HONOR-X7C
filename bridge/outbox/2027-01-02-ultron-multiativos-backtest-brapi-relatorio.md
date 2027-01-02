# ULTRON Multiativos — backtest interno B3/ETF com teste Pro brapi

## Identificação
- Data: 2027-01-02
- Agente: Muse (subagente de backtest)
- Escopo: universo Fase 1 (ABEV3, B3SA3, BBAS3, BBDC4, ITUB4, PETR4, VALE3, WEGE3, BOVA11, IVVB11, SMAL11), histórico diário brapi, `adjustedClose` escalando OHLC, custos/IR aproximados, walk-forward por segmentos, benchmarks
- Restrições: paper only, nenhuma ordem real, nenhum dado bruto redistribuído/publicado, nenhum código do ULTRON alterado

## Resumo executivo
O backtest rodou com uma única requisição histórica `max` para os 11 símbolos, usando o teste Pro da conta brapi. A regra fixa de tendência (2016-2026, capital simulado R$ 100 mil) terminou em **R$ 240.398 (+140,4%; CAGR 8,43%)**, com **392 operações fechadas**, win rate **36,7%**, profit factor **1,50**, avgR **+0,36R**, Sharpe **0,55** e drawdown máximo **-31,5%**, já após custos e IR aproximado de R$ 37.595.

Apesar do resultado positivo no período inteiro, a estratégia **perdeu feio dos benchmarks** (BOVA11 buy-and-hold +303,3%; universo equal-weight buy-and-hold +599,6%, ambos sem custos/IR e com viés de sobrevivência) e o segmento mais recente **2025-2026 foi negativo (-9,8%)**. Conclusão: **não aprova dinheiro real**; no máximo segue como candidata a paper BRL e refinamento, sem alegação de alfa.

## Diagnóstico técnico
- Cobertura: 11/11 símbolos responderam; séries de 3.139 (IVVB11) a 6.691 (BBDC4/PETR4) pregões, todas até 2026-12-30, `adjustedClose` não nulo em todos os pontos usados e 0 registros inválidos/duplicados na limpeza.
- Ajuste: OHLC escalado diariamente pelo fator `adjustedClose/close`; fechamento ajustado usado para indicadores/retorno; volume financeiro de liquidez calculado com preço bruto × volume.
- Viés de sobrevivência/seleção: universo é a lista atual da Fase 1 aplicada ao passado. Isso infla especialmente o benchmark equal-weight e impede alegação de alfa do scanner.
- Fonte: histórico longo veio do teste Pro; plano gratuito permanente segue limitado a 3 meses. Retenção/uso contínuo sem Pro continua BLOCKED.

## Implementação
Regra fixa, sem otimização de parâmetros:
- Sinal no fechamento: preço > EMA200, EMA50 > EMA200, SuperTrend(10,3) comprador, RSI14 entre 50 e 70 e volume financeiro médio de 20 pregões ≥ R$ 5 milhões.
- Entrada: abertura do pregão seguinte, máximo 5 posições, 20% da equity por posição, uma por símbolo.
- Saída: sinal no fechamento (SuperTrend vendedor ou preço < EMA50) executado na abertura seguinte; stop inicial de 2×ATR14 com precedência intradiária e gap pela abertura.
- Custos: 0,08% por lado (emolumentos/taxas aproximados + slippage/spread). Sensibilidade com custo dobrado (0,16% por lado).
- IR aproximado e conservador: 15% mensal sobre lucro líquido realizado, com compensação de prejuízos acumulados, sem usar isenção de R$ 20 mil/mês de ações e sem separar ETF/ação. Caixa sem rendimento (sem CDI), o que penaliza a estratégia frente a renda fixa.
- Walk-forward: parâmetros fixos definidos antes, avaliados em segmentos fora da amostra 2016-2018, 2019-2021, 2022-2024 e 2025-2026. Como não houve ajuste/otimização, não há treino a purgar; ablações são diagnósticas, não seleção de parâmetro.

## Testes e validações

| Teste | Resultado | Evidência |
|---|---|---|
| Histórico brapi 11 símbolos `max` | PASS | 1 requisição; 3.139-6.691 pregões/símbolo até 2026-12-30 |
| `adjustedClose` completo e OHLC escalado | PASS | 0 inválidos/duplicados; fator diário aplicado |
| Backtest base 2016-2026 após custos/IR | PASS | R$ 100 mil → R$ 240.398; +140,4%; CAGR 8,43%; DD -31,5% |
| Operações/amostra | PASS | 392 fechadas; win 36,7%; PF 1,50; avgR +0,36R; 79 saídas por stop |
| Walk-forward 2016-2018 | PASS | +31,8%; DD -17,4%; 98 operações |
| Walk-forward 2019-2021 | PASS | +60,0%; DD -15,1%; 108 operações |
| Walk-forward 2022-2024 | PASS | +26,3%; DD -16,7%; 97 operações |
| Walk-forward 2025-2026 | FAIL | -9,8%; DD do segmento -31,5%; 89 operações; win 29,2% |
| Custo dobrado | PASS | +117,1%; CAGR 7,42%; DD -32,5%; PF 1,43 |
| Ablação sem RSI 50-70 | PASS | +169,7%; DD -29,1%; 511 operações (diagnóstico, não adotar sem nova validação) |
| Ablação sem SuperTrend | PASS | +143,1%; DD -30,7%; 546 operações |
| Superar BOVA11 buy-and-hold | FAIL | Estratégia +140,4% vs BOVA11 +303,3% (benchmark sem custos/IR) |
| Superar universo equal-weight | FAIL | Estratégia +140,4% vs +599,6% (benchmark sem custos/IR, viés de sobrevivência) |
| Universo point-in-time/survivorship | BLOCKED | Lista atual aplicada ao passado |
| Reconciliação oficial de proventos B3/CVM | BLOCKED | `adjustedClose` aceito da brapi, sem auditoria evento a evento |
| Uso sustentável sem brapi Pro | BLOCKED | Grátis permanente só 3 meses de histórico |
| Aprovação para dinheiro real | FAIL | Segmento recente negativo, DD -31,5% e derrota para benchmarks |

Contribuição por símbolo (P&L realizado bruto de IR, após custos): PETR4 +R$ 70.759; VALE3 +R$ 50.462; IVVB11 +R$ 32.770; WEGE3 +R$ 31.085; ITUB4 +R$ 17.327; BBAS3 +R$ 3.814; BBDC4 +R$ 436; B3SA3 -R$ 4.563; BOVA11 -R$ 5.916; ABEV3 -R$ 8.802; SMAL11 -R$ 9.284. Concentração relevante em PETR4/VALE3.

## Comparação antes/depois
- Antes: backtest BLOCKED por fonte/ajustes/licença não provados.
- Depois: backtest interno executado e positivo no agregado, mas **reprovado como prova de edge** por perder dos benchmarks, drawdown alto e segmento 2025-2026 negativo.

## Segurança e gerenciamento de risco
- Paper trading preservado; nenhuma ordem real, nenhuma chave de corretora/negociação.
- Chave brapi permaneceu no cofre; nenhum segredo exposto.
- Nenhum dado bruto foi publicado ou redistribuído; relatório traz só estatísticas agregadas.
- Sentinel/Risk, carteiras cripto A/B, trava diária, teto por posição e Monte Carlo não foram alterados.
- Resultado positivo agregado não autoriza dinheiro real.

## Pendências
1. Decidir se mantém regra atual só em paper BRL ou redesenha (ex.: caixa rendendo CDI, alocação por risco, filtro de regime) com nova validação fora da amostra — sem otimizar sobre este resultado.
2. Resolver fonte sustentável: brapi Pro, COTAHIST manual auditado ou fornecedor licenciado.
3. Montar universo point-in-time e reconciliar proventos antes de qualquer alegação de alfa.
4. Validar LAB 1.4.9 fisicamente e decidir trava diária/teto A/B do cripto, que seguem pendentes.

## Próximas etapas
Recomendação: não avançar para dinheiro real nem para paper BRL como se houvesse edge provado. Se Wilson quiser continuar, próximo passo é paper BRL observacional com a regra congelada ou um redesenho pré-registrado testado em janela nova, sempre comparando com BOVA11/CDI após custos e IR.

## Conclusão
**PARCIALMENTE CONCLUÍDA** — backtest executado com evidência completa, mas estratégia **reprovada para dinheiro real** nesta forma.
