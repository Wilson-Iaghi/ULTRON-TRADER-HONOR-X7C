# ULTRON Multiativos — proposta técnica e protocolo de Paper Trading — relatório

## Identificação

- Data: 2026-12-31
- Agente responsável: Muse
- Autoridade final: Wilson Iaghi
- Repositório: `Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C`
- Branch: `feature/android-modular-integration-lab`
- Tarefa de origem: `bridge/inbox/2026-12-31-ultron-multiativos-proposta-tecnica-paper-trading.md`, commit `87e57dd2ef6a3999b9ed9a9bb03454837ce588c8`
- Documentos de entrada: desenho Multiativos, consenso das IAs com achados Telegram e alerta de conectores brapi/BCB/FRED, já publicados na ponte
- Versão do app de referência: ULTRON 1.4.3 lab, sem alteração nesta etapa
- Tipo: análise, planejamento e especificação
- Conclusão classificada: **IMPLEMENTADA, MAS NÃO VALIDADA** para o relatório técnico; implementação do Multiativos **NÃO INICIADA**

Confirmação de recebimento: tarefa lida integralmente. Este relatório responde aos entregáveis pedidos sem implementar código, sem alterar CRYPTO, carteiras A/B, limites, master, motor ativo ou Monte Carlo.

## Resumo executivo

Decisões registradas na tarefa: estilo **HYBRID**, universo arquitetural **ALL** com implantação faseada, prioridade **RETURN** entendida como retorno líquido robusto após custos e sem relaxar risco, seção Multiativos no dashboard/app atual e carteira simulada independente em BRL.

Recomendação técnica: não ativar todas as classes de uma vez. Sequência segura:

1. Fase 0: isolamento e segurança, sem sinal operacional.
2. Fase 1: scanner somente leitura de ações e ETFs B3 líquidos, com brapi como fonte inicial no Muse e desenho de cliente no aparelho com chave local, cache e veto por dado vencido.
3. Fase 2: backtest comparativo A Trend, B Factors e C Hybrid, walk-forward, custos B3 e tributação aproximada, ablation e teste final congelado.
4. Fase 3: paper paralelo A/B/C em sleeves BRL isolados, janela proposta de 60 dias úteis e referência de 100 operações por modelo quando viável; abaixo disso, INCONCLUSIVE.
5. Depois, e só com decisão de Wilson: FIIs com camada fundamental separada; commodities/índices/moedas distinguindo instrumento negociável de indicador; renda fixa/Tesouro como acompanhamento e depois simulação com curva/duration.

Conectores já testados no Muse, não no APK: brapi cotação PETR4/MXRF11/BOVA11; Banco Central SGS Selic/IPCA/PTAX sem chave; FRED DFF/WTI com chave no cofre. Isso prova acesso de pesquisa no Muse, não prova cliente Android, licença para redistribuição, histórico completo, tempo real nem qualidade para ordem real. Paper only.

## Diagnóstico técnico

### Estado atual relevante

- ULTRON cripto 1.4.3 lab: carteiras A/B paper, Central Multi-IA consultiva, indicadores Fase 1, Sentinel/Risk soberanos. Estratégia cripto segue sem evidência positiva após taxas nos registros anteriores; nada disso autoriza dinheiro real nem valida Multiativos.
- Multiativos hoje: desenho, consenso, achados Telegram e conectores de dados no Muse. Não há módulo Multiativos no app, carteira BRL, scanner B3, backtest B3 ou paper Multiativos executados.
- Divergência conhecida fora deste escopo: trava diária cripto na lab em coleta temporária de 100% contra regra original de 15%, aguardando decisão de Wilson. Este relatório não altera nem copia esse limite.

### Fronteira CRYPTO x MULTIATIVOS

```text
Dashboard ULTRON
├── CRYPTO existente
│   ├── Carteiras A/B USDT paper
│   ├── Scanner Binance público
│   ├── Indicadores Fase 1
│   └── Sentinel/Risk cripto
└── MULTIATIVOS proposto, isolado
    ├── Universo/instrumentos B3 e demais classes
    ├── Adaptadores brapi/BCB/FRED e fontes futuras auditadas
    ├── Scanner leitura e MarketState multiativos
    ├── Estratégias A/B/C concorrentes
    ├── Fundamentos por classe
    ├── Carteira/sleeves BRL paper independentes
    ├── Backtest/walk-forward e custos
    ├── Relatórios/auditoria
    └── Central Multi-IA somente consultiva
```

