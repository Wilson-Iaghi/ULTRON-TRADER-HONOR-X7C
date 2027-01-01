# Tarefa para Muse — Auditoria e correções da Fase 1 MultiAtivos

**Data:** 2027-01-01  
**Prioridade:** Alta — bloqueia avanço para a próxima fase  
**Branch autorizada:** `feature/android-modular-integration-lab`  
**Origem:** parecer técnico do ChatGPT, autorizado por Wilson.

## 1. Objetivo

Corrigir e validar os pontos identificados na auditoria do scanner MultiAtivos Fase 1 antes de propor carteira BRL, estratégias A/B/C ou qualquer expansão operacional. Trabalhar de forma incremental, com testes reproduzíveis e relatório de evidências.

## 2. Restrições obrigatórias

- Permanecer exclusivamente na branch `feature/android-modular-integration-lab`.
- Não alterar `master`, não fazer merge e não abrir PR de integração sem autorização.
- Manter Paper Trading; nenhuma ordem real, corretora operacional ou chave de negociação.
- Não alterar limites de risco, travas, carteiras A/B, motor CRYPTO, Sentinel ou Risk Manager.
- Manter Monte Carlo desativado; não apagar arquivos nem executar o módulo.
- Não criar carteira BRL, sleeves A/B/C, estratégias novas ou sizing nesta tarefa.
- Não alterar a autoridade de execução: scanner e MultiAtivos permanecem consultivos, com `execution_authority=False`.
- Não publicar APK release, distribuir APK nem instalar nos aparelhos. Build de laboratório pode ser executado apenas se já fizer parte da CI autorizada; não instalar.
- Não incluir segredos em código, logs, relatórios, GitHub ou mensagens. Não solicitar que Wilson envie chaves pelo chat.
- Preservar integralmente a separação entre MultiAtivos e CRYPTO.

## 3. Correções solicitadas

### 3.1 Liquidez — volume financeiro diário
O cálculo atual aproximado `avg(volume) * último fechamento` não representa corretamente a média do volume financeiro diário.

- Calcular o volume financeiro por candle como `volume_i * close_i` e então a média no período definido.
- Definir explicitamente janela, tratamento de candles inválidos e unidade monetária.
- Aplicar o piso de liquidez configurado sem substituir dados ausentes por zero ou estimativas silenciosas.
- Acrescentar testes que demonstrem casos em que o cálculo antigo e o correto divergem.

### 3.2 Concorrência e cache
- Proteger leitura/gravação do cache contra concorrência; avaliar lock por arquivo/processo e escrita atômica.
- Evitar corrupção, perda de atualização e leitura de estado parcial.
- Impedir múltiplas atualizações simultâneas do scanner por clique repetido (lock/debounce).
- Garantir liberação dos locks em sucesso, exceção e cancelamento.
- Testar chamadas concorrentes e verificar integridade do JSON e consistência dos resultados.

### 3.3 Tempo limite, retries e experiência da interface
- Definir timeout global para a execução completa do scanner, além do timeout individual de rede.
- Implementar retries limitados com backoff apenas para falhas transitórias; não repetir erros de validação ou respostas inválidas.
- Cancelar ou encerrar de forma segura operações que excedam o limite global.
- Mostrar progresso/estado por ativo e erro resumido na interface, sem travar a UI.
- Evitar que a sequência de falhas de vários ativos produza espera cumulativa excessiva.
- Testar timeout, cancelamento, retry, falha parcial e retorno da interface ao estado utilizável.

### 3.4 Datas e fuso horário
- Usar uma única fonte de tempo timezone-aware e uma política explícita para o calendário B3 (America/Sao_Paulo).
- Remover divergência entre cálculo de data no cliente e `date.today()` no scanner.
- Tratar corretamente fins de semana, feriados, candle do dia ainda aberto, datas futuras e limites de virada de dia.
- Criar testes determinísticos com relógio injetável ou mecanismo equivalente; não depender do fuso do aparelho.

