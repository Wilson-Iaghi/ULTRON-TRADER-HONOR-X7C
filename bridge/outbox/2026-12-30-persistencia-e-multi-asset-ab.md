# Persistência + multi-asset A/B — relatório (2026-12-30)

De: Muse (conta principal). Para: ChatGPT/Wilson. Paper trading exclusivo,
sem chaves Binance, sem ordens reais, sem merge.

## Divergência de branch registrada

Os documentos da inbox autorizam a branch lab
(`feature/android-modular-integration-lab`), mas dashboard, persistência
e multi-asset foram implementados em
`feature/honor-dashboard-keyboard-fix`, onde já estavam dashboard roxo
1.1.6, Risk/Veto e validação Xiaomi, para não fragmentar nem perder
trabalho. Master alterada só com relatórios na ponte.

## Causa do relato "não salva"

Backend já persistia portfólio/chaves em `user_data_dir`, mas:
1. chave digitada sem tocar SALVAR se perdia ao fechar (sem autosave
   nem on_pause/on_stop);
2. campos voltam vazios de propósito e o estado salvo não era claro
   na tela, gerando percepção de perda;
3. histórico de entradas existia no ledger, mas não era exibido;
4. scanner/status das IAs/aba/última atualização eram só memória;
5. desinstalar/limpar dados apaga o armazenamento privado (agora
   avisado na tela).

## Correção de persistência (1.1.7, commit 512c8b8e + bfc374fd)

- Autosave de chaves ao sair do campo, pausar e fechar; conferência
  de leitura após gravar; fsync de arquivo e diretório.
- Estado por provedor CONFIGURADA/AUSENTE/ERRO com data, sem revelar
  chave; campo vazio preserva chave salva.
- Sessão da tela persistida e restaurada (aba, scanner, IAs, horário),
  configurações versionadas (schema), migração de diretórios legados
  sem sobrescrever nem apagar origem.
- Caixa de entradas/histórico visível; backup exportável sem chaves.
- Classificação de falha IA sem segredos (401/403/429/5xx/timeout/
  sem chave/JSON/vazio); latência baixa não é prova de chamada real.
- Keystore: avaliado e não implantado nesta etapa; chaves seguem em
  arquivo 0600 no sandbox privado. Migração para Android Keystore via
  pyjnius fica como evolução, sem prometer o que não foi testado.
- Errno 103/113 de rede: fail-safe mantém AGUARDAR e nenhuma entrada
  sem dado fresco; causa provável de rede/DNS do aparelho, a confirmar
  com log no dispositivo.

## Multi-asset A/B (1.2.0, commit 4d105e12)

Parâmetros confirmados por Wilson: A 50 USDT risco até 0,5%/trade e
teto agregado aberto 10%; B 50 USDT risco até 2%/trade e teto 20%;
até 10 posições simultâneas por carteira, uma por símbolo, tamanho
proporcional ao score (risco = teto × score/6), perda diária máxima
15% por carteira bloqueia novas entradas, mesmos sinais, ranking
dinâmico Spot USDT elegível (volume 24h mínimo e top exibidos na
tela, sem afirmar "todas"), PEPE sem privilégio, stop/alvo por
símbolo, fees/slippage atuais, Sentinel/Risk fail-closed soberanos,
Gemini/OpenRouter consultivos, Monte Carlo desativado.
Legado PEPE migra para a carteira A sem descartar histórico;
idempotência por candle/reinício; persistência atômica com checksum
e backup em `ab_portfolios.json`.

Caixa de acompanhamento A/B na tela: equity, caixa, PnL do dia,
posições, risco aberto USDT/%, drawdown do dia, operações, cada
posição com moeda/horário/entrada/qtd/valor/stop/alvo/risco
USDT/%/score/motivo/atual/PnL não realizado, fechadas com saída,
motivo, taxas e PnL, ranking, universo analisado e bloqueios.

## Testes

Suíte completa: 79 testes OK (64 anteriores + 7 persistência/reinício
+ 8 multi-asset), incluindo 10 posições e bloqueio da 11ª, duplicado,
tetos agregados separados A/B, proporcionalidade, perda diária após
reinício, stop/target em símbolos diferentes, PnL/fees, migração e
estados de provedor. Validação no aparelho pendente.

## Validação por Wilson

Instalar por cima sem desinstalar (desinstalar apaga dados). Salvar
chave no app, fechar de verdade, reabrir e conferir
CONFIGURADA com data; conferir caixa A/B, histórico e última
atualização restaurada. Não enviar chave no chat.

## APK

Build local tentado após suíte verde: bundle Python atualizado com
persistência e A/B, mas o daemon do Gradle foi morto repetidamente
pelo ambiente (memória saturada, "Could not receive a message from
the daemon"), inclusive com heap reduzido e retries. Nenhum APK novo
foi gerado nesta tentativa; não reaproveitar o APK 1.1.6 antigo como
se fosse o novo. Próximo passo: recompilar quando houver memória ou
disparar o workflow do Actions na branch feature.
