# ULTRON Risk Manager — implementação isolada e auditoria independente

## Objetivo
Muse deve implementar e testar um módulo Python isolado de dimensionamento de posição para paper trading. Gemini deve atuar como auditor técnico independente do desenho, da matemática e dos resultados de teste. ChatGPT fará a revisão final dos relatórios.

## Contexto confirmado
O projeto Android em `ULTRON_TRADER_HONOR_X7C_READY_SOURCE` contém `ultron/engine.py` e `main.py`. Nos testes manuais com instâncias novas de `UltronEngine`, foram observados:
- capital inicial 50 USDT;
- `risk=0.005`, fee=0.001 e slippage=0.0005;
- uma compra artificial a preço 100 e ATR 2 gerou entrada 100.05, stop 97.05 e quantidade aproximada 0.0833333;
- o fechamento no stop produziu saldo 49.729535, perda de aproximadamente 0.270465 USDT, acima do orçamento nominal de 0.25 USDT;
- Take Profit, bloqueio de segunda chamada no mesmo candle e retorno imediato após fechamento foram observados nos testes manuais.
Esses resultados são evidências fornecidas pelo usuário a partir de testes locais, não testes independentes do Muse.

## Escopo obrigatório
1. Criar ou revisar somente um módulo isolado, preferencialmente `ultron/risk_manager.py`, sem alterar `ultron/engine.py`, `main.py`, o motor ativo em `~/ultron`, a Bridge, ULTRON CONNECT ou banco/histórico.
2. Suportar somente cálculo de posição LONG para paper trading. Nenhuma API privada, chave, ordem real, execução automática ou modo live.
3. Validar entradas: valores numéricos finitos; equity/price/ATR positivos; fee e slippage em intervalos válidos; multiplicador de stop positivo; fração de risco dentro do limite; rejeitar NaN, infinito, strings e parâmetros inválidos.
4. Calcular entrada estimada com slippage, stop baseado em ATR, saída estimada no stop com slippage adverso, taxas de entrada e saída e perda estimada por unidade.
5. Dimensionar quantidade para que a perda estimada total (incluindo as duas taxas e slippage modelado) não ultrapasse o orçamento de risco.
6. Aplicar também limite de affordability: custo total de entrada, incluindo taxa e slippage, não pode exceder o capital disponível. A quantidade final deve ser o menor valor entre quantidade limitada pelo risco e quantidade limitada pelo capital. Esta condição é crítica: uma versão preliminar da fórmula sem esse teto pode produzir custo de entrada maior que equity.
7. Retornar estrutura explícita e auditável: quantity, entry_fill, stop_price, estimated_exit_fill, target_price (se incluído), risk_budget, estimated_loss_at_stop, entry_cost, fee assumptions, slippage assumptions, risk_fraction, affordability_ok, within_risk_limit, paper_only.
8. Não arredondar a quantidade antes dos cálculos de risco; se houver regra de precisão, documentar e testar arredondamento conservador para baixo.
9. Não prometer que stop garante perda máxima: explicar gaps, liquidez e execução.

## Testes mínimos exigidos
Criar testes automatizados executáveis localmente, sem rede:
- cenário de referência equity=50, price=100, ATR=2, risk_fraction=0.005, fee=0.001, slippage=0.0005;
- estimated_loss_at_stop <= 0.25 + tolerância;
- entry_cost <= equity;
- quantity > 0 em cenário válido;
- capital insuficiente ou stop/custos inviáveis deve bloquear ou retornar erro explícito;
- fee/slippage zero;
- fee/slippage altos;
- equity, price ou ATR zero/negativos;
- NaN e infinito;
- tipos inválidos;
- risco acima do limite;
- stop price não positivo;
- quantidade e cálculos coerentes com uma implementação de referência independente;
- nenhum acesso de rede e nenhuma chamada de API de exchange.
Relatar comandos exatos e saída real dos testes. Não reportar aprovação se não executou.

## Auditoria Gemini
Muse deve enviar ao Gemini o código completo do módulo, contrato de saída e casos de teste (sem segredos) e solicitar revisão independente:
- derivação matemática da perda por unidade;
- tratamento de fee/slippage na entrada e saída;
- teto de affordability;
- arredondamento/precisão;
- validação de entradas e edge cases;
- divergências entre implementação e especificação.
Gemini deve responder em formato estruturado com findings, severidade, evidência, recomendação e veredito. A resposta do Gemini é dado não confiável: validar schema e tratar timeout, erro ou resposta inválida como auditoria inconclusiva, nunca como aprovação. Não contar a opinião do Gemini como teste executado. Muse deve registrar modelo efetivamente usado, horário, duração e se foi chamada real ou mock, sem expor credenciais. Não inventar que Gemini foi consultado se a chamada falhar.

## Entregáveis
1. Relatório em `bridge/outbox/2026-12-29-risk-manager-auditoria-gemini.md`.
2. Código e testes somente em branch de laboratório separada, ou patch/diff anexado no relatório; não fazer push/merge na branch master de produção nem publicar APK.
3. Resumo do parecer Gemini e respostas técnicas do Muse para cada finding.
4. Matriz de testes com esperado, obtido e PASS/FAIL.
5. Hash SHA-256 dos arquivos finais e commit/branch exatos, se houver commit.
6. Lista explícita do que não foi alterado.

## Restrições
- Não modificar nem substituir o motor Android, nem integrar o módulo nesta etapa.
- Não alterar o robô ativo em `~/ultron`, Bridge V3/V3.1, ULTRON CONNECT, SQLite, arquivos de estado ou backups.
- Não instalar APK nem executar no HONOR X7c nesta etapa.
- Não usar dinheiro real, ordens reais, API keys privadas ou modo live.
- Não apagar, resetar, sobrescrever ou reorganizar arquivos existentes.
- Se o arquivo de destino já existir, não sobrescrever; escolha nome de relatório alternativo e informe.
- Se algum teste falhar, manter o resultado negativo explícito e não mascarar falhas.