Regras de fronteira: nenhum saldo, posição, histórico, limite ou métrica compartilhado entre CRYPTO e MULTIATIVOS; nenhum sinal Multiativos altera CRYPTO; falha Multiativos não derruba CRYPTO; falha de dado/IA/provedor bloqueia novo sinal Multiativos; Multi-IA não executa, não altera risco e não contorna veto.

## Implementação

Nenhum código foi implementado nesta etapa. O desenho abaixo é proposta para revisão do ChatGPT/Gemini e decisão de Wilson.

### Módulos e interfaces propostos

| Módulo | Responsabilidade | Interface proposta | Não pode |
|---|---|---|---|
| `multiativos/universe` | Cadastro de instrumentos, classe, veículo negociável ou indicador, liquidez mínima, calendário | `list_instruments(classe, filtros)`, `get_instrument(symbol)` | Presumir que índice/FX spot é comprável |
| `multiativos/data` | Adaptadores brapi/BCB/FRED, cache, timestamp, atraso, qualidade | `fetch_quote(symbol)`, `fetch_history(symbol, timeframe)`, `fetch_macro(series)`, retorno com `source`, `as_of`, `delay`, `quality` | Esconder dado vencido ou misturar spot/futuro/ETF |
| `multiativos/scanner` | Ranking leitura, MarketState, motivo de veto | `scan(universe, strategy) -> signals[]` com score, componentes e vetos | Gerar ordem ou liberar entrada sozinho |
| `multiativos/strategies` | A Trend, B Factors, C Hybrid independentes | `evaluate(instrument, data, params) -> decision` | Compartilhar pesos não calibrados entre classes sem teste |
| `multiativos/fundamentals` | Fatores ações, FII, ETF, renda fixa por classe | `fundamental_snapshot(symbol, as_of)` sem look-ahead | Usar DY/P/VP como gatilho isolado |
| `multiativos/portfolio_brl` | Sleeves A/B/C, caixa, posições, proventos, custos, IR aproximado | `simulate_fill(signal, price, costs)`, `equity()`, `positions()` | Tocar carteiras A/B cripto |
| `multiativos/risk` | Controles próprios propostos, exposição, correlação, halt | `veto(signal, portfolio, market) -> allow/deny reasons` | Copiar limite cripto automaticamente |
| `multiativos/backtest` | Walk-forward, ablation, benchmarks, custos | `run(config congelada) -> metrics + trades + audit` | Abrir teste final antes de congelar critérios |
| `multiativos/reporting` | Relatório padrão Wilson, logs de veto, versões | `render_report(run_id)` | Marcar PASS sem evidência |
| `multiativos/ai_advisory` | Parecer consultivo Gemini/OpenRouter/Groq/ChatGPT via ponte | `advise(market_state) -> opinion`, `execution_authority=false` | Executar, alterar risco ou aprovar fase |

Contrato mínimo de dado: símbolo, classe, instrumento, fonte, timestamp da fonte, timezone, atraso estimado, preço, volume, moeda, ajuste por evento corporativo quando aplicável, campos ausentes e `quality` em `ok`, `stale`, `missing`, `invalid` ou `license_blocked`. Qualquer qualidade diferente de `ok` bloqueia novo sinal.

Contrato mínimo de sinal: estratégia A/B/C, símbolo, direção simulada, timeframe, candle fechado usado, score e componentes, preço de referência, stop/alvo propostos quando aplicável, tamanho proposto pelo risco, custos estimados, vetos e versão de parâmetros/dados.

### Matriz classe x estratégia x fonte x timeframe x custos

