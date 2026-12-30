# ULTRON TRADER — Auditoria completa Etapa 2

Data: 2026-12-30. Coordenação: Muse. Skills oficiais: ULTRON BACKTEST, ULTRON QUANT TESTING, ULTRON MARKET DATA, ULTRON ANDROID SERVICES, ULTRON SECURITY AUDIT. Autorização: Wilson, Etapa 2, somente leitura, antes de funcionalidade nova.

## Resumo

Auditoria somente leitura concluída nas frentes acessíveis. Código vigente auditado: 1.4.2 em `build-lab/repo/` local; branch oficial de laboratório `feature/android-modular-integration-lab` (1.1.3 local); dashboard 1.1.5; fase2. Divergência relevante: a 1.4.2 local está em grande parte não commitada e não corresponde às árvores nomeadas. Nenhum segredo real, chave de negociação ou endpoint de ordem foi encontrado. Paper trading e dados públicos Binance confirmados no caminho auditado. Monte Carlo ausente no Python/HONOR, presente em PRs draft da frente Java.

**Conclusão classificada: AUDITADO — NÃO APROVADO PARA FUNCIONALIDADE NOVA.** Corrigir críticos antes de evoluir. Dinheiro real continua fora de questão; estratégia sem validação válida do motor vivo.

## Diagnóstico por severidade

### Críticos
1. **Saída usa candle anterior à entrada** (`build-lab/repo/ultron/engine.py:461-488,623`): stop/alvo testados no candle fechado pré-entrada; sonda reproduziu compra e STOP no mesmo candle. PnL não mede a estratégia. Correção: `entry_candle_id`, saída só em candle posterior, gap pior que stop/alvo. Responsável: Muse, revisão ChatGPT. Critério: regressão mesmo candle não fecha; gap sai pior.
2. **`open_position` aceita sizing inválido** (`ultron/ab_trading.py:263-321`): sonda com custo/quantidade/perda negativos aceita, caixa 50→60 USDT. Tetos são convenção do chamador. Correção: revalidar finitude/sinal/stop<entry<target/risco/custo 20% na última porta. Critério: sizing adulterado rejeitado sem tocar caixa.
3. **Backtest não valida a estratégia viva A/B** (`termux/backtest.py`, `strategy_engine.py`): outra estratégia, long/short, 15m, risco 1%; vivo é score 6/6, 5m, long, A/B. Correção: rotular legado e criar backtest do motor vivo com mesmos sinal/sizing/tetos, dados congelados, walk-forward. Critério: relatório A/B separado reproduzível.
4. **Corrida tela×serviço apaga operação** (`main.py:681-685,854-861`, `service_main.py:53-57`): dois engines gravam mesmos arquivos sem trava comum; sonda confirmou posição apagada por flush velho. Correção: escritor único, tela só lê quando serviço ligado. Critério: teste dois processos preserva posição/caixa/auditoria.
5. **Pausa pode ser desfeita** (`ultron/runtime_state.py:98-101`): ler-modificar-gravar sem lock; serviço salva estado velho e `desired_running` volta a True. Correção: lock curto, serviço grava só campos próprios, conferir generation. Critério: interleaving pausa×ciclo mantém pausado.
6. **Frescor sem timestamp do candle** (`ultron/engine.py:45-53,591,646-652`): 90s mede relógio local; sonda aceitou candles de 2020. Viola dado vencido bloqueia entrada. Correção: validar close_time, alinhamento, gaps/duplicados, OHLC finitos. Critério: candle velho/futuro/gap bloqueia.
7. **Gravação excessiva por ciclo** (`engine.py:627-631`, `opportunities.py:75-100`): arquivo inteiro por símbolo, eventos repetidos, sem rotação, IA todo ciclo, wake lock sem timeout. Risco bateria/HyperOS matar serviço. Correção: batch 1×/ciclo, deduplicar bloqueio, rotação, IA com sinal novo, timeout. Critério: ≤3 gravações/ciclo e noite física medida.

### Altos
- **APK debug + allowBackup** com chaves de IA em texto puro no sandbox; sem apagar/rotação de chave. Correção: build não-debug, allow_backup=False, keystore fora do Git, botão apagar chaves; Android Keystore depois. Critério: manifesto debuggable=false/allowBackup=false.
- **Monte Carlo em PRs draft Java #7/#8/#10** com merge limpo em pilha, contra regra desativado. Correção: bloquear pilha/flag desligada. Critério: código executável padrão sem Monte Carlo.
- **Divergência de frentes/branches**: 1.1.3/1.1.5/1.4.2 não commitada, PRs empilhados defasados, sem PR lab→master. Correção: fonte única declarada, congelar demais, atualizar bases. Critério: diretório=branch=APK com hash.
- **Trava diária efetiva 1,50 USDT (3%)**, não 15%, e roll_day só no boot em UTC. Wilson decide trava; corrigir passagem e virada por ciclo em America/Fortaleza.
- **Sem cooldown** pós-STOP, reentrada no mesmo ciclo. Wilson define valor.
- **A≈B** pelo teto de valor 20% com stop apertado; teto agregado A inalcançável; score proporcional é código morto porque entrada exige 6/6. Wilson decide parâmetros.
- **Abstenção IA não bloqueia**; IA consultiva pós-scan. Wilson confirma semântica; Sentinel/Risk fail-closed confirmado.
- **Equity/risco defasados e TOCTOU** nos tetos A/B; checagens fora do lock. Correção: marcação a mercado e checagem dentro da mutação.
- **Sem catch-up de saídas** após downtime; posição inelegível presa; virada de dia não ocorre em serviço contínuo; trava de ciclo 600s sem heartbeat; UI afirma monitorando sem prova de vida; crash-loop silencioso/FGS zumbi; foregroundServiceType só no manifesto gerado; validação rasa de restauração e oportunidades zera em silêncio.

