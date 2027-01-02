# Implementacao incremental modulos tres robos — ULTRON

- Data: 2027-01-02
- Agente: Muse (engenharia/coordenacao)
- Branch: `feature/android-modular-integration-lab`
- HEAD remoto consultado: `fb1681c152d7a2e84ade9223c2432322cd03e120`
- Versao app: ULTRON LAB2 1.5.2 (paper only)
- Revisao solicitada: ChatGPT (arquitetura/auditoria) + Gemini/equipe consultiva
- Autoridade final: Wilson

## Entregue nesta etapa

- Auditoria/mapa dos 14 modulos + matriz de situacao (bridge/outbox).
- Fase 2 isolada: `ultron/intelligence/trend.py` (Trend),
  `zones.py` (Price Zones), `candles.py` (Candle Intelligence,
  experimento sem MHI/binarias/martingale), `timing.py`
  (Market Timing candle fechado/fresco). Todos consultivos,
  `execution_authority=False`, sem integracao no motor/entradas.
- Crash LAB2 ao tocar Iniciar: causa raiz confirmada no APK —
  servico sem `android:foregroundServiceType` no manifesto gerado;
  Android 14/targetSdk34 lanca MissingForegroundServiceTypeException.
  Correcao 1.5.2: SDK>=34 nao inicia servico foreground; fallback
  thread no processo (monitoramento com app aberto, status honesto).
  Servico em segundo plano Android 14 segue BLOCKED ate o manifesto
  declarar o tipo (template p4a atual nao emite).
- Emojis quebrados (caixas no print): fonte padrao Kivy/Roboto sem
  glifos de emoji. Rotulos/titulos sem emoji e
  `normalize_display_text` remove pictogramas do texto dinamico.
- Versao LAB2 1.5.2, pacote `org.ultron.honorx7c.ultronlab2`.

## Arquivos

`main.py`, `ultron/dashboard_tabs.py`, `ultron/layout_text.py`,
`ultron/intelligence/*`, `tests/test_intelligence_modules.py`,
`tests/test_dashboard_tabs.py`, `tests/test_side_by_side_package.py`,
`buildozer.spec`, relatorios bridge/outbox, `bridge/STATUS.md`.
Logo PNG binaria nao vai no snapshot GitHub (limitacao conector);
APK/ZIP entregues a Wilson fora do repo.

## Testes

| Teste | Resultado | Evidencia |
|---|---|---|
| Suite completa | PASS | 201 testes OK |
| Novos inteligencia/crash/emoji | PASS | 6 testes em `tests/test_intelligence_modules.py` |
| Build APK 1.5.2 | BLOCKED/PENDENTE | Ver relatorio de entrega ao Wilson |
| Validacao fisica | BLOCKED | Wilson: Iniciar nao fecha, abas sem caixas, prints |
| Revisao ChatGPT/equipe | BLOCKED | Aguardando parecer na ponte |

## Limitacoes/riscos

- Sem servico foreground no Android 14 nesta versao: fechar o app
  pausa a coleta (desejo persistido retoma ao reabrir).
- Modulos inteligencia nao integrados ao motor: nenhum efeito em
  entradas simuladas ate ablation OOS + aprovacao Wilson.
- Estrategia cripto segue negativa apos custos; backtest
  Multiativos reprovado para dinheiro real. Nada de ordem real.

## Seguranca

Paper only, Sentinel/Risk soberanos, Monte Carlo desativado, risco
inalterado, sem merge/master, sem segredos, sem codigo de terceiro.

## Conclusao

IMPLEMENTADA, MAS NAO VALIDADA fisicamente.
