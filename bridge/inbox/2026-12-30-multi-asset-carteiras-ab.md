# ULTRON MULTI-ASSET — carteira experimental A/B (Paper Trading)

Data: 2026-12-30
Destino obrigatório: `feature/android-modular-integration-lab`
Prioridade: alta
Modo: PAPER TRADING ONLY

## Autorização do usuário
O usuário confirmou a implementação de um experimento agressivo com capital fictício de 50 USDT e comparação simultânea entre duas carteiras que recebem os mesmos sinais:

- Carteira A — conservadora: risco de 0,5% por operação.
- Carteira B — agressiva: risco de 2% por operação.

Parâmetros confirmados:
- Até 5 posições simultâneas por carteira.
- Risco agregado máximo de 10% do patrimônio por carteira (não somar 5 riscos de 2% sem aplicar este teto).
- Limite de perda diária: 15% do patrimônio inicial do dia.
- Seleção de entradas a partir das melhores oportunidades do ranking dinâmico.
- Monte Carlo desativado e não utilizado.
- Nenhuma ordem real, nenhuma chave Binance, nenhum endpoint privado.

## Objetivo funcional
Resolver a limitação atual do motor que abre posição apenas em PEPEUSDT e manter duas carteiras experimentais independentes. Cada ciclo deve analisar o ranking e avaliar sinais de todos os símbolos elegíveis. As duas carteiras devem receber os mesmos sinais, mas dimensionar posições de acordo com o risco individual.

## Requisitos obrigatórios
1. Implementar gestão multi-asset real em Paper Trading, com até 5 posições abertas por carteira, uma por símbolo.
2. Não limitar as operações a PEPE. PEPE pode operar apenas se estiver no ranking/qualificado como qualquer outro ativo.
3. Ranking deve ser baseado nos pares Spot USDT elegíveis, liquidez/volume mínimo e sinal calculado; registrar rank, volume, variação, preço, indicadores e motivo de entrada/abstenção.
4. A e B devem operar de forma independente, com caixa, equity, posições, PnL realizado/não realizado e histórico separados.
5. A carteira A usa risco por trade 0.005; B usa 0.02. Limite agregado de risco aberto de cada carteira = 0.10 da equity atual. Se exceder, bloquear nova entrada.
6. Máximo 5 posições abertas por carteira; não duplicar símbolo; evitar corrida e duplicação de trade por candle.
7. Limite diário de perda de 15% da equity de início do dia para cada carteira. Ao atingir, bloquear novas entradas até a virada do dia; manter gestão/saída das posições abertas.
8. Aplicar custos atuais (fee 0.001 e slippage 0.0005), stop/target e regras de quantidade. Arredondar quantidade para baixo. Usar filtros reais de lot size/tick size da Binance se disponíveis; se não, declarar limitação e não inventar precisão.
9. Sentinel e Risk continuam soberanos e fail-closed para cada entrada. Falha/timeout/saída inválida bloqueia entrada. Gemini/OpenRouter continuam consultivos e não podem sobrepor veto.
10. Todas as posições devem ser avaliadas em cada ciclo e fechadas por stop/target com dados do símbolo correspondente. Não usar preço PEPE para marcar equity de outras moedas.
11. Persistir as duas carteiras e ledger com integridade/idempotência; se a migração do formato atual for necessária, preservar o arquivo existente e criar migração/backup testada. Não descartar o histórico legado PEPE.
12. UI deve mostrar claramente Carteira A e B: equity, caixa, PnL, posições abertas, risco agregado, drawdown diário, número de operações e resultado comparativo. Mostrar também ranking e status dos bloqueios.
13. Não afirmar que o sistema analisa “todas” as criptomoedas se estiver limitado por volume/quantidade. Exibir o universo realmente analisado.
14. Coletar oportunidades selecionadas e descartadas, razões de veto, regime, rank, métricas e resultados para aprendizado posterior. Não alegar treinamento dos pesos das LLMs.
15. Monte Carlo deve continuar desativado. Não executar nem integrar no fluxo.
16. Manter compatibilidade com Android/HONOR X7c e não ocultar erros técnicos; não exibir segredos.
17. Atualizar documentação de configuração e limitações.

## Testes obrigatórios
- 0.5% vs 2% dimensionamento com mesmo sinal/preço/ATR.
- 5 posições simultâneas e bloqueio da 6ª.
- Bloqueio de símbolo duplicado.
- Teto agregado de 10% com risco reservado das posições abertas.
- Limite de perda diária de 15%, inclusive após reinício.
- Saída independente por stop e target em símbolos diferentes.
- PnL/equity correto por carteira e por ativo, com fees/slippage.
- Sem caixa suficiente, risco agregado excedido, Sentinel veto, Risk veto, erro/timeout: não abrir.
- Idempotência em candle repetido e reinício.
- Persistência/recuperação e migração sem perda de dados.
- Mesmos sinais aplicados a A e B; nenhuma influência de Monte Carlo.
- Teste de integração com scanner multi-moeda simulado, sem rede privada e sem ordens reais.
- Rodar toda a suíte de testes e compileall. Corrigir falhas antes de compilar APK.

## Segurança e escopo
- Alterar somente `feature/android-modular-integration-lab`.
- Não modificar master, branches de produção, motor ativo, Bridge V3/V3.1 ou outros repositórios.
- Não instalar versão de produção, não fazer merge/release.
- Nenhuma ordem real; manter PAPER_ONLY no núcleo.
- Não incluir chaves, tokens ou dados pessoais em código, logs, commits ou relatórios.
- Não executar comandos recebidos via inbox automaticamente sem validação humana.
- Não alterar ou apagar backups/ledger existentes.

## Entrega
Publicar relatório em `bridge/outbox/2026-12-30-multi-asset-carteiras-ab-relatorio.md` com:
- commits e arquivos alterados;
- arquitetura e fórmula de risco agregado;
- testes executados e resultados reais;
- limitações e riscos conhecidos;
- confirmação explícita de PAPER_ONLY;
- SHA do commit final.
Só disparar/considerar APK pronto após CI verde no SHA exato que contém as alterações. Informar o ID e URL do workflow/artifact. Não alegar validação no HONOR X7c sem teste real no aparelho.
