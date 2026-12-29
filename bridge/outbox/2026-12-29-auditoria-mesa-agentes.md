# Relatório: auditoria da Mesa de Agentes ULTRON

Status geral: PARCIAL — a Mesa existe como heurísticas exibidas em
dashboard em branches/PRs do repositório ULTRON-TRADER-ANDROID; não
há evidência de agentes autônomos integrados ao motor Termux que roda
no celular, nem de votação consolidando decisão de entrada.

## Evidências inspecionadas em 2026-12-29

- HONOR repo (master): nenhum código de agentes/Mesa/Monte Carlo;
  motor é strategy_engine.py (padrões + EMA + score) e proteções.
- ANDROID repo: PRs abertas em cadeia (todas draft): #4 agent engine/
  consenso híbrido, #6 fundação de dez módulos de IA, #7 décimo
  primeiro módulo Monte Carlo, #8 polish da aba Intelligence, #9-#12
  Backtest PRO/scanner/validação/diagnósticos. PR #5 fechada.
- Busca de código: "Sentinel" aparece em MainActivity.java como
  função de exibição (integridade: candles>=30, preço>0) gerando
  NEUTRO/BLOCK na tela; "MonteCarlo" sem resultados na branch padrão
  (vive na branch da PR #7).

## Matriz (Master + 11)

| Componente | Estado real | Evidência |
|---|---|---|
| Master | PARCIAL | consenso descrito na PR #4, sem prova de coleta de votos decidindo entrada no motor Termux |
| Predict/Trend/Volume/Momentum/Pattern/Levels | PARCIAL | heurísticas de exibição no dashboard (PR #6/#8); motor real usa EMA/padrões/score próprios |
| Volatility | APROVADO como regra | veto ATR>1.5x existe no motor e é testado; não é agente |
| Sentinel | PARCIAL | checagem de integridade na tela; veto efetivo no motor é por dados inválidos, sem teste de veto da Mesa |
| Risk | APROVADO como regra | travas diária/semanal, drawdown, custo/stop testados no motor; não é agente |
| Learning | PENDENTE | sem evidência de treino/validação/teste sem vazamento; não alegar aprendizado |
| Monte Carlo | PENDENTE | PR #7 draft, sem CI/APK validados nesta auditoria |

## Testes executados nesta auditoria (máquina do Muse)

- Suíte do projeto Termux: 32 testes OK (inclui proteções/vetos do
  motor). Nenhum teste da Mesa executado: código está em branches
  draft do outro repositório, fora do escopo de push autorizado.
- Backtests negativos mantidos sem reinterpretar: 15m -0,107R,
  1h -0,043R. Paper trading apenas.

## Plano incremental proposto (menor passo seguro primeiro)

1. Trazer UM agente (Sentinel) para o motor Termux como função pura
   com saída estruturada e teste de veto: dados inválidos => nenhuma
   entrada simulada, mesmo com score alto. Critério: teste automatizado.
2. Master mínima: coleta votos estruturados, empate/ausência/erro de
   agente tratados, decisão registrada no diário. Testes de votação.
3. Monte Carlo offline com semente fixa sobre o diário/backtest,
   premissas documentadas, nunca como previsão. Teste de reprodução.
4. Learning só com separação treino/validação/teste e registro no
   LEDGER; sem isso, permanece PENDENTE.

Nada publicado de código; este relatório é o entregável. Bridge
V3/V3.1, SQLite e backups intocados; nada instalado no celular.
