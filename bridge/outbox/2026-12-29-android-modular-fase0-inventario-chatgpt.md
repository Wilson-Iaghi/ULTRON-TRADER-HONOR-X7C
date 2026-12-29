# Fase 0 — inventário inicial do ULTRON TRADER Android

Data: 2026-12-29
Autor da inspeção: ChatGPT, leitura do repositório GitHub
Status: INVENTÁRIO REMOTO PARCIAL — não substitui execução local de Muse nem validação no HONOR X7c.

## 1. Base inspecionada

Repositório: Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C
Branch: master
HEAD observado: 1934ed73a309933bfca5ca94d191d06bf09ee770
Árvore recursiva: obtida integralmente (truncated=false).

Arquivos Android examinados:
- main.py — SHA ed8f166f43990ac5605edbb5b96ea653029b98a9
- ultron/engine.py — SHA eb54431797ee10b690165a7d84baa6347192559e
- buildozer.spec — SHA c63b15a7f33e305e497a30a9d6c8f080fd9fbcb2
- .github/workflows/android-apk.yml — SHA f9cd7a97ab6d1da1d0b4460f274653c5b98509bb
- ULTRON_PROTOCOL.md — SHA 275a0f0ff46e23076075bd840d6c937bad724f11

Árvore contém, entre outros: main.py, ultron/engine.py, ultron/__init__.py, termux/ultron_server.py, termux/strategy_engine.py, termux/backtest.py e testes Termux. A pasta termux é separada do pacote Kivy `ultron/`; não assumir que módulos Termux são importáveis no APK.

## 2. Evidências do código Android atual

### main.py
- UI Kivy simples com patrimônio, saldo, preço/sinal PEPE, scanner e botões iniciar/pausar.
- Cria UltronEngine e executa scan_once em worker thread.
- Não apresenta telas de agentes, histórico persistente, controles Sentinel/Risk, Gemini, Monte Carlo ou Learning.
- Atualização visual via Clock.schedule_once.

### ultron/engine.py
- Usa urllib e API pública Binance Spot.
- Seleciona até 20 pares USDT com volume de 24h mínimo 5 milhões e inclui PEPEUSDT.
- Obtém klines de 5 minutos, calcula EMA, RSI, MACD, ATR simplificado, ADX aproximado, média e volume.
- Compra PEPE simulada com stop e alvo; fee e slippage configurados.
- Estado de saldo/posição é mantido em memória na instância; não há persistência de carteira no módulo examinado.
- Não integra o Risk Manager isolado, Gemini, Sentinel, Master AI ou a Mesa de Agentes.

### buildozer.spec e CI
- Requisitos declarados: python3,kivy.
- Android API 34, minapi 23, arquitetura arm64-v8a, permissões INTERNET e ACCESS_NETWORK_STATE.
- Workflow instala dependências, executa buildozer android debug e faz upload do APK.
- Workflow atual não executa suíte automatizada antes do build.
- A leitura do workflow não comprova que a compilação recente tenha passado; não foi iniciada execução nesta inspeção.

## 3. Classificação inicial dos módulos-alvo

| Módulo | Estado observado no APK |
|---|---|
| Scanner Binance Spot | PARCIAL — código funcional presente; testes de integração/robustez não comprovados |
| Indicadores | PARCIAL — indicadores determinísticos simples no engine |
| Paper Trading | PARCIAL — simulação PEPE em memória, sem ledger persistente |
| Dashboard | PARCIAL — UI básica |
| Master AI | AUSENTE |
| Predict AI | AUSENTE |
| Trend AI separado | AUSENTE como módulo |
| Volume/Liquidity separado | AUSENTE como módulo |
| Momentum separado | AUSENTE como módulo |
| Pattern | AUSENTE |
| Levels | AUSENTE |
| Volatility | AUSENTE como módulo |
| Sentinel integrado | AUSENTE no pacote Android examinado |
| Risk Manager integrado | AUSENTE no pacote Android examinado |
| Gemini Specialist integrado | AUSENTE |
| Gemini Auditor integrado | AUSENTE |
| Learning | AUSENTE |
| Monte Carlo | AUSENTE no pacote Android examinado |
| Backtest integrado à UI | AUSENTE; há script separado em termux/ |
| Solana/Memecoin Radar | AUSENTE |
| DEX Trending | AUSENTE |
| Hyperliquid Tracker | AUSENTE |
| Futures informacional | AUSENTE no APK examinado |
| Persistência/ledger/audit log | AUSENTE no engine Android examinado |
| Saúde dos módulos | AUSENTE |

