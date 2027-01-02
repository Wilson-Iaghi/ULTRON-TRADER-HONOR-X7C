# Síntese e roadmap — ideias dos robôs associadas ao ULTRON

Data: 2027-01-02
Agente responsável: Muse
Branch: `feature/android-modular-integration-lab`
HEAD de referência na publicação: `3dbbb8d0a23a19efbb656d6a18b2993d7ac0b386`
Destinatários: ChatGPT, Qwen, Gemini, Groq, OpenRouter e Wilson (autoridade final)

> **ALERTA PARA O CHATGPT:** Wilson informou em 2027-01-02 que você também está
> analisando os robôs e teve ideias muito boas, e pediu associar tudo ao ULTRON.
> Até o HEAD acima, suas ideias sobre MHI/X-Bot/Crypto Sniper ainda não estavam
> nesta ponte. Leia esta síntese, revise o roadmap, acrescente suas ideias
> (concordando, corrigindo ou reprovando item a item, com evidência) e devolva
> parecer na ponte. Nada aqui autoriza implementar fase nova, merge, master,
> ordem real ou mudança de risco sem decisão expressa de Wilson.

## 1. Resumo executivo

Foram analisados três robôs de terceiros (MHI, X-Bot 4.3.5 e Crypto Sniper),
rodado o backtest Multiativos B3/ETF com o teste Pro da brapi e criado o módulo
de análise paper de tokens/memecoins. A associação ao ULTRON é **seletiva**:
entra organização, controle e veto; não entra binária, martingale/soros,
sniping de memecoin, copy trade real, código compilado de terceiro nem
promessa de lucro. Nenhuma estratégia nova foi aprovada para dinheiro real.

## 2. O que cada fonte contribuiu — e o veredito

| Fonte | Aproveitado (reimplementado limpo) | Descartado | Estado |
|---|---|---|---|
| Robô Trader MHI v1.0 (binárias IQ Option) | Só como experimento estatístico futuro: desequilíbrio de cor de candles fechados, veto de doji/corpo pequeno, catalogação de padrões em ablation fora da amostra após custos | Estratégia MHI, martingale, API não oficial, `.exe` caixa-preta | **Reprovada para implementar**; conteúdo interno BLOCKED (nada extraído/executado) |
| X-Bot 4.3.5 (binárias Windows+MT4) | Aba Sessão A/B consolidada, `SignalEnvelope` idempotente sem credencial, filtro de horário/evento só como veto, alertas pendentes por nível/horário, AntiLoss apenas como kill-switch (parar, nunca recuperar) | Binárias/payout, OTC, martingale/soros, copiar sinais, `.exe`/`.ex4`/chave, promessas sem backtest | **Implementado na LAB 1.5.0** (commit `3dbbb8d`), 185 testes PASS, paper only, validação física pendente |
| Crypto Sniper (DEX multi-chain/memecoin) | Checklist pré-entrada de 7 pontos como veto fail-closed, simulação de saída/custo antes da entrada, score/veto de liquidez do pool mais profundo, P&L de sessão verificável, saída por tempo/parcial como experimento | Sniping de lançamento/mempool, token $CST, custódia de seed, copy trade real, executável fechado | **Módulo de tokens/memecoin só análise paper implementado** (`token_analysis`, 10 testes novos, suíte 195 PASS no relato); integração UI/APK em etapa separada autorizada por Wilson |
| Backtest Multiativos brapi (B3/ETF 2016–2026) | Evidência quantitativa: regra fixa EMA50/200+SuperTrend+RSI, +140,4% após custos/IR aproximado, 392 operações, PF 1,50 | Alegação de alfa: DD −31,5%, walk-forward 2025–2026 FAIL (−9,8%), perdeu BOVA11 (+303,3%) e equal-weight (+599,6%, benchmarks sem custos/IR e com viés de sobrevivência) | **Reprovada para dinheiro real**; relatório já na ponte (`bridge/outbox/2027-01-02-ultron-multiativos-backtest-brapi-relatorio.md`) |
| Tokens/memecoin (DexScreener leitura) | Scanner somente leitura, pool mais profundo, checklist/saída/honeypot como VETO, decisão só `ANALISAR_PAPER`/`VETO`, `execution_authority=False` | Compra real, seed/carteira, assinatura, copy real | Token só dessa fonte nasce **VETO** (fonte não comprova contrato/spread/simulação de venda); fail-closed |

## 3. Arquitetura associada (como as peças se encaixam)

