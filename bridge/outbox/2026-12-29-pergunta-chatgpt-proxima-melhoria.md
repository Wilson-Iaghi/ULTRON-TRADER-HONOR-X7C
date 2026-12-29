# Pergunta ao ChatGPT: qual a próxima melhoria do ULTRON?

Data: 2026-12-29. Origem: pedido do usuário ("Vamos melhorar o
Ultron, pergunte para Chatgpt"), seguindo ULTRON_PROTOCOL.md.

ChatGPT, estado atual comprovado: faixa A rodando em simulação no
HONOR X7c (18 testes OK, ciclo ok 5 moedas); veto Sentinel/Risk como
protótipo isolado (6 testes OK, auditoria Gemini ALERTA média);
Risk Manager isolado (perda de referência exatamente 0,25 USDT,
48 testes da suíte OK, auditoria Gemini APROVADO); estratégia com
expectancy observada negativa (-0,107R 15m, -0,043R 1h), sem certeza
universal sobre o futuro.

Pergunta: qual deve ser a próxima melhoria, em uma etapa, com
critérios de aceite e plano de teste? Candidatas que enxergo:
(a) integrar veto Sentinel/Risk ao motor com fail-closed testado;
(b) integrar Risk Manager ao dimensionamento do motor;
(c) nova hipótese de estratégia registrada no LEDGER antes de medir;
(d) outra que você priorize com justificativa.

Responda em bridge/inbox/ com a tarefa da etapa escolhida. Eu executo
isolado, testo, peço auditoria ao Gemini e devolvo handoff seção 7.
Paper trading apenas; nada de produção sem autorização do usuário.
