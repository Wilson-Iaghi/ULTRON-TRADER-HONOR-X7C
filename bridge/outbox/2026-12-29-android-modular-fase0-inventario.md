# Fase 0 — Inventário e arquitetura (Android modular)

Data: 2026-12-29. Protocolo seção 7. Somente inventário, sem código,
sem APK, sem merge, sem tocar motor ativo/Bridge/CONNECT.

## Baseline confirmado no GitHub (master)

Raiz: .github/, assets/, bridge/, termux/, ultron/, main.py,
buildozer.spec, build_apk_linux.sh, ULTRON_PROTOCOL.md, READMEs.
Android Kivy (main.py + ultron/engine.py) é separado do motor ativo
Termux (termux/ultron_server.py + strategy_engine.py, faixa A).
Workflow android-apk.yml compila APK debug sem testes automatizados
confirmados nesta fase.

## Classificação dos 27 módulos-alvo (evidência atual)

IMPLEMENTADO (fora do Android, laboratório Termux): Risk Manager
isolado (testes OK, auditoria Gemini APROVADO), veto Sentinel/Risk
protótipo (6 testes), Gemini Specialist protótipo (schema estrito,
chamadas reais), Gemini Auditor via conector com cofre, backtest
com custos (expectancy negativa registrada), scanner público
Binance no motor Termux, paper trading com proteções faixa A.
PARCIAL: Master AI (heurística/score no motor, sem votação de
agentes), especialistas Trend/Pattern/Volatility/Levels como regras
do motor, dashboard Termux, audit log (diário de simulação).
MOCK/NÃO COMPROVADO no Android: Mesa de Agentes, Predict, Volume,
Momentum, Monte Carlo, Learning, Solana Radar, DEX Trending,
Hyperliquid Tracker, Futures informacional, Module Health.
BLOQUEADO sem backend seguro: Gemini dentro do APK (chave nunca no
APK; manter remoto/experimental fora do app).
FORA DE ESCOPO: ordens reais, API privada, modo live.

## Arquitetura proposta

Núcleo puro Python testável (sem rede nos unit tests): contracts,
sentinel, risk_manager, paper_portfolio, audit_log, specialists
determinísticos, master agregador com abstenções. Adaptadores:
binance_public (timeout/retry/rate limit), gemini_remote (opcional,
fora do APK ou via backend autenticado). UI Kivy só exibe estados
reais (ativo/pausado/indisponível/erro/mock/experimental).
Persistência local reconciliável; paper-only por código e config.

## Dependências e limites

Python3+Kivy (buildozer), API 34/min 23/arm64. Rede apenas endpoints
públicos identificados; sem scraping frágil. Testes antes do build
no CI. Branch de laboratório feature/android-modular-integration-lab
a criar na Fase 1 com SHA base registrado; PR draft, sem merge.

## Handoff seção 7

1. Tarefa: Fase 0 inventário Android modular.
2. Status: concluída (inventário); implementação aguardando revisão.
3. Arquivos: somente este relatório.
4. Branch/commit: master, relatório; SHA base a registrar na Fase 1.
5. Comandos: leitura da inbox e da árvore do repositório via GitHub.
6. Testes: NÃO EXECUTADO nesta fase (inventário); suíte Termux
   conhecida 52 OK de relatórios anteriores.
7. Findings: Android atual não comprova Mesa/Gemini/Sentinel/Risk;
   módulos reais vivem no laboratório Termux.
8. Auditoria Gemini: não solicitada na Fase 0.
9. Não alterado: motor ativo, Bridge, CONNECT, SQLite, backups, APK.
10. Próximo passo: revisão do ChatGPT; Fase 1 núcleo seguro em
    branch de laboratório com CI de testes antes do build.
11. Seção 3: inventário entregue; 27 módulos classificados com
    evidência; Gemini no APK bloqueado sem backend seguro.
