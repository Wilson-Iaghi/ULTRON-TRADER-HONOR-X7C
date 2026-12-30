# ULTRON TRADER — Fase 1 (Segurança): relatório do Muse

Data: 2026-12-29 (noite, America/Fortaleza)
Autor: Muse, conta principal do Wilson, conforme as DIRETRIZES DE
DESENVOLVIMENTO E INTEGRAÇÃO MODULAR recebidas via Wilson em
29/12/2026, com autorização dele para a branch de laboratório e a
investigação da compilação em paralelo.
Status: FASE 1 IMPLEMENTADA NA BRANCH DE LABORATÓRIO, aguardando
revisão do ChatGPT e auditoria do Gemini. Paper trading exclusivo,
sem ordens reais, sem chaves, sem merge, sem instalação de APK.
Master, motor ativo do Termux, Bridge V3/V3.1, ULTRON CONNECT,
backups/SQLite e workflow: não alterados por esta entrega. Único
arquivo fora da branch: este relatório em `bridge/outbox/`, padrão já
autorizado da ponte.

## 1. Branch e SHAs

- Branch: `feature/android-modular-integration-lab`. Ela **já existia**
  quando esta tarefa começou, sem commits próprios, apontando para
  `8c968810a852bfd2f42b26e5f8fa51d85a52548e` ("Update android-apk.yml").
  Foi usada como autorizada, sem recriar.
