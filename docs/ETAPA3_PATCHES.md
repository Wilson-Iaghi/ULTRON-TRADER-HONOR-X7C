# ULTRON — Etapa 3 (patches 2–7), paper trading apenas

Data: 2026-12-30. Base: 1.4.2 local auditada na Etapa 2. Sem push,
sem APK nesta etapa. Backup prévio fora do repo em
`~/workspace/ultron-trader/backups/repo-etapa3-20261230-193839`.

2. Escritor único tela×serviço: flock entre processos
   (`ultron/file_lock.py`), `runtime_state` com campos do usuário x
   serviço e generation monotônica; flush velho recarrega em vez de
   apagar posição; mutação velha é recusada (StaleStateError).
3. Saída só por candle posterior à entrada (`entry_candle_id`), gap
   abaixo do stop executa na abertura; frescor pelo close_time do
   candle (`ultron/candle_quality.py`): antigo/futuro/gap/duplicado/
   fora de ordem/OHLC inválido rejeita o símbolo no ciclo.
4. Última porta de risco em `ABPortfolios.open_position`, sob lock:
   finitude, sizing positivo/consistente, stop<entry<target, teto de
   valor 20%, risco por operação, teto agregado A/B e caixa.
   Rejeição não toca o caixa.
5. Batch por ciclo (A/B e oportunidades gravam 1×/ciclo), dedupe de
   bloqueios repetidos, rotação de audit (1000) e oportunidades
   (200, abertas nunca removidas), wake lock com timeout de 15 min
   renovado por ciclo e liberado ao sair.
6. `android.allow_backup = False`, artefato release e
   `build_apk_linux.sh release` (não-debug exige keystore do Wilson;
   sem ela o build local segue debug e não deve ser distribuído).
   Botão APAGAR CHAVES + `delete_credentials()`. LIMITAÇÃO: sem
   Android Keystore nesta fase, chave de IA segue em texto puro no
   sandbox privado 0600, sem backup — aviso na tela.
7. Backtest do motor vivo A/B (`backtest_ab.py`,
   `ultron/backtest_live.py`): mesma lógica de sinal/sizing/tetos,
   dados públicos congelados com SHA-256 em `backtest_cache/`,
   taxas/slippage/gap, sem look-ahead, walk-forward treino/validação,
   métricas A e B separadas. `termux/backtest.py` rotulado LEGADO.

## Pendências de Wilson (comportamento atual seguro mantido)
- Trava diária: decisão posterior de Wilson em 2026-12-30, coleta temporária em 100% da referência do dia por carteira, demais controles ativos.
- Cooldown pós-STOP: segue sem cooldown (não decidido).
- A≈B pelo teto de valor 20%: segue igual (não decidido) — o
  backtest confirmou A e B idênticas no período congelado.
- Abstenção de IA: segue consultiva, não bloqueia (não decidido).
- Boot receiver: segue sem receiver; religa ao abrir o app.
- Keystore de assinatura release e Android Keystore p/ chaves de IA.
- Validação física no Xiaomi/HONOR (segundo plano/bateria/reboot).

## Testes
Suíte antes: 109 OK. Depois: 130 OK
(`python3 -m unittest discover -s tests`), incluindo
`tests/test_etapa3.py` (21 regressões). Backtest com dados públicos
congelados: validação negativa em A e B (ver
`backtest_cache/relatorio-backtest-ab.md`) — estratégia NÃO validada,
dinheiro real fora de questão. Monte Carlo desativado.
