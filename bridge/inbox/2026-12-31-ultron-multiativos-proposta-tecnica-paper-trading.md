# Tarefa para Muse — ULTRON MULTIATIVOS: proposta técnica e protocolo de Paper Trading

**Data:** 31/12/2026  
**Destino:** branch `feature/android-modular-integration-lab`  
**Tipo:** análise técnica, planejamento e especificação — NÃO implementar nesta etapa  
**Prioridade:** alta  
**Solicitante / autoridade final:** Wilson

## 1. Decisões aprovadas por Wilson

- Estilo: **HYBRID** — combinar análise técnica, quantitativa e fundamentalista.
- Universo: **ALL** — projetar cobertura para todas as classes abaixo, com implantação e validação faseadas.
- Prioridade: **RETURN** — otimizar retorno líquido ajustado aos custos, sem relaxar controles de risco ou segurança.
- O MultiAtivos será uma seção do dashboard/app atual nesta primeira etapa; eventual app separado poderá ser avaliado futuramente.
- Carteira simulada independente em **BRL**, separada das carteiras CRYPTO A/B.

## 2. Classes e escopo

Projetar suporte modular para:
1. Ações B3.
2. ETFs.
3. FIIs (tijolo, papel, híbridos e FoF).
4. Commodities (diferenciar spot, futuros e ETFs; não presumir equivalência).
5. Índices e moedas (instrumentos de acompanhamento quando não houver veículo negociável adequado).
6. Renda fixa/Tesouro e curvas de juros.

Cobertura ALL é objetivo arquitetural, não autorização para ativar todas as classes de uma vez. A primeira validação deverá priorizar ações e ETFs B3; depois FIIs; em seguida commodities, índices/moedas e renda fixa.

## 3. Arquitetura proposta para avaliação

Criar seção MULTIATIVOS isolada no dashboard atual, preservando CRYPTO. Avaliar módulos independentes:
- Scanner/universo e cadastro de instrumentos;
- adaptadores de fontes de dados e validação de qualidade;
- motor de estratégias;
- análise fundamentalista por classe;
- carteira/simulador BRL;
- backtest e walk-forward;
- monitor de mercado e custos;
- relatórios, métricas e auditoria;
- integração consultiva com Central Multi-IA.

A Central Multi-IA apenas analisa/aconselha. Não recebe autoridade de execução nem pode alterar parâmetros de risco, contornar vetos ou acionar ordens.

## 4. Estratégias concorrentes a especificar

Desenhar e comparar três modelos independentes:
- **A — Trend:** EMA 50/200, SuperTrend, RSI e ATR; justificar timeframes e regras por classe.
- **B — Factors:** Value, Quality, Momentum e Low Volatility, com fatores e dados adequados a cada classe.
- **C — Hybrid:** fatores/fundamentos + confirmação de tendência + filtro de volatilidade.

Adaptações obrigatórias:
- Ações: fatores e tendência, com dados ajustados a eventos corporativos.
- ETFs: trend/momentum, custos, tracking e características do produto.
- FIIs: análise fundamentalista separada (qualidade de ativos/devedores, vacância, inadimplência, contratos, gestão, diversificação, DY, P/VP, liquidez e endividamento); DY/P/VP não são gatilhos isolados.
- Commodities: momentum; term structure somente com série de futuros adequada e documentação da metodologia.
- Índices/moedas: distinguir indicador de mercado de instrumento efetivamente negociável.
- Renda fixa: curva de juros, duration, vencimento, inflação e marcação a mercado.

A prioridade RETURN deve significar avaliação de retorno **líquido** e robusto; não maximizar lucro bruto nem eliminar filtros de risco. Não definir pesos finais de score sem método de calibração e validação fora da amostra.

## 5. Dados e fontes

Avaliar cobertura, frequência, atraso, qualidade, licença, custo, estabilidade e disponibilidade histórica das fontes:
- B3;
- CVM (especialmente dados públicos de FIIs);
- Tesouro Transparente;
- ANBIMA (curvas e dados sujeitos às condições de acesso);
- provedores adicionais, apenas após análise de termos/licenciamento.

Não construir scraper nem automatizar coleta onde termos/licenças proíbam ou restrinjam o uso. Identificar fonte, timestamp, timezone, atraso, ajustes, campos ausentes e política de atualização por instrumento.

Dados ausentes, inválidos ou vencidos devem bloquear novos sinais. Evitar misturar preços spot, futuros, índices e ETFs sem modelagem explícita.

## 6. Carteira e isolamento

- Carteira MultiAtivos simulada em BRL, com saldo inicial configurável; não presumir valor.
- Contabilidade, posições, histórico, custos e métricas independentes do CRYPTO.
- Não copiar automaticamente limites de risco de CRYPTO; propor controles próprios em documento separado, sem ativá-los nem alterar qualquer limite atual.
- Modelar spread, slippage, taxas, emolumentos, custos de fundos, proventos e tributação aproximada quando aplicável.
- Não simular compra direta de índices/FX sem instrumento definido e fonte adequada.

