# Complemento de configuração — modo Híbrido e posições simultâneas sem limite fixo

**Data:** 30/12/2026  
**Projeto:** ULTRON TRADER  
**Branch autorizada:** `feature/android-modular-integration-lab`

## Decisão confirmada pelo usuário

- **Modo de operação:** HÍBRIDO.
- **Limite de posições simultâneas:** sem limite fixo numérico.
- **Execução:** exclusivamente PAPER TRADING.
- **Controles de risco:** devem permanecer ativos e soberanos.

## Comportamento esperado do modo Híbrido

O ULTRON deve analisar automaticamente os ativos elegíveis, atualizar e classificar a Caixa de Oportunidades e preparar os parâmetros de cada operação simulada. A abertura de uma entrada paper deve ocorrer somente quando as regras de estratégia, elegibilidade, Sentinel e Risk Manager/Veto Gate forem satisfeitas. A interface deve permitir acompanhamento e intervenção do usuário, incluindo pausar novas entradas e encerrar posições simuladas conforme as regras implementadas.

Antes de implementar, Muse deve documentar claramente quais decisões são automáticas e quais exigem confirmação/intervenção do usuário. Não presumir autorização para ordens reais.

## Sem limite fixo não significa exposição ilimitada

Não implementar um teto arbitrário de 3, 5 ou 10 posições. A quantidade de posições abertas deve ser dinâmica e limitada pelos controles de risco já configurados e pelos recursos disponíveis no portfólio paper. Cada nova entrada deve ser recusada se violar qualquer limite global, por operação, de exposição, saldo disponível, liquidez, correlação/concentração (se já suportada) ou qualquer veto de segurança.

- Não aumentar, reduzir ou redefinir percentuais de risco, perda diária, cooldown, stop ou demais parâmetros atuais sem apresentar proposta e obter aprovação do usuário.
- Não contornar veto do Sentinel/Risk Manager para preencher posições.
- Se os controles atuais não definirem claramente exposição agregada e concorrência, apresentar proposta técnica com valores e justificativa antes de alterar o comportamento.
- Exibir no dashboard posições abertas, exposição agregada, risco agregado estimado, saldo livre, bloqueios e motivo de cada bloqueio.
- Garantir persistência e recuperação de múltiplas posições sem perda do histórico; migração do formato single-position deve ter backup e compatibilidade.

## Plano e validação solicitados

1. Muse deve confirmar o entendimento desta decisão e apresentar o desenho técnico para modo Híbrido e capacidade dinâmica.
2. Implementar em etapas pequenas, somente na branch autorizada.
3. Testar múltiplas entradas simultâneas em Paper Trading, inclusive bloqueio por risco/exposição, saldo insuficiente, reinício do app e recuperação das posições.
4. Atualizar a Caixa de Oportunidades para distinguir observação, oportunidade, entrada simulada aberta, bloqueada, expirada e encerrada.
5. Publicar relatório em `bridge/outbox/2026-12-30-modo-hibrido-posicoes-dinamicas.md`, com commit, arquivos alterados, testes executados e limitações.

## Restrições inegociáveis

- PAPER TRADING ONLY: sem ordens reais e sem chaves/API de negociação.
- Não alterar `master`, não fazer merge e não instalar APK sem autorização.
- Preservar o módulo Monte Carlo, mas mantê-lo desativado: não executar nem usar seus resultados.
- Não apagar histórico nem afrouxar controles de risco.
- Distinguir testes automatizados/desktop de validação física nos aparelhos.
