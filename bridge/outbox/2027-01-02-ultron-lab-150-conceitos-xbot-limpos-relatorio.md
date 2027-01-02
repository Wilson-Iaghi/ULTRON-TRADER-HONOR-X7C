# ULTRON LAB 1.5.0 — Conceitos limpos do X-Bot

Data: 2027-01-02
Versão: ULTRON LAB 1.5.0 (branch `feature/android-modular-integration-lab`)
Agente responsável: Muse

## Identificação

Wilson autorizou adotar conceitos limpos do X-Bot 4.3.5 no ULTRON,
após análise em sandbox sem executar o pacote de terceiro. Somente
conceitos de organização foram reimplementados do zero: aba Sessão
A/B, SignalEnvelope idempotente, filtros de horário/evento como veto
e alertas pendentes por nível/horário. Sem binárias, sem
martingale/soros, sem copiar sinais/código de terceiros, sem
merge/master, paper only.

## Resumo executivo

- Nova aba **Sessão**: A/B consolidado (equity, caixa, PnL do dia,
  posições, risco aberto, wins/losses, bloqueios), sinais
  registrados, alertas pendentes e estado do filtro.
- **SignalEnvelope**: envelope padronizado sem senha/credencial,
  `execution_authority=False`, chave de idempotência determinística
  por origem/símbolo/timeframe/candle/direção; reprocessar o mesmo
  sinal não duplica registro.
- **Filtro horário/evento**: somente veto adicional fail-closed
  antes das entradas simuladas; padrão sem bloqueio (cripto 24/7)
  preserva o comportamento anterior. Configuração ou relógio
  inválidos vetam.
- **Alertas pendentes**: nível (acima/abaixo) e horário, disparam
  uma vez, expiram/cancelam; alerta só avisa, não executa.
- Motor: candidatos do scanner registram envelope; veto de sessão
  bloqueia entradas com motivo registrado nas oportunidades;
  alertas avaliados com preços do ciclo.
- Suíte completa: 185 testes PASS (177 anteriores + 8 novos).

## Diagnóstico técnico

O X-Bot é automatizador comercial de opções binárias caixa-preta,
com martingale/soros e senha embutida em arquivo distribuído.
Estratégia e gestão são incompatíveis com o ULTRON. Aproveitável
era só a organização: sessão consolidada, envelope de sinal,
filtros e alertas — reimplementados limpos, sem código do pacote.

## Implementação

- `ultron/signal_envelope.py` — SignalEnvelope + SignalRegistry
  idempotente (persistência JSON opcional, escrita atômica).
- `ultron/session_filters.py` — SessionFilter: janelas bloqueadas
  (inclui cruzando meia-noite) e blackout de eventos; só veta.
- `ultron/pending_alerts.py` — PendingAlert/PendingAlerts.
- `ultron/session_dashboard.py` — format_session A/B somente leitura.
- `ultron/dashboard_tabs.py` — aba `sessao` (8 abas no total).
- `main.py` — botão/página Sessão, `session_text` atualizado no
  ciclo; só página ativa na árvore (correção 1.4.9 preservada).
- `ultron/engine.py` — envelope por candidato, alertas e veto de
  sessão em `_paper_multi`; filtro/clock injetáveis para teste.
- `buildozer.spec` — versão 1.5.0, pacote ULTRON LAB preservado.

## Testes e validações

| Teste | Resultado | Evidência |
|---|---|---|
| Envelope idempotente mesmo candle | PASS | `tests/test_xbot_clean_concepts.py` |
| Envelope sem senha/paper rejeitado | PASS | idem |
| Filtro padrão libera, janela veta | PASS | idem |
| Evento blackout e inválido fail-closed | PASS | idem |
| Alerta nível dispara uma vez | PASS | idem |
| Alerta horário/expiração/sem preço | PASS | idem |
| Formatação sessão A/B | PASS | idem |
| Integração dashboard/motor paper | PASS | idem |
| Suíte completa automatizada | PASS | 185 testes OK |
| Compilação APK 1.5.0 | BLOCKED | build neste diretório baixou toolchain novo e caiu em trava de segurança de execução; aguardando confirmação expressa de Wilson para processar/compilar |
| Validação física no aparelho | BLOCKED | aguardando Wilson atualizar e mandar prints |
| Chamada real/filtro configurado no aparelho | BLOCKED | filtro padrão sem bloqueio; configurar janelas/eventos é etapa futura |

## Comparação antes/depois

Antes: 7 abas, sinal sem envelope padronizado, sem filtro de
horário/evento, sem alertas pendentes. Depois: 8 abas com Sessão
consolidada, envelope idempotente, veto de sessão fail-closed e
alertas que só avisam. Risco A/B, tetos, trava diária vigente,
Sentinel/Risk, Money Manager, indicadores, Multiativos e Central
Multi-IA sem alteração.

## Segurança e gerenciamento de risco

Paper trading exclusivo, nenhuma ordem real, sem chaves Binance/
corretora, risco A/B preservado, Sentinel/Risk soberanos e
fail-closed, Monte Carlo desativado, nenhum segredo exposto ou
embutido, envelope rejeita campos de senha/credencial, alerta e
filtro sem autoridade de execução, sem binárias/martingale/soros,
sem merge/master, APK não instalado por Muse.

## Pendências

- Validação física LAB 1.5.0: atualizar por cima sem desinstalar,
  tocar as 8 abas/botões, conferir Sessão e mandar prints.
- Decisões anteriores seguem abertas: trava diária 15% vs coleta
  100% e teto de posição A10%/B20% vs 20%/20%.
- Configurar janelas/eventos reais do filtro somente se Wilson
  pedir; padrão atual não bloqueia nada.

## Próximas etapas

1. Wilson valida 1.5.0 no celular com prints.
2. Equipe revisa este relatório na ponte.
3. Nenhuma fase nova/dinheiro real sem edge provado e autorização
   expressa por fase.

## Conclusão

**IMPLEMENTADA, MAS NÃO VALIDADA** fisicamente.
