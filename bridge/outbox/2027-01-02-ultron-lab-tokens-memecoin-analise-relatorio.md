# ULTRON LAB — Tokens/Memecoin só análise paper (conceitos Crypto Sniper)
Data: 2027-01-02 · Agente: Muse · Branch: feature/android-modular-integration-lab · Paper only

## Identificação
Melhorias limpas inspiradas na análise pública do Crypto Sniper, sem copiar
código, sem baixar executável, sem compra real, sem seed/carteira, sem
copy trade real, sem merge/master. Trabalho X-Bot (aba Sessão/SignalEnvelope)
em andamento na mesma branch foi preservado: esta entrega usa módulo novo
isolado e não duplica a Sessão A/B.

## Resumo executivo
Novo módulo `ultron/token_analysis.py` com scanner de tokens/memecoin
somente leitura, checklist pré-entrada fail-closed, simulação de
saída/custo, score de liquidez e P&L de sessão paper de tokens.

## Diagnóstico técnico
Memecoin/DEX tem rug, honeypot, liquidez removida, MEV e taxa oculta.
Fonte pública de leitura (DexScreener) não comprova contrato, spread nem
simulação de venda; por isso token vindo só dessa fonte nasce VETO até
comprovação — fail-closed, nenhum preço inventado.

## Implementação
- `liquidity_score`: 0–100 por liquidez (log), volume/liquidez e spread;
  dado ausente = 0.
- `simulate_exit`: custo de saída = meio spread + taxa + taxa de venda +
  slippage por impacto tamanho/liquidez; bloqueia pool raso
  (liquidez < 10x tamanho), taxa de venda > 5% e custo > 3%.
- `pre_entry_checklist`: 7 pontos (rede/DEX, contrato validado, carteira
  paper sem seed, saldo p/ taxas, tamanho perdível ≤20% equity, saída
  definida antes, simulação de saída aprovada). Qualquer FAIL = VETO.
- `analyze_token`/`rank_tokens`: decisão só `ANALISAR_PAPER` ou `VETO`,
  `execution_authority=False`, veto por liquidez/volume/spread/dado
  vencido/simulação de venda não comprovada/checklist.
- `fetch_token_snapshots`: leitura pública DexScreener sem chave/seed,
  gzip + retries de leitura, pool mais profundo por símbolo, erro de
  rede registrado sem inventar dado. Universo inicial: PEPE, DOGE, SHIB,
  WIF, BONK, FLOKI.
- `token_session_pnl`: P&L hipotético com custos, motivo de saída e
  duração; sem preço atual, PnL não é inventado. Complementa, sem
  duplicar, a Sessão A/B do X-Bot.
- `format_token_scanner`: texto para dashboard, somente leitura.

## Testes e validações
| Teste | Resultado | Evidência |
|---|---|---|
| Novos testes token_analysis | PASS | 10 testes unittest |
| Suíte completa | PASS | 195 testes OK (inclui X-Bot em andamento) |
| Leitura real DexScreener | PASS parcial | tokens lidos com liquidez real; erros de rede registrados e VETO fail-closed |
| Checklist/saída/honeypot veto | PASS | testes automatizados |
| Compra real/seed/assinatura | BLOCKED por regra | nenhum caminho de execução criado |
| Validação física Android | BLOCKED | aguarda Wilson atualizar e mandar prints |
| APK desta etapa | BLOCKED | build X-Bot 1.5.0 em andamento na mesma branch; não conflitar |

## Comparação antes/depois
Antes: sem análise de tokens/memecoin. Depois: scanner leitura com veto,
checklist, simulação de saída, liquidez e P&L paper — sem autoridade de
execução e sem alterar carteiras A/B, risco, Sentinel/Risk ou Multiativos.

## Segurança e gerenciamento de risco
Paper only, nenhuma ordem real, nenhuma chave/seed, Sentinel/Risk
soberanos, Monte Carlo desativado, sem merge/master, nenhum segredo
exposto. Análise de token não libera entrada simulada nas carteiras A/B.

## Pendências
Integrar seção Tokens na UI após o commit/build X-Bot fechar (evitar
conflito em main.py/dashboard), compilar APK da etapa, validação física,
e comprovação de contrato/spread/simulação de venda por fonte confiável
antes de qualquer `ANALISAR_PAPER` real sair do VETO.

## Próximas etapas
1. Fechar X-Bot 1.5.0. 2. Seção Tokens na aba Cripto + botão atualizar
leitura. 3. APK + prints Wilson. 4. Backtest/ablation do score antes de
qualquer uso em decisão paper A/B.

## Conclusão
**IMPLEMENTADA, MAS NÃO VALIDADA** — módulo e testes prontos; UI/APK e
validação física pendentes por conflito com trabalho X-Bot em andamento.