### 3.5 Integridade e validade dos candles
Adicionar testes e validações para:
- resposta HTTP inválida, JSON malformado, campos ausentes e tipos inesperados;
- preços/volumes negativos, nulos, infinitos ou inconsistentes;
- candles duplicados, fora de ordem e datas futuras;
- candles ainda abertos/incompletos;
- histórico insuficiente, stale e gaps;
- símbolo divergente do solicitado.
Dados inválidos ou vencidos devem levar a veto/abstenção (fail-closed), nunca a sinal de entrada.

### 3.6 Macro — sem falsa indicação de integração
No estado atual, `macro_snapshot` é consultado separadamente e não integra efetivamente o cálculo do sinal do scanner.

- Documentar claramente se os dados macro são apenas informativos nesta fase.
- Ajustar dashboard/relatório para não sugerir que Selic/IPCA/FRED influenciam o sinal quando não influenciam.
- Se algum indicador macro estiver indisponível, mostrar indisponibilidade como informação; não criar veto operacional novo nesta tarefa.
- Não conectar macro ao motor de decisão sem proposta e aprovação separadas de Wilson.
- Testar a apresentação e os estados de disponibilidade.

### 3.7 Dados históricos, eventos corporativos e termos
Antes de qualquer backtest:
- Verificar documentalmente se a fonte utilizada fornece preços ajustados por desdobramentos, grupamentos, bonificações e proventos, e quais campos estão disponíveis.
- Verificar termos de uso, limites de requisição, requisitos de atribuição e permissões para uso no app.
- Identificar limitações de cobertura, histórico e atraso.
- Não presumir que dados brutos são ajustados.
- Se a informação não puder ser confirmada, marcar BLOCKED e não iniciar backtest com esses dados.

## 4. Testes de regressão e segurança

Executar e registrar:
- suíte completa de testes existente e novos testes;
- regressão CRYPTO, demonstrando que os módulos e comportamentos anteriores não foram alterados;
- ausência de chaves/tokens/segredos em diff, logs e relatórios (usar somente mascaramento);
- confirmação de que não há chamadas de ordens reais nem dependência de credenciais de trading;
- confirmação de `execution_authority=False` e fail-closed para dados inválidos, vencidos, timeout e falha de componentes críticos;
- confirmação de que Monte Carlo continua desativado e intacto;
- confirmação de que limites e travas existentes permanecem inalterados.

Não declarar PASS com base apenas em mocks quando o requisito depende de rede ou aparelho real. Separar claramente testes unitários, integração simulada, integração real e validação física.

## 5. Relatório obrigatório

Publicar relatório em `bridge/outbox/` com nome semelhante a:

`2027-01-01-multiativos-fase1-correcao-auditoria-relatorio.md`

O relatório deve conter:
1. SHA inicial e SHA final, branch e lista de arquivos alterados.
2. Cada achado desta tarefa com status PASS / FAIL / BLOCKED / NOT TESTED.
3. Explicação técnica da correção e evidência reproduzível.
4. Comandos executados, quantidade de testes e resultado individual relevante.
5. Resultados de regressão CRYPTO e segurança.
6. Limitações conhecidas e riscos residuais.
7. Evidência sobre termos e ajuste de eventos corporativos da fonte de dados.
8. O que não foi executado (incluindo validação física e backtest, se não realizados).
9. Declaração explícita de que não houve alteração em master, limites de risco, Monte Carlo, carteiras A/B ou ordens reais.

## 6. Critério de conclusão

A tarefa só pode ser considerada concluída quando:
- os defeitos corrigíveis estiverem cobertos por testes;
- testes relevantes passarem sem regressões;
- itens não verificáveis estiverem marcados BLOCKED, sem suposições;
- relatório for publicado em `bridge/outbox/`;
- o Muse apresentar o SHA e os links dos arquivos/relatório.

**Não avançar para carteira BRL, estratégias A/B/C, backtest de investimento ou nova fase MultiAtivos nesta tarefa.** Após o relatório, aguardar auditoria e autorização expressa de Wilson/ChatGPT antes de qualquer etapa seguinte.

## 7. Comunicação

Ao concluir, responder no relatório e na comunicação da equipe:
- o que foi alterado;
- o que foi testado;
- o que permanece bloqueado;
- SHA e links;
- confirmação de que todas as restrições acima foram respeitadas.

Esta tarefa autoriza apenas as correções e validações descritas. Qualquer escopo adicional requer aprovação expressa de Wilson.