## 7. Protocolo de testes proposto

### Fase 0 — Segurança e isolamento
Verificar separação de carteira, ausência de rotas de ordens reais, ausência de chaves de corretora, preservação do CRYPTO, Sentinel/Risk soberanos e fail-closed. Monte Carlo deve continuar desativado e preservado.

### Fase 1 — Dados e scanner
Testar dados ausentes/vencidos/inconsistentes, baixa liquidez, spread excessivo, eventos corporativos, histórico insuficiente, falhas de conexão e limites/licenças das fontes. Cada caso deve ter evidência e resultado PASS/FAIL/BLOCKED.

### Fase 2 — Backtest comparativo
Comparar A/B/C com mesmo universo, período, custos, benchmark e regras de avaliação. Separar treino, validação e teste final; aplicar walk-forward; evitar look-ahead, survivorship e overfitting; incluir custos, proventos e ajustes pertinentes. Medir retorno líquido, CAGR quando aplicável, drawdown máximo, Sharpe, Sortino, acerto, payoff, turnover, custos, exposição e estabilidade por período/regime. Incluir ablation e benchmarks adequados. Congelar critérios antes de abrir o teste final.

### Fase 3 — Paper Trading paralelo
Executar A/B/C como carteiras/sleeves simulados isolados, sem ordens reais. Janela inicial proposta: 60 dias úteis, condicionada à qualidade dos dados e oportunidades. Amostra de referência: 100 operações por modelo, quando viável; abaixo disso, declarar INCONCLUSIVE, não PASS. Registrar sinais, entradas/saídas simuladas, custos, vetos, dados e versões.

### Fase 4 — Estresse
Testar queda abrupta, volatilidade alta, gaps, spreads altos, correlação crescente, dados vencidos, falha de provedor/IA, reinicialização e persistência. Qualquer falha de dados ou segurança deve resultar em abstenção/bloqueio.

### Fase 5 — Auditoria
Relatório reprodutível com commit, versão, parâmetros, fontes, períodos, amostra, métricas líquidas, custos, drawdown, falhas, resultados OOS, logs de veto e pareceres. Estados válidos: PASS, FAIL, BLOCKED ou INCONCLUSIVE. Não declarar aprovação com evidência insuficiente.

## 8. Invariantes de segurança — não negociar

1. PAPER TRADING exclusivamente; sem ordens reais.
2. Sem chaves de corretora ou negociação no APK, repositório ou logs.
3. Não alterar master; trabalhar somente na branch de laboratório autorizada.
4. Não alterar CRYPTO, carteiras A/B nem seus limites.
5. Não alterar limites de risco existentes.
6. Monte Carlo permanece desativado; não apagar arquivos/módulo.
7. Sentinel e Risk Manager permanecem soberanos e fail-closed.
8. Falha, timeout, dado vencido ou resposta inválida bloqueia entrada.
9. Multi-IA é consultiva e não possui autoridade operacional.
10. Nenhum merge, release, instalação ou publicação de APK nesta tarefa.

## 9. Entregáveis solicitados ao Muse

Antes de qualquer implementação, publicar um relatório em `bridge/outbox` contendo:
- diagrama de arquitetura e fronteiras entre CRYPTO/MULTIATIVOS;
- estrutura de módulos e contratos/interfaces propostos;
- matriz classe × estratégia × fonte de dados × timeframe × custos;
- inventário de fontes com limitações/licenças/atraso;
- metodologia de score e comparação A/B/C, com parâmetros ainda não decididos explicitamente marcados;
- desenho da carteira BRL e proposta de controles próprios, sem ativação;
- plano de testes por fase, casos, critérios de aceite e evidências necessárias;
- riscos técnicos, financeiros, de dados, segurança e manutenção;
- dependências e sequência de implementação;
- pontos que exigem decisão expressa de Wilson.

Separar claramente: implementado, apenas proposto, testado e não testado. Não alegar execução de testes que não foram rodados.

## 10. Distribuição de responsabilidades

- **Muse:** coordenar análise técnica, levantar dependências, redigir especificação e plano de testes; não implementar sem autorização posterior.
- **ChatGPT:** revisar arquitetura, metodologia, riscos, critérios e consistência documental.
- **Gemini:** auditoria independente quando disponível; registrar indisponibilidade sem simular parecer.
- **OpenRouter/Groq:** opiniões complementares, identificadas por provedor/modelo e sem autoridade de aprovação.
- **Wilson:** aprovar escopo final, parâmetros, implementação e qualquer avanço de fase.

## 11. Resposta esperada

Confirmar recebimento da tarefa, apontar dúvidas e apresentar o relatório técnico. Não modificar código operacional, parâmetros, branches protegidas ou configuração de risco. Aguardar aprovação expressa de Wilson antes de iniciar implementação.
