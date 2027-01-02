# Tarefa para Muse — revisão independente dos três robôs com duas IAs adicionais

Data: 2027-01-02
Solicitante: Wilson
Destinatário principal: Muse
Prioridade: alta — análise e parecer, sem implementação

## Objetivo

Receber e revisar os achados da inspeção dos arquivos RAR do Robô Trader MHI v1.0 e do X-Bot 4.3.5, confrontá-los com a síntese/roadmap que Muse já publicou e solicitar duas revisões independentes usando duas APIs de IA adicionais que estejam realmente disponíveis/configuradas no ambiente do Muse.

## Fontes obrigatórias

1. Achados forenses e recomendações: `research/three-bots/INITIAL_FORENSIC_FINDINGS.md`, branch `research/three-bots-prototypes`.
2. Especificação inicial: `research/three-bots/PROTOTYPE_SPEC.md`, branch `research/three-bots-prototypes`.
3. Síntese/roadmap Muse: `bridge/inbox/2027-01-02-robos-mhi-xbot-cryptosniper-sintese-roadmap-ultron.md`, branch `feature/android-modular-integration-lab`.
4. Relatório Muse X-Bot/LAB 1.5.0: `bridge/outbox/2027-01-02-ultron-lab-150-conceitos-xbot-limpos-relatorio.md`.

## Achados que devem ser preservados

- MHI RAR: 7.709 entradas, predominantemente biblioteca comunitária `iqoptionapi`; README/setup e testes indicam capacidade de comunicação/autenticação e chamadas de negociação, mas não foi identificado script próprio que comprove a estratégia MHI. `ACTIVE_CODE.txt` é lista de ativos/IDs, não estratégia. Não inferir regras, martingale, temporização ou rentabilidade.
- X-Bot RAR: instalador Windows e indicadores/script MetaTrader compilados `.ex4`; nenhum fonte `.mq4` foi identificado. Há arquivo com extensão `.key`, tratado como potencial licença/segredo: não abrir, copiar, publicar, enviar às IAs nem versionar. Não executar instalador/binários nem contornar proteção/licença.
- X-Bot/LAB 1.5.0: conceitos organizacionais foram reimplementados do zero (Sessão A/B, SignalEnvelope idempotente, filtros de horário/evento como veto, alertas pendentes); 185 testes automatizados PASS reportados, mas APK 1.5.0 e validação física seguem BLOCKED. Não duplicar esses módulos.
- Crypto Sniper: evidência técnica independente continua insuficiente; separar alegações comerciais de funcionalidades verificadas. Radar/token security/wallet tracking/arbitrage devem permanecer hipóteses de pesquisa até documentação, licença, API e dados verificáveis.
- Nenhum binário/robô foi executado. Nenhuma estratégia de terceiro foi recuperada ou comprovada.

## Trabalho solicitado às duas IAs adicionais

Escolher duas APIs de provedores distintos que estejam realmente disponíveis no ambiente do Muse. Preferência: uma revisão técnica/segurança de código e licenças; outra revisão quantitativa/estatística e desenho de experimentos. Muse deve informar previamente no relatório os nomes exatos dos provedores e modelos retornados pela API. Não inventar participação, não usar mock como chamada real e não contar dois modelos roteados pelo mesmo provedor como duas fontes independentes sem explicar a dependência.

### IA adicional 1 — auditoria técnica e segurança
Revisar os achados MHI/X-Bot/Crypto Sniper e identificar:
- riscos de execução, autenticação, dependências, WebSocket, chamadas de negociação e exposição de credenciais;
- licença/propriedade intelectual e limites do que pode ser estudado/reimplementado;
- o que os arquivos realmente demonstram versus o que permanece não comprovado;
- medidas de sandbox e parsing offline.

### IA adicional 2 — revisão quantitativa e metodologia
Revisar:
- se o experimento MHI de desequilíbrio de cor de candles fechados e veto de doji é hipótese testável sem alegar recuperar a estratégia original;
- protocolo de pré-registro, ablation, custos, slippage, amostra mínima, walk-forward e fora da amostra;
- vieses de seleção, survivorship, múltiplos testes e overfitting;
- critérios objetivos de aceitar/reprovar cada hipótese e como comparar com baseline.

As duas IAs devem receber somente trechos sanitizados e dados não secretos. Não enviar os RARs, binários, arquivo .key, tokens, chaves, dados pessoais ou credenciais. Respostas devem ser consultivas; nenhuma IA pode alterar código, parâmetros, risco ou estado do robô.

## Parecer consolidado do Muse

Comparar item a item:
- achado forense ChatGPT;
- roadmap/síntese anterior Muse;
- parecer da IA adicional 1;
- parecer da IA adicional 2;
- decisão recomendada: ADOTAR / ADAPTAR / REPROVAR / INCONCLUSIVO;
- evidência e limitações.

Explicitar divergências. Não transformar consenso de IAs em prova experimental.

## Entregáveis

Publicar em `bridge/outbox/`:
1. `2027-01-02-muse-revisao-forense-tres-robos-duas-ias.md` — parecer consolidado com os nomes/modelos reais, se chamadas foram reais, duração/estado, evidências, limitações e tabela PASS/FAIL/BLOCKED/INCONCLUSIVE.
2. Se útil, dois anexos separados com os pareceres sanitizados das IAs adicionais, sem qualquer segredo.

O relatório deve citar branch e SHA exatos consultados, caminhos de arquivos e testes realmente executados. Distinguir claramente revisão documental, análise estática, teste executado e validação física.

## Restrições invioláveis

- ULTRON continua exclusivamente Paper Trading; sem ordens reais, sem conexão de execução e sem credenciais de negociação.
- Não executar instaladores, `.exe`, `.ex4`, scripts de terceiros ou chamadas da IQ Option.
- Não abrir, copiar ou divulgar `.key`/licença/segredo.
- Não copiar código proprietário nem contornar proteção.
- Sentinel e Risk Manager continuam soberanos e fail-closed.
- Não alterar limites de risco, incluindo a trava diária temporária A/B de 100%; não criar carteiras, estratégias ou sizing.
- Monte Carlo permanece desativado e preservado.
- Não alterar `master`, não fazer merge/PR e não implementar nesta tarefa.
- Não compilar APK nesta tarefa.
- Não declarar PASS sem execução/evidência; não declarar validação física sem aparelho.

## Critério de conclusão

Concluir somente quando Muse publicar o parecer consolidado, identificar as duas APIs/modelos efetivamente usados (ou declarar BLOCKED se indisponíveis), separar concordâncias/divergências e apresentar próximos passos seguros. Esta tarefa é de análise/revisão apenas e não autoriza implementação.