### Médios
Repo HONOR público sem .gitignore/LICENSE com logs/bridge; dependências sem pin/lockfile e CI não reproduzível; APK empacota tests/termux; wake lock sem timeout; erro de IA pode expor detalhe, modelo sem quote na URL, TLS inconsistente OpenRouter; .bak não atômico; mutação parcial sem rollback; pausa não imediata; scanner aceita spread desconhecido/cache eterno/NaN; rede sem teto de leitura e Retry-After HTTP-date; exportação não é backup A/B; bateria só texto Xiaomi; sem boot receiver.

### Baixos
Licenças/NOTICE ausentes; fingerprint de chave meta sem 0600 explícito; README/versões defasados; checksum sem chave não prova antiadulteração; fill paper otimista a rotular; JSON adequado se escritor único/batch/rotação, SQLite não prioritário agora.

## Implementação
Nenhuma correção de código nesta etapa, por regra. Somente auditoria, sondas em memória/tempdir e relatórios.

## Testes
| Teste | Resultado | Evidência |
|---|---|---|
| Suíte 1.4.2 `python3 -m unittest discover -s tests` em build-lab/repo | PASS | 109 testes OK |
| honor-lab | PASS | 28 OK |
| dashboard-honor 1.1.5 | PASS | 60 OK |
| fase2-lab | PASS | 44 OK |
| Termux legado | PASS | 32 OK |
| Sondas candle pré-entrada, sizing negativo, trava, A≈B, reentrada, corrida tela×serviço, pausa desfeita, candle 2020 | PASS como reprodução de defeito | descritas nos achados |
| Validação física Xiaomi/HONOR segundo plano/bateria/reboot | BLOCKED | aguardando Wilson |
| Parecer Gemini | BLOCKED | HTTP 503 modelo sobrecarregado |
| Parecer OpenRouter gratuito | PASS | obtido, síntese abaixo |

Sem PASS sem executar. Automatizado/desktop separado de físico.

## Comparação antes/depois
Antes: suspeitas de segundo plano, A/B idênticas e backtest negativo sem causa fechada. Depois: causas reproduzidas e classificadas; nenhum comportamento alterado nesta etapa.

## Segurança e risco
Sem segredo real, sem chave Binance, sem ordem, Binance pública HTTPS, Sentinel/Risk fail-closed, Monte Carlo ausente no Python. Riscos principais são integridade da simulação, chaves de IA em APK debug, governança de branches e serviço morto/zumbi. Paper trading preservado.

## Pareceres
OpenRouter gratuito recomendou não liberar funcionalidade nova até corrigir APK/segredos, equivalência backtest-vivo, sizing, candle, trava de gravação, timestamp, build release sem segredo, rollback e branches unificadas; apontou kill switch, segregação de ambientes, logs imutáveis, integridade de dados e rollback testado. Gemini BLOCKED por HTTP 503, nenhum parecer inventado.

## Pendências e decisões de Wilson
1. Trava diária: 1,50 USDT ou 15%?
2. Cooldown pós-STOP: valor?
3. A≈B: manter teto igual ou tetos/reserva diferentes por carteira?
4. Abstenção de IA bloqueia entrada ou IA é só consultiva?
5. Boot receiver: aceitar religar só ao abrir ou pedir receiver?
6. Fonte única do código e destino das frentes antigas.
7. Validação física 1.4.2 no Xiaomi/HONOR.

## Próximas etapas — Etapa 3 recomendada, em patches pequenos na branch lab
1. Fonte única + commit da 1.4.2 auditável e .gitignore.
2. Escritor único + runtime_state com lock/campos próprios.
3. Candle posterior à entrada + timestamp/frescor.
4. Última porta de risco em open_position + checagens sob lock.
5. Batch/rotação/dedupe e wake lock com timeout.
6. Build não-debug sem backup + apagar chaves.
7. Backtest do motor vivo com dados congelados e walk-forward.
Cada patch com teste de regressão, relatório padrão e revisão da equipe; sem merge/master sem Wilson.

## Conclusão
**AUDITADO — NÃO APROVADO PARA FUNCIONALIDADE NOVA.** Base de veto/persistência tem pontos sólidos, mas críticos de integridade impedem confiar nos números e no segundo plano até a Etapa 3.
