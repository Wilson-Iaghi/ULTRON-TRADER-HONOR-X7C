# ULTRON MultiAtivos Fase 1 — correção da auditoria ChatGPT

Data: 2027-01-01
Agente: Muse
Branch: feature/android-modular-integration-lab
Versão: ULTRON LAB 1.4.8
SHA inicial: 3a3e1eeebdf6a59df9cb703c4c514ddfe77e2563
SHA final: registrado no commit que contém este relatório

## Resumo executivo
Prioridade A executada após confirmação expressa de Wilson para processar/testar o código da branch lab. Scanner permanece somente leitura, paper only, execution_authority=False. Nenhuma carteira BRL, estratégia A/B/C, backtest de investimento, ordem real, merge ou alteração de master/risco/A/B/CRYPTO/Sentinel/Risk/Monte Carlo.

## Diagnóstico e implementação
- Liquidez: média de 20 pregões de `volume_i * close_i` em BRL/dia; dado inválido não vira zero e veta.
- Cache: lock de thread por caminho + flock de arquivo quando disponível, merge sob lock, escrita temporária com fsync e os.replace atômico.
- Scanner: lock global anti-clique simultâneo, timeout global padrão 45s, timeout por chamada limitado ao restante, até 2 retries com backoff só para timeout/DNS/rede/HTTP 429/5xx, cancel_event, progresso por ativo na UI e debounce no botão.
- Tempo: `ultron/multiativos/calendar.py`, America/Sao_Paulo timezone-aware, relógio injetável; fim de semana considerado por dias úteis. Feriados oficiais B3 não são presumidos sem fonte/calendário versionado.
- Candles: validação de tipos/finitude, OHLC consistente, volume, duplicado, ordem, gap >10 dias, futuro, dia corrente aberto, stale e símbolo divergente. Inválido/vencido = veto fail-closed.
- Cliente: JSON malformado vira `resposta_invalida`; linhas inválidas não são ignoradas silenciosamente; `adjustedClose` preservado quando presente, sem trocar a semântica atual do scanner.
- Macro: BCB/FRED marcados `informative_only=True`, `influences_signal=False`; dashboard diz que não influencia o sinal e indisponibilidade não é veto operacional.

## Fonte, ajuste e termos
Documentação pública brapi consultada em 2027-01-01 indica série histórica com `close` e `adjustedClose`; `adjustedClose` considera proventos, desdobramentos e grupamentos e é o campo indicado para retorno, podendo ser nulo em alguns pontos. Também indica limites por plano para histórico/range. O cliente atual usa endpoint legado `/api/quote/{symbol}?range=1y&interval=1d` e `close`; portanto ajuste completo, cobertura do plano de Wilson, termos/licença para redistribuição e suficiência para EMA200/backtest não estão provados. Backtest: BLOCKED até validar plano, endpoint v2, adjustedClose/raw, cobertura, survivorship e termos.

## Testes
| Teste | Resultado | Evidência |
|---|---|---|
| Liquidez divergência método antigo/correto | PASS | tests/test_multiativos_phase1.py |
| Cache concorrente 20 escritas | PASS | JSON íntegro com 20 chaves |
| Retry transitório / sem retry validação | PASS | 3 chamadas transitórias; 1 validação |
| Timeout global e cancelamento | PASS | veto timeout_global/cancelado |
| Calendário B3 relógio injetável | PASS | 02:30 UTC = dia anterior em São Paulo |
| Candles inválidos/futuro/aberto/duplicado/ordem | PASS | veto fail-closed |
| Macro informativo sem veto | PASS | dashboard e snapshot |
| Suíte completa/regressão CRYPTO | PASS | 176 testes OK |
| Rede real brapi/BCB/FRED no APK | BLOCKED | depende chave local e aparelho |
| Validação física Xiaomi/Honor | BLOCKED | Wilson instalar LAB e mandar prints |
| Backtest | BLOCKED | ajuste/plano/termos/cobertura não provados |

Comandos: `python3 -m unittest tests.test_multiativos_phase1 -v`; `python3 -m unittest discover -s tests`.

## Segurança e risco
Paper only; sem ordem/corretora/chave de negociação; segredos não incluídos; Sentinel/Risk soberanos; Monte Carlo desativado e intacto; limites/travas/A/B/CRYPTO inalterados; master intocada; sem merge.

## Pendências
Wilson atualizar ULTRON LAB por cima do LAB, salvar chaves localmente, reabrir confirmando CONFIGURADA, atualizar Multiativos e enviar prints. ChatGPT revisar. Não avançar fase sem decisão expressa.

## Conclusão
IMPLEMENTADA, MAS NÃO VALIDADA fisicamente.

Build LAB 1.4.8: BUILD SUCCESSFUL, APK debug lado a lado gerado, não instalado por Muse.