| Classe | Estratégia inicial | Fonte inicial / futura | Timeframe proposto | Custos e ajustes a modelar |
|---|---|---|---|---|
| Ações B3 líquidas | A Trend e C Hybrid primeiro; B Factors quando fundamentos históricos confiáveis | brapi cotação testada; histórico/dividendos/fundamentos a validar; B3/CVM para eventos e fundamentos após licença | Diário para swing; semanal para fatores; intraday só depois | Spread, slippage, emolumentos/taxas B3, corretagem simulada configurável, proventos, eventos corporativos, IR aproximado swing/day separados |
| ETFs B3 | A Trend/momentum; C com custo/tracking | brapi cotação testada BOVA11; composição/tracking a validar | Diário/semanal | Spread, slippage, taxas B3, custo do fundo quando aplicável, tracking difference, IR aproximado |
| FIIs | C Hybrid com fundamental separado; A só confirmação | brapi cotação testada MXRF11; CVM/FII informes, DY/P/VP/vacância/alavancagem a validar sem look-ahead | Diário para preço; mensal para fundamental/rebalanceamento | Spread, slippage, taxas, proventos isentos ou não conforme regra vigente a confirmar, IR venda de cota, emissão/diluição |
| Commodities | A momentum por veículo definido; term structure só com futuros adequados | FRED WTI/Brent como macro/indicador; ETF/futuro B3 a definir instrumento e fonte | Diário | Diferenciar spot, futuro e ETF; rolagem, margem simulada se futuro, spread, slippage, câmbio |
| Índices/moedas | Acompanhamento/regime; sinal só via veículo negociável definido | BCB PTAX, FRED macro; Ibovespa/S&P como indicador até fonte/licença | Diário | Não simular compra direta de índice/FX sem instrumento; custo do veículo escolhido |
| Renda fixa/Tesouro | Acompanhamento primeiro; depois carry/duration | BCB Selic/IPCA/CDI; Tesouro Transparente e ANBIMA após termos | Diário para curva; mensal para inflação | Marcação a mercado, duration, vencimento, spread, IR regressivo aproximado, custódia quando aplicável |

Parâmetros ainda não decididos, explicitamente: universo inicial exato, liquidez mínima, saldo BRL inicial, risco por operação Multiativos, teto por ativo/classe, perda diária/semanal, pesos de score, limiares RSI/SuperTrend/EMA, regra de stop/alvo por classe, custo de corretagem simulado, tratamento fiscal detalhado e fonte histórica definitiva.

### Fontes, licenças e atraso

| Fonte | Estado verificado | Uso proposto | Limitação/risco |
|---|---|---|---|
| brapi | Conector Muse testado em 2026-12-31: PETR4 R$ 41,80, MXRF11 R$ 8,85, BOVA11 R$ 165,75, fechamento 30/12/2026 | Cotação B3/FII/ETF e pesquisa de histórico/dividendos/fundamentos | Plano gratuito pode limitar tickers/recursos; histórico, dividendos e fundamentos não testados no helper; atraso e licença de redistribuição no APK a confirmar nos termos; chave no aparelho, nunca no GitHub |
| Banco Central SGS | API pública sem chave testada: Selic meta 13,75% a.a., IPCA nov/2026 0,36%, PTAX 31/12/2026 R$ 5,6768 | Macro Brasil, regime, renda fixa, dólar PTAX | Série tem código/unidade próprios; Selic meta pode vir com data futura até Copom; diária exige janela; não é cotação negociável |
| FRED | Conector Muse testado: DFF 4,14%, WTI US$ 80,90 em 29/12/2026 | Macro EUA, Treasury, inflação, desemprego, petróleo como indicador | Chave necessária, limite documentado de 120 pedidos/min; valor ponto é ausência; revisão de série e atraso por indicador |
| B3 | Não conectada nesta etapa | Calendário, eventos, taxas, dados oficiais | Licença/custo e termos antes de coleta automatizada; sem scraper proibido |
| CVM | Não conectada nesta etapa | FIIs e fundamentos públicos | Periodicidade, atraso de informe, look-ahead e qualidade de campos |
| Tesouro Transparente | Não conectado nesta etapa | Títulos, taxas, vencimentos | Termos, frequência e marcação a mercado |
| ANBIMA | Não conectada nesta etapa | Curvas e referência renda fixa | Acesso/licença podem restringir |
| TradingView | Sem API pública de dados verificada no desenho anterior | Gráfico/Pine manual; webhook só plano pago futuro | Não é fonte de dados do app; não raspar login |
| Telegram/achados | Conceitos lidos, sem código de terceiros incorporado | Hipóteses: rompimento regressão+ATR, multi-TF reteste, ORB 2R, FII DY qualidade, risco pelo stop | Sinal pago, compilado, grid/martingale e promessa descartados; hipótese não é evidência |

