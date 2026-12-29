# Relatório: Sentinel/Risk como veto obrigatório + auditoria Gemini

Data: 2026-12-29. Ambiente dos testes: máquina do Muse (mock/local).
Nada instalado no celular; nenhum push de código de produção.

## Mapa do fluxo real (evidência, não nome)

- Motor que roda no celular: termux/ultron_server.py +
  strategy_engine.py. Não há Master AI nem agentes votando nele;
  proteções existentes são regras testadas (veto ATR, custo/stop,
  limites diário/semanal, kill switch, dados inválidos).
- Mesa de Agentes: heurísticas de dashboard em PRs draft do repo
  ANDROID; Sentinel lá é exibição de integridade, sem veto no motor.
- Portanto: veto formal de Sentinel/Risk ainda NÃO existia como
  contrato. Protótipo isolado criado para provar o contrato.

## Protótipo e contrato (termux/veto_gate.py, sem push)

decide(votes, sentinel, risk): veto, ausência, erro ou resposta
inválida de Sentinel ou Risk => entrada_simulada=False, com motivo,
responsável e timestamp. Nenhum voto positivo sobrepõe. Ambos
liberando + voto positivo => somente entrada paper trading.

## Testes mockados: 6 OK

1. Todos recomendam + Sentinel veta: bloqueado.
2. Todos recomendam + Risk veta: bloqueado.
3. Gemini recomenda + Sentinel veta: bloqueado; auditor aprova +
   Risk veta: bloqueado.
4. Sentinel/Risk None, vazio, texto ou tipo errado: bloqueio seguro.
5. Ambos liberam: entrada somente paper trading.
6. Sem voto positivo: sem entrada.
Busca no protótipo: sem ordem real, sem chave, sem endpoint privado.

## Auditoria independente Gemini (chamada real, payload mínimo)

Modelo gemini-3.5-flash-lite. Veredito: ALERTA, severidade média.
Razões: (1) especificar fail-closed na própria camada de veto;
(2) concorrência/race entre veto e apuração de votos;
(3) validação estrita paper vs live para evitar promoção acidental.

Avaliação crítica do Muse: alertas pertinentes. O protótipo já é
fail-closed por construção (qualquer coisa != liberado True bloqueia),
mas isso precisa de teste explícito de exceção na camada; race
condition não se aplica ao protótipo síncrono, mas se aplicará se
agentes rodarem em paralelo; paper/live deve ser trava de ambiente,
não flag solta. Opinião do modelo é evidência adicional, não prova.

## Rigor estatístico

Expectancy -0,107R é resultado observado (5 moedas, 9.000 candles
15m cada, custos modelados), evidência desfavorável para avançar,
não certeza universal sobre o futuro. Sem alteração de parâmetros
para mascarar o resultado.

## Próximo passo recomendado

Integrar veto_gate ao motor atrás de testes: exceção na camada de
veto = bloqueio, trava paper-only de ambiente e registro da decisão
no diário. Critério de aceite: suíte completa verde + os 6 casos
acima rodando contra o motor, antes de qualquer validação no celular.
