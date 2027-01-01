# ULTRON TRADER — Auditoria das ideias do “Grok Bot” (@matheushunoff)

## Identificação
- Data: 2026-12-31
- Agente: Muse, coordenação técnica
- Solicitação: Wilson — “Audita essas ideias para o ULTRON”
- Skills oficiais aplicadas: ULTRON BACKTEST, ULTRON QUANT TESTING, ULTRON MARKET DATA, ULTRON ANDROID SERVICES, ULTRON SECURITY AUDIT
- Natureza: auditoria somente leitura e proposta. Nenhum código, estratégia, risco ou branch do ULTRON foi alterado.
- Regras vigentes: somente paper trading; somente dados públicos da Binance; nenhuma chave de negociação no APK/GitHub; nenhuma ordem real; Sentinel e Risk Manager soberanos fail-closed; Monte Carlo desativado; trava diária temporária de coleta em 100% do saldo simulado decidida por Wilson; risco A até 0,5% e B até 2% por operação; teto de valor de 20% por posição; tetos agregados A 10% e B 20%; até 10 posições por carteira.
- Estado de referência do ULTRON: integridade corrigida na etapa 3 (escritor único, candle posterior à entrada, frescor por timestamp, última porta de risco, 135 testes OK após trava de coleta); backtest walk-forward do motor vivo negativo após custos (treino −4,31%, validação −2,38%, profit factor de validação 0,378). Estratégia não validada; dinheiro real fora de questão.
- Conclusão classificada: **AUDITADO — IDEIAS PARCIALMENTE APROVEITÁVEIS COMO HIPÓTESES; NADA APROVADO PARA IMPLEMENTAÇÃO SEM EXPERIMENTO FORA DA AMOSTRA E AUTORIZAÇÃO DE WILSON.**

## Resumo
O carrossel alega que seis agentes teriam transformado US$ 280 em US$ 3.412 em uma noite operando memecoins da Solana, com papéis Scout, Filter, Bear/advogado do diabo, Analyst, Executor, Risk e Logger/Chief, stop de 6%, trailing de 12% e CTA “KG28”. Esse retorno é tratado nesta auditoria como **alegação não verificada**: não há extrato auditável, série completa de operações, perdas, taxas, slippage, liquidez real, prova de dinheiro real nem repetibilidade fora da amostra. Portanto, o número não é evidência e não deve orientar parâmetro, risco ou promessa.

O que tem valor é parte da arquitetura de papéis, desde que traduzida para regras determinísticas, auditáveis e compatíveis com Binance pública e paper trading. O ULTRON já possui scanner, filtros, Sentinel/Risk com veto, registro e backtest do motor vivo. As lacunas úteis são principalmente: advogado do diabo determinístico explícito, filtro de qualidade/liquidez mais rigoroso e mensurável, estudo de saída/trailing por volatilidade em vez de percentuais fixos, e registro forense completo o bastante para reproduzir cada decisão. Memecoins Solana, executor por IA externa, scanner indiscriminado de milhares de ativos e stop/trailing fixos de 6%/12% são rejeitados para o ULTRON atual.

## Diagnóstico comparativo

