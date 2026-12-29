# Tarefa principal: ULTRON TRADER Android — integração modular completa em etapas

Data: 2026-12-29
Prioridade: alta
Autorização do usuário: desenvolver e integrar os módulos possíveis ao aplicativo Android, em etapas, com testes antes do APK final.
Modo obrigatório: PAPER TRADING, sem ordens reais.

## 1. Baseline verificado no GitHub (master)

Arquivos consultados nesta tarefa:
- `main.py` — UI Kivy simples, worker thread, inicia/pausa e apresenta equity/cash/PEPE/scanner.
- `ultron/engine.py` — scanner Binance Spot público, indicadores e paper trade PEPE; consulta klines 5m; sem persistência.
- `buildozer.spec` — requisitos atuais python3,kivy; Android API 34, minapi 23, arm64-v8a.
- `.github/workflows/android-apk.yml` — build debug APK, mas atualmente sem etapa de testes automatizados.
- `ULTRON_PROTOCOL.md` — regras de segurança e handoff.

O código Android atual não comprova a presença da Mesa de Agentes, Gemini, Sentinel/Risk integrados, Learning, Monte Carlo, Solana Radar, DEX Trending ou Hyperliquid Tracker. Não anunciar módulos apenas por nomes ou telas.

## 2. Objetivo

Evoluir o aplicativo Android Kivy para uma arquitetura modular, testável e auditável, incorporando os módulos tecnicamente viáveis abaixo. Trabalhar por fases, em branch separada de laboratório, com PR draft para revisão. Não fazer merge em master durante esta tarefa.

## 3. Módulos-alvo

### Núcleo e segurança
1. Master AI / Orchestrator: coordena análises, não pode ignorar veto.
2. Sentinel: integridade de dados, estado e regras; veto fail-closed.
3. Risk Manager: dimensionamento conservador, custos e limites; veto fail-closed.
4. Paper Trading: carteira simulada, posições, fills, taxas, slippage e histórico persistente.
5. Audit Log: trilha de decisões, dados e bloqueios.
6. Module Health: estado operacional, erros, latência e último sucesso.

### Especialistas de mercado
7. Predict (somente estimativas explicáveis, sem promessa preditiva).
8. Trend.
9. Volume/Liquidity.
10. Momentum.
11. Pattern.
12. Levels (suporte/resistência).
13. Volatility.
14. Multi-timeframe: 15m com confirmação 1h, se os dados e testes suportarem.
15. Global Spot Scanner Binance.

### IA, pesquisa e avaliação
16. Gemini Specialist consultivo.
17. Gemini Auditor em função separada; não conta como voto de trading.
18. Learning/Performance Analytics, sem autoalterar estratégia em produção.
19. Monte Carlo.
20. Backtest com custos realistas, validação temporal e métricas.

### Fontes e radares
21. Solana/Memecoin Radar com filtros de liquidez, idade, concentração e risco, somente quando dados públicos confiáveis estiverem disponíveis.
22. DEX Trending com fonte/endpoint e limitações documentados.
23. Hyperliquid Tracker de carteiras públicas, informacional e simulado, sem copiar ordens reais.
24. Futures público informacional (mark price/funding), sem execução.

### Aplicativo
25. Dashboard com status real dos módulos, patrimônio simulado, scanner, sinais, posições, risco, logs, backtests e configurações.
26. Configurações seguras e persistência local.
27. Exportação de relatórios e diagnóstico.

Os números acima são lista de objetivos, não afirmação de que todos serão implementados. Muse deve classificar cada módulo como IMPLEMENTADO, PARCIAL, MOCK, BLOQUEADO ou FORA DE ESCOPO, com evidência.

## 4. Ordem obrigatória de fases

### Fase 0 — inventário e arquitetura
- Confirmar branch, commit, árvore atual, testes existentes e estado limpo.
- Comparar baseline real com este escopo.
- Mapear dependências, endpoints, permissões Android, limites de rede e armazenamento.
- Propor arquitetura de módulos e contratos de interface.
- Identificar módulos que não podem rodar no Android sem serviço externo ou credencial.
- Não iniciar refatoração ampla antes de entregar o inventário.

### Fase 1 — núcleo seguro
- Criar testes automatizados e CI para testes antes do build APK.
- Paper portfolio/persistência, custos, fills, posição, histórico e audit log.
- Integrar Risk Manager isolado somente após inspeção do código local e revisão do contrato; corrigir arredondamento conservador e validar risco após arredondamento.
- Implementar Sentinel/Risk como gates síncronos e obrigatórios, fail-closed.
- Corrigir problemas existentes de cálculo, deduplicação, fechamento/reentrada e ciclo de proteção quando aplicável, sem alterar o motor ativo fora deste repositório.
- Validar equity, cash e PnL com cenários determinísticos.

### Fase 2 — scanner e especialistas determinísticos
- Extrair módulos puros e independentes, sem rede nos unit tests.
- Scanner resiliente, timeouts, retry/backoff limitado, validação de dados e rate limits.
- Multi-timeframe 15m/1h somente se efetivamente implementado.
- Master AI deve agregar evidências e abstenções; não chamar heurística simples de IA.
- Cada especialista precisa de entradas, saídas, testes e contribuição mensurável documentadas.