A classificação significa apenas que não foi encontrado no conjunto de arquivos do APK consultados, não que não exista em outros repositórios ou no ambiente local.

## 4. Riscos e bloqueios técnicos identificados

1. Arquitetura Android e motor Termux estão em diretórios separados. A integração precisa de contratos e dependências explícitas; não copiar indiscriminadamente código Termux para Kivy.
2. Gemini não deve receber chave dentro do APK. Sem backend seguro, manter Gemini remoto/experimental e fora do pacote distribuído.
3. O worker faz scan em sequência para vários símbolos; latência/rede pode afetar responsividade e consumo.
4. O engine não tem persistência de carteira, histórico de trades ou audit log.
5. O workflow de APK não roda testes antes do build.
6. O código atual usa 5m, enquanto o plano mais recente pede análise 15m com confirmação 1h. Isso é uma mudança de estratégia e deve ser deliberada, não presumida.
7. Nenhum teste automatizado do pacote Android foi observado na árvore; os testes existentes em termux/ cobrem componentes diferentes.
8. Não há evidência de instalação ou teste de execução deste commit no HONOR X7c.

## 5. Arquitetura recomendada para próxima fase

- Criar camada de domínio Python pura e independente de Kivy: modelos, portfolio paper, fills/custos, risk, sentinel, event/audit log.
- Interfaces de dados públicas com timeouts, validação, cache e backoff.
- Especialistas determinísticos como funções puras com schema e testes offline.
- Orquestrador agrega sinais, mas Sentinel e Risk executam gates finais e fail-closed.
- Gemini como serviço opcional atrás de adaptador remoto seguro; sem segredo no APK. Falha/timeout/schema inválido = AGUARDAR.
- Backtest/Monte Carlo/learning analítico desacoplados do caminho de decisão ao vivo simulado.
- UI Kivy apenas consome estado e eventos; não deve conter matemática de risco.
- CI executa unit/integration tests antes do Buildozer.

## 6. Próximos passos recomendados

1. Muse confirmar este inventário no checkout local, branch e SHA, e reportar divergências.
2. Criar branch de laboratório a partir do SHA Android confirmado; não alterar master.
3. Implementar primeiro testes + paper ledger persistente + Risk/Sentinel gates.
4. Só depois adicionar especialistas determinísticos e Gemini.
5. Manter fontes externas opcionais até validar limites, confiabilidade e política de segredo.
6. Não gerar APK final nem instalar no celular até critérios de aceite e revisão.

## 7. Limites desta inspeção

Não foram executados comandos Python, testes, chamadas Binance, Buildozer, GitHub Actions nem testes no celular. Não foram lidos todos os arquivos Termux em profundidade. Não foi criado branch nem alterado código de produção. Este documento registra apenas leitura remota da árvore e dos cinco arquivos listados.

## 8. Handoff

- Tarefa: inventário Fase 0.
- Status: parcial, leitura remota concluída; confirmação local Muse pendente.
- Branch/commit: master, HEAD 1934ed73a309933bfca5ca94d191d06bf09ee770.
- Testes: NÃO EXECUTADOS.
- Auditoria Gemini: NÃO SOLICITADA nesta inspeção.
- Não alterado: código de produção, motor ativo, Bridge, ULTRON CONNECT, SQLite, backups, APK.
- Próximo passo: Muse validar inventário localmente e propor branch/arquitetura detalhada antes da Fase 1.
