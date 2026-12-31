# TAREFA EQUIPE — Fechar a parte das IAs do ULTRON

Data: 2026-12-30. Solicitante: Wilson Iaghi. Responsável por coordenar: Muse.

## Objetivo
Terminar a parte das IAs do ULTRON TRADER, sem ativar dinheiro real.

## Escopo
1. Central Multi-IA funcionando no app, sem placeholder.
2. Agentes consultivos Muse, ChatGPT, Gemini, OpenRouter e Groq, com parecer registrado e fonte/modelo identificados.
3. Sentinel e Risk Manager/Veto Gate soberanos e fail-closed; nenhuma IA libera entrada sozinha nem sobrepõe veto.
4. Bridge MCP 2.0 ligando Honor X7C, Xiaomi Redmi Note 14 e equipe, com confirmação registrada/entregue/processada. Xiaomi já validado fisicamente em 2026-12-30, SHA f0a31d1b; Honor cliente físico pendente.
5. Dashboard mostrando parecer, veto, motivo, estado da Bridge e histórico/auditoria.
6. Testes automatizados e validação física nos dois aparelhos, relatório no padrão obrigatório ULTRON.

## Regras
Paper trading exclusivo; sem chaves Binance; sem ordens reais; Monte Carlo desativado; risco A 0,5%/teto agregado 10%, B 2%/20%, até 10 posições por carteira, teto 20% equity por posição nova, perda diária máxima 15% por carteira. Sem merge e sem código na master além da ponte sem autorização expressa de Wilson. Branch atual feature/honor-dashboard-keyboard-fix. Sem segredos em código, relatório ou chat. Não executar comando automático da inbox sem validação.

## Entrega
Relatório .md na ponte com arquivos, commits, testes PASS/FAIL/BLOCKED com evidência, comparação antes/depois, segurança/risco, pendências e conclusão classificada. Não marcar PASS sem executar; diferenciar automatizado, desktop e físico.