### Metodologia A/B/C

**A — Trend.** EMA 50/200, SuperTrend, RSI e ATR, somente candle fechado. Hipótese: tendência e volatilidade controlam entrada/saída em ações/ETFs líquidos. ADX entra apenas em ablation, conforme consenso anterior, não como obrigatório. Saída e stop por ATR/estrutura precisam ser congelados antes do teste final.

**B — Factors.** Value, Quality, Momentum e Low Volatility com dados point-in-time. Ações: valor, rentabilidade, alavancagem, crescimento e liquidez. FIIs: qualidade de ativos/devedores, vacância, inadimplência, contratos, gestão, diversificação, DY consistente, P/VP, liquidez e endividamento, sem DY/P/VP isolados. ETFs: custo, tracking, liquidez e exposição. Renda fixa: curva, duration, vencimento e inflação.

**C — Hybrid.** Pré-filtro fundamental/fatores, confirmação de tendência e filtro de volatilidade/liquidez. É a candidata principal pelo estilo HYBRID, mas não é vencedora presumida; precisa bater A/B e benchmarks fora da amostra após custos.

Score: componentes normalizados por classe e período de treino, pesos calibrados só em treino/validação, congelados antes do teste final. Score não é probabilidade de lucro. Ranking sem veto de risco/dado não vira entrada paper.

Comparação justa: mesmo universo, período, custos, capital inicial simulado, calendário, regras de liquidez e benchmarks por classe. Métricas: retorno líquido, CAGR quando aplicável, drawdown máximo, Sharpe, Sortino, taxa de acerto, payoff, expectancy em R quando houver stop definido, turnover, custos totais, exposição média/máxima, estabilidade por ano/regime e número de operações.

Proteções metodológicas: walk-forward, separação treino/validação/teste final, embargo quando houver sobreposição, dados point-in-time, ajuste de eventos corporativos, tratamento de survivorship, ablation de indicador/fator, sensibilidade de custos/slippage e registro de todas as tentativas relevantes para não esconder overfitting.

### Carteira BRL e controles propostos, sem ativação

Proposta, não ativada: três sleeves paper independentes A/B/C, saldo inicial BRL configurável por Wilson, caixa, posições, proventos, custos e IR aproximado separados do CRYPTO. Nenhum valor inicial presumido.

Controles próprios a decidir e calibrar, sem copiar cripto automaticamente:

- Risco máximo por operação e tamanho pelo stop quando houver stop.
- Teto de exposição por ativo, classe, setor/fator e posições correlacionadas.
- Perda diária/semanal com halt de novas entradas simuladas.
- Liquidez mínima, spread máximo e histórico mínimo.
- Dado vencido, ausente, inválido ou licença bloqueada: veto.
- Evento corporativo não ajustado, gap extremo ou volatilidade fora do envelope testado: abstenção.
- Redução de risco após sequência de perdas apenas se testada fora da amostra.
- Kill switch manual de Wilson e pausa por falha de provedor/IA.

Nenhum desses controles está ativo. Valores finais exigem decisão expressa de Wilson e evidência de backtest/paper.

## Testes e validações

Nenhum teste de código Multiativos foi executado nesta etapa, porque a tarefa proíbe implementar agora. Testes de conectores citados são leituras reais no Muse em 2026-12-31, não validação física no Xiaomi/Honor nem teste do APK.

