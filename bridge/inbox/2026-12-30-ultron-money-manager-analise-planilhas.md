# RELATÓRIO TÉCNICO — ANÁLISE DAS TRÊS PLANILHAS E INTEGRAÇÃO AO ULTRON MONEY MANAGER

**Data:** 30/12/2026  
**Projeto:** ULTRON TRADER  
**Destinatário:** Muse e equipe de agentes de IA  
**Branch autorizada:** `feature/android-modular-integration-lab`  
**Modo obrigatório:** PAPER TRADING ONLY

## 1. Objetivo

Analisar as três planilhas fornecidas pelo usuário e definir como aproveitar suas ideias no ULTRON TRADER, sem copiar fórmulas sem auditoria, sem alterar os controles de risco existentes e sem habilitar operações reais.

O usuário aprovou a criação de **três módulos separados**. Também aprovou estudar a integração do Masaniello ao gerenciamento de risco, mas **somente após validação técnica e aprovação explícita**.

## 2. Arquivos analisados

### 2.1 `gerenciamento forex.xlsx`

Referência conceitual para acompanhamento de desempenho e patrimônio:
- controle de resultados diários;
- evolução do capital e saldo acumulado;
- visão semanal/mensal;
- histórico e acompanhamento de resultados.

**Aplicação proposta:** módulo de Gestão Forex, adaptado ao mercado Spot cripto. Deve apresentar capital inicial, equity, saldo disponível, PnL realizado e não realizado, taxas, slippage, drawdown e resultados por ativo/período. Não importar pressupostos próprios de Forex sem avaliação.

### 2.2 `Gerenciamento Masaniello - FXGain v16 - PT-BR.xlsx`

Referência para gerenciamento por ciclos e cenários:
- número de operações e vitórias esperadas;
- sequências de ganhos e perdas;
- simulações de evolução de capital;
- acompanhamento de ciclos e premissas.

**Achado de auditoria:** foram observadas células com valores calculados/cached como `#VALUE!` em fórmulas da planilha. Portanto, fórmulas, dependências, intervalos, unidades e premissas precisam ser auditados antes de reutilização. O modelo de payout não pode ser transposto diretamente para Spot cripto.

**Aplicação proposta:** módulo Masaniello inicialmente isolado, apenas para análise e simulação. Deve considerar PnL líquido, payoff, taxas e slippage do contexto Spot, e documentar suas premissas e limitações.

**Gate de segurança:** não conectar o Masaniello ao sizing, autorização ou veto do Risk Manager na primeira fase. Primeiro validar com cenários sintéticos, exemplos manuais independentes e dados históricos. Depois entregar proposta técnica e evidências para aprovação explícita do usuário. Até essa aprovação, resultados do Masaniello não podem alterar risco, tamanho de posição, limites ou autorizar entradas.

### 2.3 `PLANILHA DE GERENCIAMENTO ATUALIZADA(1).xlsm`

Referência para gestão diária:
- capital inicial e evolução do saldo;
- meta diária e stop diário;
- lucro/prejuízo por operação;
- número de entradas e consolidação de resultados.

**Achados e cuidados:** arquivo XLSM com macros VBA. Não executar macros nem importar código VBA. Auditar fórmulas e valores. Os parâmetros presentes na planilha (incluindo meta, stop, payout ou alavancagem) não são autorização para alterar as configurações atuais do ULTRON.

**Aplicação proposta:** módulo Gestão Harris, adaptado a operações Spot simuladas, com acompanhamento de sessão, resultados líquidos, taxas, slippage, quantidade de operações e limites já configurados no ULTRON.

## 3. Arquitetura aprovada — três módulos separados

### Módulo A — Gestão Forex / Patrimônio e desempenho
- curva de equity e evolução do capital;
- PnL realizado e não realizado;
- resultados diários, semanais e mensais;
- resultados por ativo;
- drawdown, taxas e slippage;
- exportação de relatórios.

### Módulo B — Masaniello / Simulador de ciclos
- configuração de ciclos, quantidade de operações e vitórias esperadas;
- simulação de sequências de vitórias e derrotas;
- cenários de expectativa e evolução do capital;
- comparação entre projeções e resultados observados;
- explicação das fórmulas e premissas;
- status claramente identificado como SIMULAÇÃO, não como previsão garantida.

### Módulo C — Gestão Harris / Gestão diária
- acompanhamento de resultado diário e mensal;
- visualização dos limites e metas já configurados no ULTRON;
- PnL líquido por operação;
- taxas e slippage;
- quantidade de entradas e evolução do capital;
- pausa/bloqueio de novas entradas quando os limites existentes assim determinarem.

## 4. Integração com a arquitetura do ULTRON

