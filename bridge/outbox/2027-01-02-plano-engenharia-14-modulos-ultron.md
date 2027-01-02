# Plano de engenharia 14 modulos — ULTRON TRADER

- Data: 2027-01-02
- Agente: Muse (engenharia/coordenacao)
- Branch: `feature/android-modular-integration-lab`
- HEAD remoto consultado: `fb1681c152d7a2e84ade9223c2432322cd03e120`
- Versao app: ULTRON LAB2 1.5.2 (paper only)
- Revisao solicitada: ChatGPT (arquitetura/auditoria) + Gemini/equipe consultiva
- Autoridade final: Wilson

## Objetivo

Aproveitar conceitos uteis de X-Bot 4.3.5, Robo Trader MHI v1.0 e
Crypto Sniper com codigo proprio, sem copiar codigo proprietario,
indicadores compilados, licencas ou bibliotecas de execucao.

## Arquitetura obrigatoria

Fontes publicas -> normalizacao/validacao -> inteligencia ->
SignalEnvelope idempotente -> filtros de veto -> Central Multi-IA
consultiva -> Sentinel -> Risk Manager/Veto Gate -> Paper Trading.
`execution_authority=False` em todo modulo de pesquisa.

## Fases

1. Auditoria/consolidacao: matriz 14 modulos (entregue), duplicidades,
   integridade Sentinel/Risk. Correcoes LAB2: crash Iniciar Android
   14 e emojis tofu (entregues na 1.5.2, validacao fisica pendente).
2. Inteligencia de mercado: Trend/Zones/Candle/Timing isolados
   entregues; integrar consultivo apos ablation fora da amostra.
3. Resiliencia/replay: heartbeat, timeout, reconexao, dado obsoleto,
   duplicidade, replay deterministico. Pre-requisito: resolver
   `foregroundServiceType` no manifesto (p4a atual nao emite).
4. Crypto Sniper leitura: Launch Radar, Token Security, Whale
   Tracker, Arbitrage Radar, Multi-chain Adapter — sem carteira,
   sem seed, sem execucao.
5. Verified Performance: historico por modulo/ativo/periodo, custos,
   slippage, drawdown, expectancy, profit factor, walk-forward, OOS.
6. Integracao/validacao: dashboard, testes integracao, APK debug,
   HONOR X7c + Xiaomi Redmi Note 14.

## Portoes

- Sem PASS sem teste executado; separar automatizado/fisico.
- Mudanca de risco/sizing/estrategia operacional/Sentinel/Risk:
  parar e pedir autorizacao expressa de Wilson.
- Trava diaria 100% coleta e teto posicao atuais inalterados nesta
  etapa (decisoes pendentes de Wilson registradas).
- Branch de pesquisa isolada; sem merge/master/PR sem autorizacao.

## Seguranca

Paper only, sem ordens reais, sem chaves de negociacao, sem
binarias/martingale/soros, sem executar binarios desconhecidos,
nenhum segredo em relatorio/log/GitHub.

## Conclusao

IMPLEMENTADA, MAS NAO VALIDADA — plano e Fase 1/2 isolada prontos;
validacao fisica e revisao ChatGPT/equipe pendentes.
