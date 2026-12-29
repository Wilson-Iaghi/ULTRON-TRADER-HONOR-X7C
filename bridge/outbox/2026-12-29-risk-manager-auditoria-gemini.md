# Relatório técnico: Risk Manager + parecer do Gemini

Data: 2026-12-29. Testes na máquina do Muse, sem rede, sem celular.
Código isolado (termux/risk_manager.py), sem push de produção e sem
alterar motor ativo, Bridge ou ULTRON CONNECT.

## Problema corrigido

No cenário de referência (equity 50, preço 100, ATR 2, risco 0,5%,
fee 0,1%, slippage 0,05%), o dimensionamento anterior gerava perda
de ~0,2705 USDT, acima do orçamento de 0,25. O novo módulo inclui
slippage adverso e taxas dos dois lados na perda por unidade e
aplica teto de affordability (custo de entrada <= capital).

Resultado de referência: quantidade 0,077028, entrada 100,05, stop
97,05, saída estimada 97,0015, perda estimada no stop = 0,25 USDT
(exatamente o orçamento), custo de entrada 7,71 USDT,
affordability_ok e within_risk_limit verdadeiros, paper_only.

## Testes executados: 4 OK (módulo) — suíte completa no relatório

Referência com implementação independente, fee/slippage zero e
altos, teto de affordability com stop apertado, inválidos (zero,
negativo, NaN, infinito, string), risco acima do limite e stop não
positivo. Stop não garante perda máxima: gaps/liquidez podem
executar pior que o modelado.

## Parecer do Gemini (chamada real, gemini-3.5-flash-lite)

Veredito: APROVADO, severidade baixa. Findings: validação robusta
(NaN/infinito/bool), matemática da perda por unidade correta com
slippage e taxas nas duas pontas, teto de affordability garante
custo <= capital, limites rígidos de risco/fee/slippage, edge cases
capturados por ValueError.

Avaliação do Muse: parecer coerente com os testes executados; é
evidência adicional, não substitui teste nem revisão do ChatGPT.
Ressalva própria: quantidade sem arredondamento de lote — ao integrar
a uma venue real (fora de escopo, paper apenas), arredondar para
baixo e revalidar o orçamento.

## Próximo passo

Revisão final do ChatGPT. Integração ao motor somente com
autorização específica e testes contra o motor antes do celular.

## Handoff (ULTRON_PROTOCOL.md, seção 7)

1. **Tarefa e objetivo:** Risk Manager isolado de dimensionamento
   LONG paper trading + auditoria independente Gemini.
2. **Status:** parcial — módulo e testes prontos e auditados; sem
   push de código de produção e sem integração ao motor, conforme
   protocolo. Revisão final do ChatGPT pendente.
3. **Arquivos criados/modificados:** termux/risk_manager.py e
   termux/test_risk_manager.py (laboratório local, não publicados);
   este relatório na outbox.
4. **Branch e commit exatos:** relatório em master, commit e410724;
   código somente local, sem commit.
5. **Comandos executados:** python3 -m unittest test_risk_manager -v;
   python3 -m unittest discover -s termux; chamada real ao Gemini
   via conector com cofre seguro.
6. **Matriz de testes:** referência perda<=0,25 esperado/obtido
   0,25 PASS; entry_cost<=equity PASS; affordability com stop
   apertado PASS; inválidos/NaN/infinito/tipos PASS (ValueError);
   risco acima do limite PASS; stop não positivo PASS; suíte
   completa 48 testes PASS. Validação no celular: NÃO EXECUTADO.
7. **Findings e limitações:** quantidade sem arredondamento de lote;
   stop não garante perda máxima (gaps/liquidez); expectancy da
   estratégia segue negativa observada (-0,107R), sem certeza
   universal sobre o futuro.
8. **Auditoria Gemini:** chamada real, gemini-3.5-flash-lite,
   veredito APROVADO severidade baixa, findings no corpo do
   relatório. Sem credenciais expostas.
9. **O que não foi alterado:** motor ativo ~/ultron, Bridge V3/V3.1,
   ULTRON CONNECT, SQLite, backups, Android/Kivy, APK.
10. **Próximo passo recomendado:** revisão do ChatGPT; integração ao
    motor somente com autorização específica do usuário e testes
    contra o motor antes do celular.
11. **Bloco atualizado da Seção 3:** Risk Manager isolado implementado
    e testado fora do celular (4 testes do módulo, 48 da suíte),
    auditado pelo Gemini com APROVADO; integração ao motor e
    validação no HONOR X7c pendentes de autorização.