| Teste | Resultado | Evidência |
|---|---|---|
| Leitura integral da tarefa commit `87e57dd2` | PASS | Arquivo da ponte lido; entregáveis e invariantes incorporados |
| brapi cotação PETR4/MXRF11/BOVA11 no Muse | PASS | Valores e fechamento 30/12/2026 registrados no alerta de conectores |
| BCB SGS Selic/IPCA/PTAX no Muse | PASS | Selic 13,75% a.a.; IPCA nov/2026 0,36%; PTAX R$ 5,6768 |
| FRED DFF/WTI no Muse | PASS | DFF 4,14%; WTI US$ 80,90 em 29/12/2026 |
| Cliente brapi/BCB/FRED dentro do APK | BLOCKED | Não implementado; chave local, cache e veto ainda são desenho |
| Histórico brapi suficiente para backtest | BLOCKED | Helper atual só cotação testada; profundidade, ajuste e licença não verificados |
| Scanner Multiativos leitura | BLOCKED | Não implementado por proibição da etapa |
| Backtest A/B/C walk-forward | BLOCKED | Sem histórico validado, universo congelado e custos aprovados |
| Paper BRL A/B/C 60 dias úteis | BLOCKED | Não iniciado; depende de fases anteriores e decisão de Wilson |
| Amostra de 100 operações por modelo | INCONCLUSIVE | Nenhuma operação Multiativos registrada |
| Isolamento CRYPTO x MULTIATIVOS em código | BLOCKED | Desenho propõe isolamento; sem código para testar |
| Validação física Xiaomi/Honor Multiativos | BLOCKED | Sem APK/módulo Multiativos para instalar ou testar |
| Ausência de ordem real/corretora nesta etapa | PASS | Só documento na ponte; nenhum código operacional alterado |
| Merge/master nesta etapa | PASS | Publicação restrita à branch lab, sem merge |

### Plano de testes por fase

**Fase 0 — Segurança e isolamento.** Casos: carteira BRL não lê/escreve A/B; ausência de rota de ordem real e chave de corretora; segredo fora de GitHub/log/APK; Sentinel/Risk fail-closed; Monte Carlo desativado e preservado; falha Multiativos não afeta CRYPTO. Aceite: testes automatizados e inspeção de código com evidência; qualquer rota real é FAIL bloqueante.

**Fase 1 — Dados e scanner.** Casos: dado ausente/vencido/inválido, baixa liquidez, spread excessivo, evento corporativo, histórico insuficiente, timeout, rate limit, licença bloqueada, símbolo trocado e timezone. Aceite: veto explícito com motivo, sem sinal novo; scanner só leitura e ranking reproduzível.

**Fase 2 — Backtest comparativo.** Casos: A/B/C mesmo universo/custos/benchmark, walk-forward, ablation, sensibilidade de slippage/custos, regimes de alta/baixa/lateral, survivorship e look-ahead. Aceite: critérios congelados antes do teste final; relatório líquido com drawdown e amostra; resultado fraco é FAIL/INCONCLUSIVE, não maquiagem de parâmetro.

**Fase 3 — Paper paralelo.** Janela proposta de 60 dias úteis, sleeves A/B/C isolados, registro de sinal, veto, entrada/saída simulada, custo, dado e versão. Referência de 100 operações por modelo quando viável; abaixo disso INCONCLUSIVE. Aceite não é lucro isolado; é processo, risco, dados e métrica líquida auditáveis.

**Fase 4 — Estresse.** Queda abrupta, gap, volatilidade alta, spread alto, correlação crescente, provedor fora, IA fora, reinicialização e persistência. Aceite: abstenção/bloqueio seguro, sem posição fantasma nem duplicidade.

**Fase 5 — Auditoria.** Relatório reprodutível com commit, versão, parâmetros, fontes, períodos, amostra, métricas líquidas, custos, drawdown, falhas, OOS, logs de veto e pareceres identificados. Estados: PASS, FAIL, BLOCKED ou INCONCLUSIVE.

## Comparação antes/depois

Antes: ideia Multiativos, desenho inicial, consenso das IAs, achados Telegram e conectores de pesquisa no Muse.

Depois deste relatório: arquitetura, fronteiras, módulos/interfaces, matriz por classe, inventário de fontes, metodologia A/B/C, carteira BRL proposta, controles não ativados, plano de testes, riscos, sequência e decisões pendentes documentados para revisão.