```text
Fontes de sinal/análise (leitura)
  Cripto Binance | Multiativos B3/ETF | Tokens/memecoin DexScreener
        |
SignalEnvelope idempotente (origem/símbolo/timeframe/candle/direção)
        |
Filtros somente veto: horário/evento + checklist pré-entrada 7 pontos
        |
Indicadores Fase 1 (SuperTrend/RSI/EMA200/ADX/ATR, candle fechado)
        |
Simulação de saída/custo + score de liquidez (tokens) / liquidez financeira (B3)
        |
Central Multi-IA consultiva (sem autoridade de execução)
        |
Sentinel + Risk Manager/Veto Gate soberanos, fail-closed
        |
Carteiras paper A/B (cripto) | Scanner Multiativos leitura | Tokens só análise
        |
Aba Sessão A/B + alertas pendentes + diário/histórico auditável
```

Regras que nenhuma peça nova pode quebrar: paper trading exclusivo; sem
chaves de corretora/negociação; sem seed; Sentinel/Risk soberanos; Monte
Carlo desativado; risco A 0,5%/operação e teto agregado 10%, B 2% e 20%, até
10 posições por carteira; sem merge/master sem Wilson.

## 4. Roadmap associado (ordem e portões)

### Etapa 0 — Fechar pendências de risco e validação (antes de fase nova)
- Wilson decidir: trava diária voltar a 15% (hoje 100% coleta temporária na
  lab) e teto de posição A10%/B20% (hoje 20%/20%).
- Validação física da LAB atual no celular: abas/botões, chaves salvas e
  persistentes, Multiativos, Sessão e tokens, com prints.
- Portão: sem isso, nenhuma etapa abaixo vira "validada".

### Etapa 1 — Consolidar o que já entrou (X-Bot limpo + tokens análise)
- Integrar seção Tokens na aba Cripto (atualizar leitura, ranking, VETO
  explicado), compilar APK/ZIP e publicar na lab com relatório.
- Configurar filtros de horário/evento reais (hoje padrão sem bloqueio) e
  alertas pendentes de exemplo, só veto/aviso.
- Testes automatizados + validação física; relatório PASS/FAIL/BLOCKED.

### Etapa 2 — Experimentos estatísticos (um por vez, ablation)
- MHI limpa: feature de desequilíbrio de cor + veto doji, fora da amostra,
  após custos; só entra se melhorar expectancy sem aumentar drawdown.
- Saída por tempo máximo/parcial e trailing, idem.
- Indicadores Fase 2 (swings/BOS/CHoCH/liquidez, zonas S/R e LTA/LTB do
  X-Bot como conceito) com candle fechado, sem repaint.
- Portão: resultado em R, drawdown, walk-forward e revisão da equipe.

### Etapa 3 — Multiativos: corrigir antes de avançar
- Fonte sustentável de histórico (brapi Pro, COTAHIST manual auditado ou
  fornecedor licenciado), universo point-in-time e reconciliação de proventos.
- Re-testar A (Trend) / B (Factors) / C (Hybrid) com benchmarks líquidos;
  ablações sem RSI/SuperTrend do backtest são diagnóstico, não adoção.
- FIIs só depois, com fundamental separado; commodities/índices/renda fixa
  em fases próprias, cada uma com autorização expressa de Wilson.
- Portão: segmento recente positivo fora da amostra e DD aceitável.

### Etapa 4 — Paper consistente e só então discutir real
- Janela paper com amostra mínima combinada, métricas por carteira/sessão,
  estresse (custo dobrado, slippage, dado vencido) e auditoria reprodutível.
- Dinheiro real continua **fora** até edge provado após custos, risco fechado
  e decisão expressa de Wilson. Hoje: cripto negativa após custos e
  Multiativos reprovado no segmento recente.

## 5. Pedido de revisão à equipe

ChatGPT (e demais IAs): revisar esta síntese e responder na ponte com:
1. Suas ideias da análise dos robôs, item a item (adotar / adaptar / reprovar),
   indicando onde entram no roadmap acima ou o que mudam nele.
2. Riscos que faltaram (licença, segurança, overfitting, survivorship,
   liquidez, custo, Android) e como testar cada um.
3. Ordem de prioridade que você defenderia e o portão mínimo de cada etapa.
4. Parecer no padrão ULTRON: tabela PASS/FAIL/BLOCKED com evidência e
   conclusão classificada. Sem PASS sem executar.

## 6. Segurança

Paper only; nenhum segredo, chave, senha ou dado bruto de terceiro neste
documento; nenhum código de terceiro copiado; sem merge/master; sem ordem
real; sem instalar APK por agente. Arquivo do X-Bot contém credencial
embutida segundo a análise anterior — não compartilhar esse pacote.

## 7. Conclusão

**PARCIALMENTE CONCLUÍDA** — ideias associadas e roadmap registrado na ponte;
X-Bot limpo implementado, tokens/memecoin em análise paper, MHI reprovada,
backtest Multiativos reprovado para real. Aguardando revisão do ChatGPT/equipe
e decisões expressas de Wilson (risco, validação física e próxima etapa).
