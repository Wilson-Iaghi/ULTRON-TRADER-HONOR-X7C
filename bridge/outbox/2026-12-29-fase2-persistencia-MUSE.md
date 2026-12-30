# ULTRON TRADER — Fase 2 (Persistência): relatório do Muse

Data: 2026-12-29, noite (America/Fortaleza)
Autor: Muse, conta principal do Wilson, a pedido dele ("construa as
ideias do chatgpt"), seguindo as DIRETRIZES DE DESENVOLVIMENTO E
INTEGRAÇÃO MODULAR. Fase 1 entregue e auditada pelo Gemini (aprovado
com ressalvas); branch sincronizada com a master antes desta entrega.
Status: FASE 2 IMPLEMENTADA NA BRANCH DE LABORATÓRIO, aguardando
revisão do ChatGPT e auditoria do Gemini (parecer pendente, nenhum
parecer inventado). Paper trading exclusivo, sem ordens reais, sem
chaves, sem merge, sem instalação de APK. Master, motor ativo do
Termux, Bridge V3/V3.1, ULTRON CONNECT e backups/SQLite existentes:
não alterados. Único arquivo fora da branch: este relatório em
`bridge/outbox/`, padrão autorizado da ponte.

## 1. Branch e SHAs

- Branch: `feature/android-modular-integration-lab`
- HEAD antes: `eefb205f1d74c6619990136d71d0cb0f493177fb`
  (sincronização com a master, 35/35 testes)
- HEAD depois: `1eb8cde2255b6c32476d7a77283bfd26acd14578`
- Commits desta entrega, pequenos e independentes, só na branch:
  1. `80c8d474793c59cfdd1f17c9ea2f86096df769cc` — Paper
     Portfolio/Ledger persistente com checksum, backup e audit log
     (`ultron/portfolio.py` novo, `tests/test_portfolio.py` novo).
  2. `1eb8cde2255b6c32476d7a77283bfd26acd14578` — engine restaura
     estado do Paper Portfolio e registra abertura, fechamento e
     bloqueio, veto intacto (`ultron/engine.py`, `main.py`).
- Master observada ao final: `d0ec75d4` (relatório de sincronização),
  inalterada por esta entrega exceto este relatório.
- Conferência pós-publicação: `ultron/portfolio.py`,
  `ultron/engine.py`, `main.py` e `tests/test_portfolio.py` lidos de
  volta da branch, idênticos byte a byte ao conteúdo testado.

## 2. Desenho da persistência

Novo módulo `ultron/portfolio.py` (`PaperPortfolio`), sem dependência
nova, adequado ao Android/Kivy e testável offline:

- Estado único em JSON: saldo, patrimônio inicial, posição aberta,
  operações encerradas (histórico), audit log, `day`/`day_start`
  (trava diária), `last_decision`, último candle processado e
  sequência. Schema versionado (`schema: 1`) e `paper_only: true`
  validado na leitura.
- Gravação atômica: arquivo temporário + `fsync` + `os.replace`.
  Antes de substituir, a versão íntegra anterior vira `.bak`.
- Checksum SHA-256 do conteúdo. Arquivo corrompido ou adulterado é
  detectado: recuperação automática só a partir do `.bak` íntegro,
  registrada como evento `recuperacao_backup`. Sem backup íntegro,
  levanta `PortfolioCorrompido` e preserva os arquivos: nunca apaga
  histórico, nunca inventa saldo (fail-closed).
- Falha de gravação desfaz a mutação em memória e não deixa registro
  incompleto em disco.
- Idempotência por `trade_id` (derivado do candle): repetir abertura
  ou fechamento não duplica operação, débito nem PnL.
- Registros encerrados imutáveis: correção só por evento de
  auditoria (`add_audit_event`, idempotente por `event_id`).
- PnL realizado (soma dos líquidos), PnL não realizado e patrimônio
  a preço de marcação. Integridade: caixa = inicial + PnL líquido
  quando sem posição, provado em teste.
- Exportação JSON e CSV do histórico.
- Virada de dia explícita (`roll_day`): novo `day_start` = patrimônio
  atual, evento de auditoria, mesmo dia não reaplica.

## 3. Integração ao engine (veto preservado)

- `UltronEngine(portfolio_path=...)`: restaura caixa, posição,
  `day_start`, `last_decision` e último candle na inicialização;
  virada de dia aplicada na abertura se a data mudou. Sem caminho,
  comportamento em memória anterior (testes antigos intactos).
- Abertura simulada só após Sentinel+Risk liberarem (Fase 1 intacta)
  e é registrada no ledger com quantidade, custo, taxas, slippage,
  orçamento de risco e perda estimada. Bloqueio registra decisão e
  evento de auditoria com responsável e motivo, sem tocar caixa.
- Fechamento por stop/alvo registra preço, fill com slippage, taxa de
  saída, recebido líquido e PnL líquido; histórico sobrevive ao
  reinício e o mesmo candle não reabre operação após reiniciar.
- `main.py`: ledger em `paper_portfolio.json` no `user_data_dir` do
  app. Estratégia e parâmetros de sinal inalterados.

## 4. Testes: antes e depois

- Antes: **35/35 aprovados** na branch sincronizada.
- Depois: **44/44 aprovados** (`python3 -W error::ResourceWarning -m
  unittest discover -s tests`, local, offline, sem aparelho),
  incluindo os 35 anteriores sem alteração.
- Novos (`tests/test_portfolio.py`, 9): abertura/fechamento com
  integridade financeira; reinicialização com posição aberta e
  fechamento por stop após reinício; bloqueio registrado e decisão
  restaurada; duplicidade de abertura/fecho sem duplicar; arquivo
  adulterado detectado por checksum com recuperação do backup e
  erro claro com principal+backup corrompidos; falha de gravação sem
  registro incompleto; virada de dia; registro encerrado imutável e
  exportação JSON/CSV; PnL não realizado e patrimônio.

## 5. Limitações conhecidas

- Persistência em arquivo único JSON: adequada ao volume atual
  (1 posição, histórico pequeno). Sem teto de retenção/rotação do
  histórico e do audit log nesta fase; registrar antes de crescer.
- Recuperação do backup perde, no máximo, a última mutação gravada
  (o `.bak` é a versão anterior); o evento de recuperação deixa isso
  auditável. Sem sincronização entre aparelhos.
- Fechamento modelado no nível do stop/alvo com slippage fixo, como
  antes: gaps podem executar pior; sem reprocessamento de candles
  perdidos durante o desligamento (posição restaurada é avaliada no
  próximo candle processado).
- Testes no Android/HONOR X7c não executados (sem APK aprovado);
  compilação segue dependendo de artefato confirmado pela equipe.
- Estratégia segue sem vantagem demonstrada após taxas. Esta fase é
  confiabilidade/auditoria, não rentabilidade.

## 6. Próxima etapa recomendada

1. ChatGPT revisar esta entrega; Gemini auditar (parecer pendente).
2. Confirmar artefato do APK do laboratório e, com revisão e
   autorização, validar no HONOR X7c (incluir teste de fechar e
   reabrir o app com posição simulada aberta).
3. Com a Fase 2 aprovada, Fase 3 — Inteligência: especialistas
   determinísticos com contrato/abstenção e Master AI respeitando o
   veto, na mesma branch, sem tocar na master.

## Handoff

- Tarefa: Fase 2 — Persistência (Paper Portfolio, Ledger, histórico,
  audit log, recuperação), branch de laboratório.
- Status: implementada e testada localmente (44/44), publicada na
  branch, aguardando revisão/auditoria. Fase 3 não iniciada.
- Branch: base `eefb205f`, HEAD final `1eb8cde2`.
- Não alterado: master (exceto este relatório), motor Termux,
  Bridge V3/V3.1, ULTRON CONNECT, backups/SQLite, workflow, APK.
  Sem merge, sem build disparado, sem instalação.