| Ideia do carrossel | Estado no ULTRON | Classificação | Motivo |
|---|---|---|---|
| Scout varrendo milhares de ativos | Scanner global Binance em lotes rotativos, com contadores e motivos de descarte | Adaptar | Scanner amplo sem limite vira ruído, rate limit e seleção adversa. Manter lotes, orçamento de requisições e universo filtrado. |
| Filter de qualidade | Filtros de segurança, frescor por timestamp, spread/volume e rejeição de candle inválido | Aproveitar e reforçar | É a ideia mais alinhada ao problema atual: backtest negativo após custos pede menos ruído e menos fricção, não mais entradas. |
| Bear / advogado do diabo | Sentinel/Risk vetam, mas não há camada explícita “procurar motivo para não entrar” separada do sinal | Adaptar com prioridade | Pode reduzir falso rompimento se for regra determinística pré-entrada, nunca opinião de LLM. Precisa provar que não elimina os poucos trades positivos. |
| Analyst | Mesa/módulos de análise e classificação Multi-IA consultiva | Já existe parcialmente | Análise adicional só vale se mudar decisão de forma mensurável fora da amostra; senão é custo e latência. |
| Executor por agente/IA | Motor determinístico em paper trading; IA externa não executa | Rejeitar executor por IA | LLM no caminho crítico quebra determinismo, fail-closed, reprodutibilidade e auditoria. Executor continua código determinístico sob Sentinel/Risk. |
| Risk com stop 6% e trailing 12% | Risco por operação A/B, teto de valor, tetos agregados, última porta de risco | Rejeitar parâmetros; adaptar mecânica | 6%/12% fixos ignoram volatilidade do par e conflitam com risco por operação. Saída deve nascer de R/ATR e ser testada contra a saída atual. |
| Logger/Chief registrando tudo | Diário, caixa de entradas, auditoria, relatórios e rotação | Aproveitar e completar | Registro é o que permite separar erro de lógica, custo, dado e execução. Falta garantir reprodução integral de cada decisão. |
| Memecoins Solana recém-lançadas | Pares Binance públicos, incluindo PEPE e scanner multiativo | Rejeitar transposição | DEX/memecoin tem liquidez fantasma, MEV, rug, spread extremo e preenchimento irreal em simulação. Binance listada tem outra microestrutura. |
| IA externa decidindo | Gemini/OpenRouter como parecer; abstenção ainda é decisão pendente de Wilson | Rejeitar no caminho crítico | Parecer assíncrono é aceitável; veto/ordem/tamanho por LLM não é. Falha/timeout/abstenção não pode virar entrada. |
| Retorno 12x em uma noite | Walk-forward vivo negativo após custos | Rejeitar como evidência | Sem auditoria, é marketing. Usar como hipótese de arquitetura apenas, nunca como meta ou parâmetro. |

## Recomendações testáveis

### 1. Advogado do diabo determinístico com veto pré-entrada — adaptar, prioridade alta
- Hipótese: bloquear entradas com esticamento excessivo, spread anormal, candle de exaustão, divergência entre timeframes ou proximidade de resistência reduz perdas brutas sem destruir expectancy após custos.
- Dados necessários: candles públicos Binance congelados com hash, spread/volume quando disponíveis, timestamps de fechamento, sinais do motor vivo e motivos de veto registrados por operação candidata, inclusive as rejeitadas.
- Experimento: backtest do motor vivo com e sem a camada, mesmos dados, taxas/slippage/gap, sem look-ahead, walk-forward treino/validação e janela fora da amostra não usada para escolher limiares. Registrar quantos candidatos foram vetados e o resultado contrafactual deles.
- Aprovação: fora da amostra, melhora profit factor e drawdown após custos, não depende de poucos trades, veto não elimina desproporcionalmente os vencedores e regra é explicável em linguagem simples.
- Rejeição: expectancy pior, amostra pequena demais, limiar só funciona no treino ou veto vira “não operar quase nunca” sem ganho de qualidade.
- Risco: over-filtering e falsa sensação de segurança. Mitigação: Sentinel/Risk continuam soberanos; advogado do diabo só pode vetar, nunca autorizar entrada que o Risk barraria.

### 2. Filtro rígido de liquidez/qualidade — aproveitar e reforçar, prioridade alta
- Hipótese: restringir entradas a pares com volume, spread e continuidade de candles suficientes reduz slippage simulado e melhora resultado líquido, mesmo com menos trades.
- Dados necessários: volume 24h, spread medido no momento do sinal quando disponível, lacunas de candle, idade do candle, preço de sinal versus preço executado simulado e custos separados.
- Experimento: comparar universo atual contra universos filtrados por faixas pré-registradas, sem escolher faixa olhando a validação. Walk-forward com custos e relatório de trades removidos.
- Aprovação: slippage médio e profit factor fora da amostra melhoram, drawdown não piora e ainda resta número de trades suficiente para concluir.
- Rejeição: filtro só melhora porque remove quase tudo, depende de um par específico ou usa dado que não estaria disponível no instante do sinal.
- Risco: universo pequeno demais e perda de volatilidade útil. Mitigação: faixas testadas como hipótese, não como verdade, e coleta paper continua registrando candidatos rejeitados.