- HEAD base da branch: `8c968810a852bfd2f42b26e5f8fa51d85a52548e`.
- A master avançou durante o trabalho (outra frente da equipe):
  `5e5e9e55` (resposta da Fase 0 na ponte), `744425a3` ("APK 1.1.2:
  fixa p4a compativel com build-tools disponivel") e
  `18fa7b1665778c9fe0947c625967dc47fe808369` ("APK 1.1.3: p4a.branch
  na secao app"), HEAD da master observado ao final. A branch de
  laboratório está, portanto, 3 commits atrás da master em conteúdo
  não relacionado à Fase 1 (relatório da ponte + spec de build; o
  spec foi sincronizado, seção 6). Recomendação: sincronizar a branch
  com a master antes de qualquer merge futuro, com autorização.
- HEAD final da branch:
  `9e1d04d74e26bc5a7631213a9ddf9f365aa5d2c6`.
- Commits desta entrega, pequenos e independentes, todos na branch:
  1. `2e6f19e001f32f49786474ce1b49ad1d681c901c` — Risk Manager valida
     `target_rr`/passo/`max_loss` e nunca arredonda quantidade para
     cima (`ultron/risk_manager.py`, `tests/test_risk_manager.py`).
  2. `bd33da210fc90a4d0942f1812301e417c357ae06` — Sentinel
     determinístico e veto fail-closed serializado
     (`ultron/sentinel.py` novo, `ultron/veto_gate.py`).
  3. `f52e070e946f59854367020d42e6258e6eec624e` — engine Android exige
     Sentinel+Risk para entrada simulada, paper-only no núcleo,
     testes de integração (`ultron/engine.py`,
     `tests/test_safety_integration.py` novo).
  4. `9e1d04d74e26bc5a7631213a9ddf9f365aa5d2c6` — build: fixa
     `p4a.branch = v2024.01.21` (`buildozer.spec`, mesmo conteúdo da
     master `18fa7b1`, sem disparar build).
- Conferência pós-publicação: os 6 arquivos-chave lidos de volta da
  branch e idênticos byte a byte ao conteúdo local testado.

## 2. Revisão prévia (antes de modificar)

Arquivos conferidos na base `8c968810`: `ultron/risk_manager.py`,
`ultron/veto_gate.py`, `ultron/gemini_specialist.py`,
`ultron/engine.py`, `main.py`, testes existentes, `buildozer.spec`,
workflow. Testes existentes executados localmente antes de qualquer
modificação: **14/14 aprovados**.

Problemas e incompatibilidades encontrados:

1. Risk/Veto/Gemini existiam como arquivos isolados, **não ligados ao
   engine**: `main.py` só importa `ultron.engine` e o engine não
   importava nenhum dos três. O veto não protegia decisão alguma.
2. Dimensionamento do engine ignorava taxas e slippage na perda
   estimada (`qty = risco/stop_distance`), diferente do Risk Manager.
3. `target_rr` do Risk Manager não era validado (NaN/infinito/negativo
   passavam); quantidade era float sem piso de passo.
4. Não existia Sentinel real: `veto_gate.decide` esperava dicts
   prontos, quebrava com votos não-dict, aceitava qualquer voto
   positivo isolado e não tratava erro/indisponibilidade de controle.
5. Sem trava PAPER-ONLY no núcleo (só texto na interface), sem lock:
   decisão/abertura/fechamento sem proteção contra corrida entre
   threads.
6. `day_start`/`day` do engine existiam mas a trava de perda diária
   nunca era aplicada.
7. Gemini Specialist já estava fail-closed (schema estrito, falha =
   AGUARDAR) e permanece fora do caminho de decisão e do APK, sem
   chave, conforme as diretrizes (Fase 4). Não foi alterado.

## 3. Plano técnico de integração (executado)

1. Endurecer o Risk Manager sem mudar sua matemática: validar
   `target_rr`, `quantity_step` e teto opcional `max_loss`; piso da
   quantidade no passo (nunca para cima); perda estimada e custo
   recalculados após o piso.
2. Criar Sentinel determinístico (`ultron/sentinel.py`): valida
   snapshot (preço/ATR finitos e positivos, ATR < preço, score 0–6
   consistente com `buy`, patrimônio válido) e aplica trava de perda
   diária de 1,50 USDT simulados sobre `day_start`. Qualquer dado
   inválido ou erro interno = bloqueio com motivo.
3. Endurecer o veto: controles aceitos como dict ou callable, erro/
   ausência/inválido = bloqueio, `paper_only: False` bloqueia, votos
   só contam se forem `True` literal, decisão serializada com lock e
   registro auditável (`last_decision` no engine, com responsável e
   detalhe do bloqueio).
4. Ligar no caminho real de decisão do engine: sinal de compra vira
   voto, Sentinel e Risk são avaliados, entrada simulada só abre com
   os dois liberando, usando quantidade/entry/stop/alvo do Risk
   Manager. Bloqueio não toca caixa nem posição e aparece no status
   ("Bloqueado pelo Sentinel/Risk (paper trading)").
5. Trava `PAPER_ONLY = True` no núcleo (`engine.py`, `veto_gate.py`,
   `sentinel.py`), lock no engine serializando
   decisão/abertura/fechamento.
6. Estratégia e parâmetros de sinal inalterados: mesmos indicadores,
   score 6/6, stop 1,5×ATR, alvo RR 2, risco 0,5%, taxa 0,1%,
   slippage 0,05%. Mudou apenas quem autoriza e dimensiona a entrada.

## 4. Testes: antes e depois

- Antes: 14 testes existentes, **14/14 aprovados** (Risk 4, Veto 6,
  Gemini 4).
- Depois: 28 testes, **28/28 aprovados**, incluindo os 14 originais
  (um ajuste: o teste de referência do Risk passou a provar piso —
  quantidade ≤ referência e a menos de um passo dela — em vez de
  igualdade exata, por causa do nunca-arredondar-para-cima).
- Novos testes de integração (`tests/test_safety_integration.py`, 14):
  entrada aprovada dimensionada pelo Risk com perda estimada ≤
  orçamento; Sentinel vetando apesar do sinal; Sentinel com erro,
  ausência e resposta inválida bloqueando sem tocar caixa/posição;
  Risk com erro e parâmetros NaN/infinito/zero/negativo/string
  bloqueando; trava de perda diária bloqueando com motivo registrado;
  sem sinal sem entrada; concorrência com 10 threads gerando uma
  única posição e caixa consistente; `target_rr`/passo/`max_loss`
  validados; quantidade nunca arredonda para cima; Sentinel inválido
  em 6 variantes; veto com callable que lança exceção; votos
  inválidos e `paper_only: False` não liberam; PAPER-ONLY no núcleo.
- Execução: `python3 -W error::ResourceWarning -m unittest discover
  -s tests`, local, offline, sem rede e sem aparelho. Testes no
  Android/HONOR X7c: não executados (sem APK aprovado).

## 5. Critérios de sucesso da Fase 1

- Nenhuma entrada simulada sem aprovação de Risk e Sentinel: provado
  por teste de integração no caminho real do engine.
- Falhas e respostas inválidas resultam em bloqueio: provado (erro,
  ausência, tipo errado, NaN/infinito, inconsistência).
- Risco respeita o orçamento: perda estimada no stop, com taxas e
  slippage dos dois lados, ≤ 0,5% do caixa (teto `max_loss` opcional),
  quantidade com piso.
- Histórico persistente e auditável: **ainda não** — é a Fase 2
  (Paper Portfolio/Ledger). Nesta entrega há apenas `last_decision`
  em memória. Não considerar a Fase 1 como persistência.
- Paper trading exclusivo: trava no núcleo + nenhum caminho de ordem
  real no código.
- Motor ativo e master intactos: confirmado, escrita só na branch e
  neste relatório.

## 6. Compilação do APK: investigação

- Relato das diretrizes: Actions #43 com testes/Java/SDK/Buildozer
  aprovados e build debug falhando; Buildozer tentou instalar
  `build-tools;38.0.0rc2` (não encontrado) e não localizou o `aidl`.
- Causa provável, consistente com os arquivos: na base da branch o
  `buildozer.spec` **não fixava `p4a.branch`**, então o Buildozer
  baixava o python-for-android mais recente, cujo padrão pede
  build-tools 38.0.0rc2, enquanto o workflow instala e o spec declara
  `android.build_tools_version = 35.0.0`. Sem o pacote 38.0.0rc2, o
  `aidl` esperado não existe no SDK e o build quebra.
- A equipe já aplicou a correção na master durante esta tarefa
  (`744425a3`, `18fa7b1`): `p4a.branch = v2024.01.21` na seção `[app]`
  e versão 1.1.3. Apliquei **o mesmo conteúdo** na branch de
  laboratório (commit `9e1d04d7`), para a branch não ficar com a
  configuração quebrada nem divergir da master nesse arquivo.
- Não disparei build: o workflow só roda em push na master ou
  `workflow_dispatch`, e as diretrizes mandam não declarar APK
  concluído sem artefato. **Resultado da compilação: NÃO CONFIRMADO.**
  As ferramentas de leitura deste Muse não expõem execuções do
  Actions nem artefatos; falta o artefato
  `ultron-trader-honor-x7c-apk` baixado e testado no HONOR X7c.
- Risco residual a revisar: p4a v2024.01.21 com API 34/build-tools
  35.0.0 e Python do runner 3.11 precisa ser provado pelo artefato;
  se falhar, próxima hipótese é alinhar `android.api`/build-tools ao
  que essa versão do p4a suporta, sempre só na branch.

## 7. Limitações conhecidas

- Sem persistência: caixa, posição, `day_start` e `last_decision`
  vivem em memória e zeram ao fechar o app (Fase 2).
- Trava diária usa `day_start` fixo da inicialização; virada de dia
  e recuperação de estado são Fase 2.
- Sentinel valida snapshot e perda diária; ainda não valida frescor
  do candle nem qualidade de dados além do básico (Fase 3).
- Quantidade com passo padrão 1e-8; passo real do par (lot size da
  Binance) não é consultado — aceitável em simulação, registrar antes
  de qualquer uso além de paper.
- Stop modelado não garante perda máxima: gaps/liquidez podem
  executar pior que o estimado (já documentado no Risk Manager).
- Gemini fora do caminho de decisão, sem backend nem chave no APK
  (Fase 4). Parecer do Gemini sobre esta entrega: **pendente**, não
  solicitado nesta tarefa; nenhum parecer foi inventado.
- Estratégia segue sem vantagem demonstrada após taxas; esta fase é
  segurança/confiabilidade, não rentabilidade.

## 8. Próxima etapa recomendada

1. ChatGPT revisar esta entrega e Gemini auditar (parecer pendente).
2. Wilson decidir sincronizar a branch com a master atual
   (`18fa7b1`) antes de seguir, para não acumular divergência.
3. Confirmar compilação com artefato real; só então, com revisão e
   autorização, instalar no HONOR X7c.
4. Com a Fase 1 aprovada, Fase 2 — Persistência: Paper Portfolio,
   Ledger, histórico, audit log e testes de recuperação, na mesma
   branch, sem tocar na master.

## Handoff

- Tarefa: Fase 1 — Segurança, primeira entrega, branch de laboratório.
- Status: implementada e testada localmente (28/28), publicada na
  branch, aguardando revisão/auditoria. Fase 2 não iniciada.
- Branch: `feature/android-modular-integration-lab`, base `8c968810`,
  HEAD final `9e1d04d74e26bc5a7631213a9ddf9f365aa5d2c6`.
- Não alterado: master (exceto este relatório na ponte), motor
  Termux, Bridge V3/V3.1, ULTRON CONNECT, backups/SQLite, workflow,
  APK. Sem merge, sem build disparado, sem instalação.
- Próximo passo: revisão do ChatGPT, auditoria do Gemini e decisão de
  Wilson sobre sincronizar a branch e confirmar o artefato do APK.