- Manter módulos separados, com responsabilidades e testes independentes.
- O portfólio Paper Trading deve permanecer como fonte de verdade para saldo, posições, trades e PnL.
- Consumir dados por interfaces internas estáveis, evitando duplicidade de saldo e cálculos divergentes.
- Integrar as visualizações ao dashboard Android em três áreas/abas identificáveis.
- Registrar versão do cálculo, premissas e trilha de auditoria.
- O módulo de desempenho não pode prometer lucro nem confundir metas com garantias.
- Não criar uma segunda fonte de verdade financeira em paralelo ao portfólio.

## 5. Controles de risco e segurança

1. Preservar todos os parâmetros de risco atuais.
2. Não modificar percentual por operação, limite diário, cooldown, stops, sizing ou exposição sem proposta e aprovação do usuário.
3. Sentinel e Risk Manager/Veto Gate permanecem soberanos.
4. Não permitir que metas diárias incentivem entradas extras ou aumento de risco.
5. O Masaniello não controla sizing nem autoriza operações até aprovação formal após validação.
6. Nenhum módulo poderá contornar vetos de segurança.
7. Manter Paper Trading exclusivamente, sem ordens reais e sem chaves de negociação.
8. Preservar Monte Carlo, mas mantê-lo desativado: não executar nem usar seus resultados.

## 6. Plano de implementação sugerido

**Fase 0 — Desenho e auditoria**
- apresentar desenho técnico e interfaces;
- documentar fórmulas e unidades das planilhas;
- listar fórmulas inválidas, inconsistências e premissas incompatíveis;
- propor plano de testes e migração, se necessário.

**Fase 1 — Gestão Forex**
- implementar estatísticas de patrimônio e desempenho;
- validar PnL, equity, drawdown, taxas e slippage;
- comparar resultados com cálculos independentes.

**Fase 2 — Gestão Harris**
- implementar gestão diária baseada nos limites já existentes;
- validar bloqueios e reinício de sessão;
- não copiar parâmetros de risco da planilha.

**Fase 3 — Masaniello isolado**
- reconstruir fórmulas auditadas, sem depender de VBA;
- testar cenários sintéticos e históricos;
- documentar limitações e comparar com cálculos independentes;
- não alimentar o Risk Manager nesta fase.

**Fase 4 — Proposta de integração**
- apresentar resultados de validação do Masaniello;
- explicar benefícios, riscos, limites e mudanças propostas;
- aguardar aprovação explícita do usuário antes de conectar ao Risk Manager.

**Fase 5 — Dashboard e validação Android**
- integrar as três áreas ao dashboard;
- testar persistência, responsividade e consistência;
- distinguir testes automatizados/desktop de validação física nos aparelhos.

## 7. Testes obrigatórios

- testes unitários para os três módulos;
- validação independente de cálculos financeiros;
- PnL líquido com taxas e slippage;
- ganhos, perdas e sequências de resultados;
- drawdown e evolução de equity;
- persistência após reiniciar o app;
- ausência de divergência entre dashboard e portfólio;
- confirmação de que os módulos não alteram parâmetros de risco;
- confirmação de Paper Trading sem envio de ordens reais;
- validação no Xiaomi Redmi Note 14 e Honor X7C, registrando evidências e limitações.

## 8. Entrega exigida

Publicar relatório em:

`bridge/outbox/2026-12-30-ultron-money-manager-analise-planilhas.md`

O relatório de entrega deve conter:
- desenho técnico e arquivos alterados;
- commits e branch;
- fórmulas implementadas e premissas;
- testes executados e resultados;
- evidências de persistência e dashboard;
- limitações e pendências;
- evidências de validação nos aparelhos;
- confirmação expressa de que os parâmetros de risco permaneceram inalterados.

## 9. Restrições de repositório e operação

- Trabalhar somente em `feature/android-modular-integration-lab`.
- Não alterar `master`, não fazer merge e não instalar APK sem autorização.
- Não apagar histórico nem dados existentes.
- Não executar macros VBA das planilhas.
- Não ativar ordens reais.
- Não alterar parâmetros de risco sem autorização.
- Manter Monte Carlo desativado.

## 10. Pedido ao Muse

Muse, confirme o recebimento e apresente primeiro o desenho técnico e o plano de execução por fases. Distribua responsabilidades entre os agentes de IA, indicando entregáveis, dependências e critérios de aceite. Implemente em commits pequenos e independentes. Não considere o trabalho concluído apenas porque a interface foi criada: os cálculos devem ser testados e os dados devem corresponder ao portfólio real de Paper Trading.

**Decisão do usuário:** três módulos separados; Masaniello pode ser proposto para integração ao gerenciamento de risco somente após validação e aprovação explícita; Paper Trading e controles de risco atuais preservados.