### 3. Saída e trailing por volatilidade/R — adaptar mecânica, rejeitar 6%/12% fixos
- Hipótese: trailing ativado após lucro mínimo em R, com distância por ATR/volatilidade, preserva mais ganho que a saída atual sem aumentar drawdown nem churn.
- Dados necessários: candles posteriores à entrada, máxima/mínima intrabar tratadas conservadoramente, stop vencendo alvo no mesmo candle, gap executando pior, taxas/slippage por saída parcial ou total.
- Experimento: mesma entrada do motor vivo, variando só a regra de saída pré-registrada; walk-forward; comparar retorno, drawdown, profit factor, avgR, tempo em posição e número de saídas por ruído.
- Aprovação: fora da amostra, profit factor e drawdown melhoram após custos em mais de uma janela e sem depender de um trade extremo.
- Rejeição: trailing devolve ganho demais, sai cedo demais em tendência ou só vence com parâmetro escolhido na validação.
- Risco: overfitting de saída. Mitigação: poucos parâmetros, platô estável em vez de pico isolado e Monte Carlo continua desativado nesta fase.

### 4. Registro forense completo e reproduzível — aproveitar, prioridade alta
- Hipótese: registrar candidato, sinal, filtros, veto, spread/volume, timestamps, preço solicitado/executado, custos, estado A/B e motivo de saída permite reproduzir 100% das decisões e identificar se a perda vem de lógica, dado ou fricção.
- Dados necessários: eventos estruturados exportáveis, relógio UTC interno, hash dos dados congelados em backtest, versão do código e parâmetros vigentes por ciclo.
- Experimento: teste automatizado de reprodução a partir do registro, sem acesso ao estado interno; conferência de saldo simulado com discrepância zero; teste de rotação sem apagar evidência necessária.
- Aprovação: reprodução integral em teste, nenhum segredo em log, volume de gravação compatível com Android e segundo plano.
- Rejeição: registro incompleto, duplicado, com segredo, ou pesado a ponto de ameaçar serviço/bateria.
- Risco: I/O excessivo no aparelho. Mitigação: batch por ciclo, dedupe, rotação e escrita atômica já adotados; qualquer ampliação precisa medir custo.

### 5. Scanner amplo com orçamento de requisições — adaptar, prioridade média
- Hipótese: scanner em lotes por candle fechado, com universo pré-filtrado, mantém oportunidades válidas sem estourar rate limit nem aumentar ruído.
- Dados necessários: contadores de requisições/peso, erros 429/418, latência, símbolos avaliados/rejeitados por motivo e frescor por símbolo.
- Experimento: paper trading e replay com orçamento fixo; comparar cobertura e qualidade dos candidatos contra scanner mais amplo.
- Aprovação: zero bloqueio por rate limit no período testado, nenhum sinal com dado vencido e qualidade dos candidatos não piora.
- Rejeição: scanner amplo só aumenta candidato ruim, atraso ou falha de rede.
- Risco: seleção adversa — quanto mais ativos varridos, mais chance de achar ruído que parece sinal. Mitigação: filtro de qualidade antes do ranking e correção mental para múltiplas comparações.

### 6. Memecoins Solana e caça a lançamento — rejeitar para o ULTRON atual
- Hipótese contrária: a assimetria alegada em DEX não se transfere para pares Binance listados; simular preenchimento em token ilíquido cria lucro fictício.
- Dados que seriam necessários para reconsiderar: liquidez real executável, spread, profundidade, MEV/front-running, rug/honeypot, taxas de rede e prova auditável fora da amostra — fora do escopo atual de dados públicos Binance.
- Critério: rejeição imediata nesta fase. Qualquer estudo futuro seria projeto separado, somente leitura/paper, sem chave e sem ordem, com autorização expressa de Wilson.
- Risco evitado: ilusão de lucratividade, perda por liquidez inexistente e desvio do foco de corrigir o motor Binance.

### 7. IA externa na decisão — rejeitar no caminho crítico; manter parecer assíncrono
- Hipótese: LLM como executor, Risk ou veto principal introduz latência variável, não-determinismo, alucinação estrutural e dependência de API, violando fail-closed.
- Uso aceitável: parecer assíncrono, resumo de notícias/sentimento e auditoria, sempre registrado como opinião e sem poder de autorizar entrada, tamanho ou saída.
- Experimento permitido: A/B offline em que a opinião da IA é apenas uma feature registrada, comparada fora da amostra contra o motor sem ela; falha/abstenção conta como ausência de sinal, nunca como aprovação.
- Aprovação: só avançaria se melhorasse expectancy após custos fora da amostra, com reprodutibilidade e sem latência no caminho crítico — ainda assim exigiria autorização de Wilson e revisão de segurança.
- Rejeição: qualquer desenho em que timeout, erro ou resposta inválida possa resultar em entrada, aumento de risco ou contorno do Sentinel/Risk.
- Risco: caixa-preta e vazamento de contexto. Mitigação: enviar só o necessário, sem segredos, e manter decisão final em regras determinísticas.