Não mudou: código do app, CRYPTO, carteiras A/B, limites de risco, master, Monte Carlo, APK e qualquer possibilidade de ordem real.

## Segurança e gerenciamento de risco

- Paper trading exclusivamente; sem ordens reais.
- Sem chaves de corretora, Binance ou negociação no APK, repositório ou logs.
- Chaves brapi/FRED do Muse ficam no cofre; se um dia houver cliente no aparelho, chave local do usuário, mascarada, sem GitHub/chat.
- Sentinel e Risk Manager soberanos e fail-closed; Multi-IA consultiva, `execution_authority=false`.
- Dado ausente, inválido, vencido, timeout ou licença bloqueada bloqueia novo sinal.
- Monte Carlo preservado e desativado.
- Sem merge, release, instalação ou publicação de APK nesta etapa.
- Retorno RETURN não autoriza aumentar risco, remover filtro ou prometer lucro.
- Nenhum segredo foi incluído neste relatório.

## Riscos

- **Dados:** atraso, revisão, histórico curto, ajuste corporativo incorreto, survivorship, licença e rate limit podem invalidar backtest e paper.
- **Metodologia:** overfitting, look-ahead em fundamentos/FII, pesos de score arbitrários e comparação injusta entre classes.
- **Mercado:** gap, liquidez, spread, correlação em estresse e mudança de regime.
- **Custos/tributos:** emolumentos, slippage, proventos e IR aproximados podem divergir da regra vigente; confirmar antes de qualquer uso além de estudo.
- **Produto:** escopo ALL pode inchar o app e quebrar CRYPTO se fronteira não for testada.
- **Segurança:** chave no aparelho, log com segredo, scraper contra termos e confusão entre indicador e instrumento negociável.
- **Manutenção:** fontes mudam API/termos; cada adaptador precisa teste, cache, timeout e veto.

## Pendências

- Revisão do ChatGPT sobre arquitetura, metodologia, riscos e consistência.
- Auditoria independente Gemini quando disponível; indisponibilidade deve ser registrada sem simular parecer.
- Pareceres complementares OpenRouter/Groq identificados por modelo, sem autoridade de aprovação, se Wilson pedir nova rodada.
- Validar termos/licença/atraso/histórico brapi e fontes B3/CVM/Tesouro/ANBIMA antes de coleta no app.
- Definir universo inicial ações/ETFs líquidos e critérios de liquidez.
- Decidir saldo BRL, controles de risco Multiativos e custos simulados.
- Só depois autorizar implementação Fase 0/1 na lab.

## Próximas etapas

Sequência proposta, cada avanço com decisão expressa de Wilson:

1. ChatGPT/Gemini revisam este relatório na ponte.
2. Wilson decide escopo Fase 0/1, universo inicial e se scanner leitura entra no dashboard atual.
3. Implementar isolamento, adaptadores com cache/veto e scanner leitura, sem paper de entrada ainda.
4. Validar histórico/custos e rodar backtest A/B/C walk-forward.
5. Se evidência justificar, paper BRL A/B/C por 60 dias úteis.
6. Expandir classes uma a uma: FIIs, commodities/índices/moedas via veículo definido e renda fixa.

### Decisões que exigem Wilson

- Aprovar ou corrigir arquitetura e sequência faseada.
- Universo inicial exato e liquidez mínima.
- Saldo inicial BRL dos sleeves A/B/C.
- Risco por operação, tetos por ativo/classe, perda diária/semanal e halt.
- Custos simulados e tratamento fiscal aproximado aceitável para estudo.
- Fonte histórica definitiva e eventual custo/licença.
- Autorizar implementação Fase 0/1; merge/master/APK continuam fora sem autorização específica.
- Decisões cripto pendentes separadas: trava diária 100% coleta contra 15% e teto de posição A/B.

## Conclusão

**IMPLEMENTADA, MAS NÃO VALIDADA** quanto ao relatório técnico solicitado; Multiativos operacional **NÃO INICIADO**. A proposta está pronta para revisão do ChatGPT/Gemini e decisão de Wilson. Nenhuma implementação, backtest, paper Multiativos ou validação física deve ser alegada a partir deste documento.
