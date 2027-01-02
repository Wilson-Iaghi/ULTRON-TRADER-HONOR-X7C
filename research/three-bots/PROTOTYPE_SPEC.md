# ULTRON — Pesquisa e protótipos isolados dos três robôs

**Estado:** especificação inicial; não é autorização de integração ao produto.
**Branch:** `research/three-bots-prototypes`
**Base:** `feature/android-modular-integration-lab`
**Modo obrigatório:** Paper Trading, dados públicos, sem ordens reais.

## 1. Objetivo

Investigar os conceitos potencialmente úteis dos pacotes X-Bot 4.3.5, Robô Trader MHI v1.0 e Crypto Sniper Bot e traduzi-los em especificações e protótipos independentes. Não copiar código proprietário, não executar instaladores/binários desconhecidos e não conectar contas de corretoras.

## 2. Evidência disponível e lacunas

### X-Bot 4.3.5
A listagem RAR anterior mostrou instalador Windows, indicadores compilados `.ex4` e um arquivo de chave/licença. Não foi localizado fonte `.mq4` na listagem. Não ler, versionar ou divulgar conteúdo de chaves/licenças. Sem fonte, não afirmar que a lógica interna foi recuperada; qualquer interpretação de indicador será marcada como hipótese.

### Robô Trader MHI v1.0
A listagem RAR mostrou uma distribuição extensa `iqoptionapi` com módulos Python, WebSocket e testes. Ainda é necessário identificar o script principal do robô, separar a biblioteca da estratégia e inspecionar o código. A presença da biblioteca não comprova estratégia, desempenho ou segurança.

### Crypto Sniper Bot
A análise inicial disponível é documental, baseada em declarações do site do fornecedor. Recursos anunciados incluem radar de lançamentos, filtros de segurança de tokens, acompanhamento de carteiras, arbitragem e monitoramento multi-chain. Ainda não há auditoria independente do aplicativo, código, APIs ou alegações de segurança.

**Bloqueio comum:** os dois RAR5 originais não puderam ser extraídos no ambiente de análise. A inspeção de código aguarda versões ZIP extraídas, sem credenciais, chaves privadas, tokens ou arquivos de licença.

## 3. Catálogo de módulos para estudo

### A. Conceitos associados ao X-Bot
1. Trend Intelligence: classificação de tendência e inclinação de médias.
2. Price Zones: zonas de suporte/resistência, LTA/LTB e rompimentos.
3. AntiLoss Filter: veto consultivo em condições anormais; não altera limites de risco.
4. Indicator Adapter: adaptador para indicadores cuja fórmula e licença sejam verificáveis.

### B. Conceitos associados ao MHI
5. Candle Intelligence: padrões de candle e confirmação multi-timeframe.
6. Market Timing: sincronização de candles, fechamento de período e prevenção de sinais em candle incompleto.
7. Feed Resilience: heartbeat, reconexão limitada, timeout, deduplicação e detecção de dados obsoletos.
8. Strategy Replay: reprodução determinística de sinais históricos, sem enviar ordens.

### C. Conceitos associados ao Crypto Sniper
9. Launch Radar: descoberta de novos pares/pools com filtros de liquidez e idade.
10. Token Security: verificações consultivas de contrato, permissões, honeypot e liquidez; nunca apresentar heurística como garantia.
11. Whale Tracker: observação de endereços públicos e eventos on-chain; sem copiar ou executar operações.
12. Arbitrage Radar: diferenças de preços e arbitragem triangular estimadas após taxas, slippage, latência e limites de liquidez.
13. Multi-chain Data Adapter: conectores somente leitura, isolados por rede/provedor.
14. Verified Performance: trilha de auditoria e métricas de simulação reproduzíveis.

## 4. Contratos e isolamento

Cada protótipo deve:
- receber dados normalizados e identificados por origem, timestamp e qualidade;
- produzir somente observações/sinais consultivos com explicação e confiança calibrada;
- não possuir dependência de credenciais de trading;
- não importar cliente de execução nem possuir método buy/sell/transfer/approve;
- declarar explicitamente `execution_authority = False`;
- falhar fechado em dados ausentes, atrasados, inconsistentes ou sem origem;
- registrar versão do algoritmo, parâmetros, fonte de dados e motivo de veto;
- ser testável sem rede por fixtures determinísticas.

## 5. Regras soberanas e não negociáveis

- Paper Trading exclusivamente; sem ordens reais, sem carteira conectada e sem API keys de negociação.
- Sentinel e Risk Manager permanecem soberanos e fail-closed.
- Nenhum protótipo pode contornar, substituir ou reconfigurar esses controles.
- Não alterar limites de risco existentes, inclusive o limite diário temporário de 100% nas carteiras A/B.
- Monte Carlo permanece desativado; preservar módulo e arquivos.
- Não criar carteiras, estratégias A/B/C ou sizing novos sem autorização explícita.
- Scanner e protótipos são consultivos; `execution_authority=False`.
- Não tocar em `master`; não fazer merge ou PR sem aprovação expressa.
- Não armazenar ou publicar segredos, chaves privadas, tokens, arquivos de licença ou dados pessoais.

## 6. Plano de validação

1. Receber arquivos ZIP extraídos e verificar árvore, hashes, licenças e segredos antes de ler o código.
2. Identificar código principal MHI; mapear chamadas de operação, martingale/progressão, stake, expiração, retries, autenticação e tratamento de falhas.
3. Para X-Bot, obter fonte legítima se disponível. Se houver somente `.ex4`, limitar análise a metadados e comportamento observável autorizado; não alegar recuperação de fonte.
4. Validar documentação e APIs públicas do Crypto Sniper; distinguir afirmações comerciais de fatos verificáveis.
5. Implementar protótipos isolados, sem dependência do runtime principal.
6. Testar unitariamente: dados stale, spread, liquidez baixa, slippage, candle incompleto, reconexão, duplicidade, falha de provedor, token malicioso e divergência de preços.
7. Executar replay/backtest somente com dados históricos documentados, taxas e slippage explícitos; relatar limitações e evitar otimização sobreajustada.
8. Auditoria ChatGPT/Gemini e revisão do Muse; Wilson aprova qualquer integração posterior.

## 7. Critérios de aceitação

Um protótipo só pode ser considerado pronto para avaliação quando:
- testes automatizados passam e incluem casos negativos;
- não possui caminho de execução real nem acesso a credenciais;
- todos os sinais têm origem, timestamp e justificativa;
- dados inválidos/obsoletos resultam em abstenção;
- resultados são reproduzíveis e custos simulados estão explícitos;
- não altera risco, Sentinel, Risk Manager, Monte Carlo, branch principal ou fluxo de execução.

## 8. Estado atual

**Especificação inicial registrada. Protótipos de código aguardam a inspeção dos arquivos internos e a confirmação das interfaces existentes no ULTRON.** Nenhum módulo foi integrado ao aplicativo ou à branch principal.
