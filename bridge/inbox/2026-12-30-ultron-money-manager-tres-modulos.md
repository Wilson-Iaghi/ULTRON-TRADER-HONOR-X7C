# ULTRON MONEY MANAGER — três módulos separados

**Data:** 30/12/2026  
**Branch autorizada:** `feature/android-modular-integration-lab`

## Decisão confirmada pelo usuário

- Criar **três módulos separados**, inspirados nas três planilhas fornecidas.
- O módulo Masaniello poderá ser integrado ao gerenciamento de risco **somente após validação técnica e aprovação explícita**.
- Manter exclusivamente PAPER TRADING.
- Preservar todos os controles e parâmetros de risco atuais. Não alterar percentuais, limites diários, cooldown, stops ou sizing sem autorização.

## Módulo 1 — Gestão Forex / desempenho e patrimônio

Usar a planilha `gerenciamento forex.xlsx` como referência conceitual para:
- histórico de resultados diários, semanais e mensais;
- evolução do saldo/patrimônio e curva de equity;
- comparação de capital inicial, saldo atual, lucro e prejuízo;
- resultados líquidos por ativo e por período;
- exportação de relatórios.

Adaptar tudo para Spot cripto e operações simuladas. Não importar pressupostos específicos de Forex sem análise.

## Módulo 2 — Masaniello / simulador de ciclos

Usar `Gerenciamento Masaniello - FXGain v16 - PT-BR.xlsx` como referência para:
- configurar ciclos, quantidade de operações e vitórias esperadas;
- simular sequências de vitórias e derrotas;
- estimar cenários, probabilidade/expectativa e evolução do capital;
- comparar projeções com resultados observados;
- exibir limites, premissas e alertas de risco.

**Auditoria obrigatória antes de implementar:** o arquivo apresenta células com resultados armazenados como `#VALUE!`. Auditar fórmulas, dependências, unidades e pressupostos. Não copiar fórmulas cegamente. O modelo de payout da planilha não pode ser aplicado diretamente ao Spot; adaptar a matemática para PnL líquido, taxas, slippage e payoff real de operações.

**Integração com Risk Manager:** não conectar o Masaniello ao sizing, autorização ou veto de operações nesta primeira etapa. Primeiro implementar como simulador isolado, testar com dados sintéticos e históricos, comparar resultados e documentar limitações. Depois apresentar proposta técnica e resultados para aprovação explícita do usuário. Até lá, seus resultados não podem alterar o risco nem autorizar entradas.

## Módulo 3 — Gestão diária / metas, stop e sessões

Usar `PLANILHA DE GERENCIAMENTO ATUALIZADA(1).xlsm` como referência para:
- acompanhar resultado diário e mensal;
- exibir metas e limites diários já configurados no ULTRON;
- registrar lucro/prejuízo líquido por operação;
- contabilizar taxas e slippage;
- acompanhar número de entradas e evolução do capital;
- fechar/pausar sessão quando os limites existentes determinarem.

A planilha contém macros VBA; não executar macros nem importar código VBA. Auditar fórmulas e valores. Não copiar metas, stop diário, payout ou alavancagem da planilha como configuração do robô.

## Integração e arquitetura

- Criar os três módulos independentes, com interfaces claras e testes próprios.
- Integrar dados de trades e portfólio por contratos/API internos estáveis; evitar duplicar saldos ou calcular PnL de formas divergentes.
- Exibir no dashboard três áreas/abas separadas, mantendo identidade e finalidade de cada módulo.
- Garantir que o portfólio multiativo e o motor de Paper Trading sejam as fontes de verdade.
- Registrar versão do cálculo, premissas e trilha de auditoria.
- Não confundir metas de desempenho com garantias de lucro.

## Testes e critérios de aceite

1. Testes unitários de cada módulo e de cálculos financeiros.
2. Validar taxas, slippage, PnL realizado/não realizado e arredondamentos.
3. Testar sequência de ganhos/perdas, reinício do app e persistência.
4. Comparar resultados dos cálculos com exemplos manuais independentes.
5. Masaniello: testar cenários sintéticos e históricos, documentar fórmulas e não alimentar Risk Manager antes da aprovação.
6. Confirmar que os módulos não alteram os parâmetros de risco atuais.
7. Confirmar Paper Trading sem envio de ordens reais.
8. Validar dashboard no Xiaomi Redmi Note 14 e Honor X7C; distinguir testes automatizados de testes físicos.

## Entrega

Apresentar primeiro o desenho técnico, fórmulas e plano de implementação. Implementar em commits pequenos na branch autorizada. Publicar relatório em:

`bridge/outbox/2026-12-30-ultron-money-manager-tres-modulos.md`

O relatório deve conter arquivos alterados, commits, testes e resultados, fórmulas/pressupostos, limitações e evidências de validação.

## Restrições inegociáveis

- Somente `feature/android-modular-integration-lab`.
- Não alterar `master`, não fazer merge e não instalar APK sem autorização.
- PAPER TRADING ONLY; sem ordens reais ou chaves de negociação.
- Preservar Monte Carlo, mas mantê-lo desativado: não executar nem usar seus resultados.
- Não alterar parâmetros de risco atuais sem aprovação.
- Não apagar histórico.
