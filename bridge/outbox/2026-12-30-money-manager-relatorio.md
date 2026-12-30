# ULTRON Money Manager — Forex, Harris e Masaniello

- Data: 2026-12-30
- Versão: app 1.4.0
- Agente responsável: Muse (conta principal do Wilson)

## Identificação

Branch `feature/honor-dashboard-keyboard-fix` (decisão de Wilson,
prevalecendo sobre o pedido de branch lab). Commits: `e9a6dde`
(módulos e testes) e `744a533` (aba/painel no dashboard e versão
1.4.0). Sem código na master, sem merge; somente relatórios na ponte.
Build 1.3.0 anterior entregue com relatório próprio já publicado.

## Resumo executivo

Três módulos independentes de acompanhamento, somente leitura sobre o
ledger paper real das carteiras A/B: Gestão Forex, Gestão Harris e
simulador Masaniello sem autoridade sobre risco ou entradas. Aba e
painel Money Manager no dashboard Android. APK 1.4.0 compilado.

## Diagnóstico técnico

As três planilhas mencionadas (Forex, Masaniello, Harris) não foram
localizadas na ponte, no repositório nem no workspace em 2026-12-30.
Portanto nenhuma auditoria de planilha é declarada: Forex/Harris foram
implementados a partir do ledger paper real e o Masaniello como
simulador com fórmulas documentadas, pendente de auditoria contra as
planilhas quando forem fornecidas.

Divisão de responsabilidades: Muse arquitetura/integração, cálculos,
dashboard e testes; ChatGPT arquitetura/auditoria; Gemini e
OpenRouter parecer independente; Sentinel/Risk veto; QA validação em
aparelho por Wilson com prints.

## Implementação

- `ultron/money_manager.py`: reconciliação caixa/equity/taxas/PnL;
  Forex com patrimônio, evolução diária/semanal/mensal, desempenho
  por ativo, histórico e curva de capital; Harris com operações do
  dia, PnL líquido, taxas, meta de acompanhamento opcional e
  distância do limite de perda diária vigente (somente exibição);
  Masaniello com fórmulas documentadas no código: h(r,m) =
  P(Binomial(r, 1/odd) >= m), aposta = alvo * (h(r,m) - h(r-1,m)),
  alvo = lucro-alvo / (1 - h(n,w)), invariante banca - alvo*h
  constante, inviabilidade sinalizada sem apostar além da banca.
- `main.py`: aba Money Manager e painel com dados reais, atualizado
  junto do histórico A/B; histórico persiste no ledger existente e
  volta ao reabrir.
- `tests/test_money_manager.py`: 8 testes novos financeiros,
  matemáticos e de formatação.
- APK 1.4.0: 22.046.164 bytes, SHA-256
  77276d5ab9b50f93bb5da530a9697971934679027406e0bcb00f20d6d20e2687;
  zip 21.951.811 bytes, SHA-256
  ac2b84337bac4fba4b8ecd5b5c56bcea4d10703d28e7d1635122b1df5ec52838.
  Mesmo certificado debug do APK 1.3.0 (keystore preservada no
  workspace de build); difere do 1.2.0, ver alerta no relatório do
  build 1.3.0.

## Testes e validações

| Teste | Resultado | Evidência |
|---|---|---|
| Suíte automatizada completa (desktop) | PASS | 92 testes OK, incluindo 8 novos do Money Manager |
| Reconciliação caixa/equity/PnL | PASS | Teste automatizado com ledger A/B simulado |
| Masaniello: lucro-alvo independente da sequência | PASS | Teste automatizado, banca final 55,00 em duas sequências |
| Masaniello: casos extremos e inviabilidade | PASS | Testes automatizados de odd/meta/banca inválidas |
| Compilação APK 1.4.0 | PASS | BUILD SUCCESSFUL, versão e bundle conferidos |
| Auditoria contra planilhas originais | BLOCKED | Planilhas não localizadas |
| Validação física Xiaomi/HONOR | BLOCKED | Aguardando instalação e prints de Wilson |

## Comparação antes/depois

Antes: caixa de entradas A/B sem visão gerencial consolidada.
Depois: patrimônio reconciliado, evolução por período, desempenho
por ativo, curva de capital, acompanhamento diário Harris e
simulador Masaniello isolado, sem mudar motor, risco ou entradas.

## Segurança e risco

Paper trading exclusivo, nenhuma ordem real, nenhuma chave Binance,
parâmetros de risco preservados (A até 0,5%/teto 10%, B até
2%/teto 20%, até 10 posições, valor máximo 20%/posição, perda
diária 15%), Sentinel/Risk soberanos, Monte Carlo desativado,
Masaniello sem integração ao Risk Manager, nenhum segredo exposto.

## Pendências

- Fornecer as três planilhas para auditoria das fórmulas.
- Wilson instalar o APK 1.4.0 e validar painel, fechar/reabrir e
  histórico nos aparelhos, com prints.
- Meta diária Harris ainda não definida por Wilson (acompanhamento
  funciona sem meta).
- Revisão do ChatGPT antes de qualquer merge.

## Próximas etapas

| Prioridade | Responsável | Critério |
|---|---|---|
| Alta | Wilson | Prints do Money Manager no Xiaomi/HONOR |
| Alta | Wilson/ChatGPT | Enviar planilhas para auditoria Masaniello |
| Média | Muse | Ajustes pós-validação e meta Harris se definida |
| Média | ChatGPT | Parecer de auditoria antes de merge |

## Conclusão

IMPLEMENTADA MAS NÃO VALIDADA — código, testes automatizados e APK
prontos; falta validação física nos aparelhos e auditoria contra as
planilhas originais.