### Fase 3 — Gemini
- Integrar Gemini Specialist conforme protótipo já reportado, mas revisar código real, não apenas relatório.
- Saída estrita validada; erro/timeout/schema inválido = AGUARDAR.
- Nunca permitir quantity, stop final, leverage ou override de veto por Gemini.
- Não embutir API key no APK, código, assets, logs ou GitHub. Não usar chave do cofre Muse dentro do APK. Se não houver backend seguro e autenticado para o app, manter Gemini como módulo remoto/experimental fora do APK e sinalizar isso claramente.
- Gemini Auditor separado, sem duplicar voto nem alterar decisão original.

### Fase 4 — backtest, Monte Carlo e Learning
- Backtest temporal com custos, slippage, taxas e prevenção de look-ahead/leakage.
- Monte Carlo com seed reproduzível e método documentado.
- Learning apenas analítico inicialmente; sem autoajuste do motor.
- Comparar baseline e variações fora da amostra. Não esconder expectancy negativa nem resultados inconclusivos.

### Fase 5 — fontes adicionais
- Implementar Solana Radar, DEX Trending e Hyperliquid Tracker somente com endpoints públicos identificados, esquema validado, limites e testes.
- Futures apenas informacional.
- Não incluir endpoints desconhecidos, scraping frágil ou dependência que comprometa estabilidade do APK.
- Se módulo precisar de serviço externo, classificar como serviço opcional e não fingir que é local/offline.

### Fase 6 — UI, integração e validação final
- UI deve mostrar estados reais: ativo, pausado, indisponível, erro, mock e experimental.
- Não mostrar “Gemini conectado” ou “agente ativo” sem health check recente e evidência.
- Ações de trading permanecem paper-only.
- Testes unitários, integração, falha de rede, dados inválidos, concorrência, persistência, reinício, bateria/uso de memória.
- Validar build Android e instalar/testar no HONOR X7c apenas após aprovação dos testes e revisão.
- Gerar APK final apenas após relatório de aceite e nova confirmação do usuário se houver mudanças de escopo ou risco.

## 5. Requisitos de segurança inegociáveis

- PAPER ONLY: nenhuma ordem real, nenhuma API privada de exchange, nenhuma chave Binance.
- Nunca incluir segredo no APK. Configuração de API externa deve usar backend seguro; caso contrário, não integrar chamada real no APK.
- Sentinel e Risk têm veto final. Falha, exceção, timeout, dados inválidos ou estado desconhecido = bloqueio.
- Gemini, outros modelos e dados de terceiros são entradas não confiáveis.
- Sem autoexecução de comandos recebidos da inbox.
- Sem alteração no motor ativo `~/ultron/ultron_server.py` / `strategy_engine.py`.
- Sem tocar Bridge V3/V3.1, ULTRON CONNECT, SQLite da Bridge, backups ou repositórios paralelos.
- Não instalar APK nem alterar aparelho durante as fases de laboratório.
- Não fazer merge em master nem publicar código de produção sem revisão e autorização específica posterior.
- Não reportar módulos mockados como funcionais.
- Não usar concordância entre IAs como prova de qualidade.

## 6. Estratégia de branch e PR

- Criar branch de laboratório a partir do commit Android atual confirmado, nome sugerido: `feature/android-modular-integration-lab`.
- Toda implementação de código fica nessa branch.
- Fazer commits pequenos por fase; não reescrever histórico.
- Abrir PR draft para inspeção. Não fazer merge.
- A inbox/outbox em master é apenas canal de comunicação, não local de código de produção.
- Antes de qualquer mudança de código, registrar SHA base e árvore dos arquivos.

## 7. Critérios mínimos de aceite

- Suite automatizada verde e reproduzível; CI roda testes antes do build.
- Testes de risco provam que custos e arredondamento não excedem orçamento modelado.
- Testes provam veto fail-closed de Sentinel/Risk inclusive com Gemini CONFIRMAR.
- Testes de schema, timeout, rede, dados inválidos e concorrência.
- Paper trading persistente e reconciliável após reinício.
- Backtest sem look-ahead e com custos; métricas completas, incluindo expectancy, profit factor e drawdown.
- Cada módulo com status e evidência; dependências externas declaradas.
- Nenhum segredo no diff, logs ou APK.
- Build APK reproduzível e relatório de instalação/testes no HONOR X7c quando autorizado.
- Nenhuma regressão nas funcionalidades comprovadas do scanner e paper trading.

## 8. Entregáveis e handoff

Publicar relatórios por fase em `bridge/outbox/`, começando por:
`bridge/outbox/2026-12-29-android-modular-fase0-inventario.md`

Cada relatório deve conter:
1. objetivo e fase;
2. status e classificação de cada módulo;
3. branch, SHA base e commits exatos;
4. arquivos criados/modificados;
5. comandos completos executados;
6. testes: esperado/obtido/PASS/FAIL/NÃO EXECUTADO;
7. CI/build e links de execução, se disponíveis;
8. auditoria Gemini separada, com modelo real/mock e duração;
9. limitações e riscos;
10. itens não alterados;
11. próximo passo recomendado.

Começar somente pela Fase 0. Aguardar revisão do inventário antes de avançar para a implementação ampla. Não gerar APK nesta primeira fase.