## Testes e evidências desta auditoria
| Item | Resultado | Evidência |
|---|---|---|
| Leitura das cinco skills oficiais | PASS | ULTRON BACKTEST, QUANT TESTING, MARKET DATA, ANDROID SERVICES e SECURITY AUDIT aplicadas como critério |
| Comparação com estado atual | PASS | Etapa 3 e trava de coleta: 135 testes OK, walk-forward vivo negativo, integridade corrigida |
| Alegação de retorno do post | FAIL como evidência | Sem extrato auditável, perdas, taxas, slippage ou repetibilidade; tratada como marketing não verificado |
| Parecer OpenRouter gratuito | PASS | Modelo gratuito obtido; convergiu em veto determinístico, liquidez, logger, cautela com trailing/scanner/IA externa |
| Parecer Gemini | PASS | Gemini obtido; convergiu em rejeitar memecoin Solana e LLM no caminho crítico, reforçar liquidez/logger e adaptar advogado do diabo/trailing |
| Alteração de código/estratégia/risco | PASS — nenhuma | Auditoria somente leitura e proposta |
| Validação física | BLOCKED | Não aplicável a esta auditoria; aparelho/APK seguem pendências anteriores |
| Implementação das ideias | BLOCKED | Exige experimento fora da amostra e autorização de Wilson |

## Segurança e risco
- Nenhum segredo foi usado ou exposto; pareceres externos receberam apenas descrição técnica sem dados pessoais ou credenciais.
- Nenhuma chave de negociação, ordem real, merge ou alteração de master foi feita; publicação restrita a relatório na ponte e cópia no IAGHI-SKILLS privado.
- A trava diária de coleta em 100% é modo temporário de paper trading para reunir dados; ela não torna a estratégia segura nem autoriza dinheiro real.
- O maior risco das ideias do post não é técnico, é comportamental: transformar retorno alegado em meta e afrouxar risco para perseguir 12x. Isso é expressamente rejeitado.

## Prioridades e próximo experimento seguro
1. **Primeiro:** filtro de liquidez/qualidade + registro de candidatos rejeitados, porque ataca custo e ruído, que são o problema medido no walk-forward.
2. **Segundo:** advogado do diabo determinístico em modo sombra no backtest, vetando apenas no experimento e medindo contrafactual dos vetados.
3. **Terceiro:** saída/trailing por R/ATR contra a saída atual, com entradas idênticas.
4. **Contínuo:** registro forense reproduzível e scanner com orçamento, sem ampliar universo antes de provar qualidade.

Próximo experimento seguro recomendado: replay/backtest offline do motor vivo com dados públicos Binance congelados e hash, comparando quatro variantes pré-registradas — atual, filtro de liquidez reforçado, advogado do diabo determinístico e trailing por R/ATR — com taxas/slippage/gap, sem look-ahead, walk-forward e métricas completas. Nenhuma variante entra no robô se não vencer fora da amostra após custos e sem Wilson autorizar.

## Pendências e decisões de Wilson
- Autorizar ou não o experimento offline acima.
- Decidir abstenção de IA: consultiva ou bloqueante, lembrando que IA externa não deve autorizar entrada.
- Definir quando encerrar a trava de coleta de 100% e qual trava permanente adotar.
- Cooldown pós-stop, diferenciação A/B, boot receiver, keystore release, Android Keystore e validação física seguem pendentes de etapas anteriores.

## Conclusão
**AUDITADO — APROVEITAR FILTRO/REGISTRO, ADAPTAR ADVOGADO DO DIABO/TRAILING/SCANNER COMO HIPÓTESES, REJEITAR MEMECOIN SOLANA, EXECUTOR POR IA E PARÂMETROS FIXOS 6%/12%.** Nada foi implementado. O ULTRON continua paper trading, com estratégia não validada após custos e sem dinheiro real.
