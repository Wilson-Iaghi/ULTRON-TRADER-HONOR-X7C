# Solicitação de verificação — diagnóstico comparativo HONOR X7c e Xiaomi Redmi Note 14
**Data:** 30/12/2026  
**Prioridade:** alta — verificar e devolver relatório ainda hoje  
**Destino:** Muse / equipe ULTRON  
**Branch autorizada para este registro:** `feature/android-modular-integration-lab`

## Objetivo
Investigar as falhas observadas pelo usuário em dois aparelhos e propor/corrigir somente na branch de laboratório, com evidências reproduzíveis. Não executar operações reais.

## Evidências fornecidas pelo usuário

### HONOR X7c
Capturas da Central Multi-IA e da tela de configurações mostram:
- Gemini: `ABSTENCAO_OU_FALHA / AGUARDAR` (589 ms).
- OpenRouter: `ABSTENCAO_OU_FALHA / AGUARDAR` (137 ms).
- Consenso: `DIVERGENCIA_OU_ABSTENCAO`.
- Erro de consulta de mercado: `URLError: <urlopen error [Errno 103] Software caused connection abort>`.
- Aplicativo informa nova tentativa em 30 segundos e `Paper Trading bloqueado`.

### Xiaomi Redmi Note 14
Capturas posteriores mostram:
- Interface e dashboard carregados; saldo e patrimônio simulados em 50 USDT, PNL 0 USDT.
- Preços do scanner apresentados e horário de atualização 08:50:20.
- Scanner exibiu HYPEUSDT e STRKUSDT com rótulo `COMPRA` naquela captura (isso é sinal do scanner, não evidência de ordem executada).
- Gemini: `ABSTENCAO_OU_FALHA / AGUARDAR` (9 ms).
- OpenRouter: `ABSTENCAO_OU_FALHA / AGUARDAR` (6 ms).
- Consenso: `DIVERGENCIA_OU_ABSTENCAO`.
- A tela mostra risco por operação 0,5%, varredura 30 segundos, trava diária 1,50 USDT, taxa estimada 0,10%/lado e slippage estimado 0,05%/lado.

## Interpretação que deve ser preservada
1. O erro Errno 103 foi observado no HONOR. A captura do Xiaomi mostra atualização de mercado naquele momento; isso sugere diferença de conectividade/ambiente, mas não prova causa exclusiva do aparelho.
2. A abstenção/falha da Central Multi-IA aparece nos dois aparelhos e merece investigação comum.
3. Latências exibidas (inclusive 9 ms e 6 ms) não comprovam, isoladamente, que houve chamada real bem-sucedida ao Gemini ou OpenRouter.
4. Sinais `COMPRA` no scanner não significam que uma operação foi executada.

## Tarefas solicitadas ao Muse — verificar ainda hoje

### A. Conectividade de mercado / Binance
- Reproduzir ou investigar o `Errno 103` no HONOR X7c.
- Verificar DNS, conexão TCP, TLS, timeout, interrupção pelo sistema/rede e resposta HTTP, distinguindo cada classe de erro.
- Avaliar timeout explícito, reconexão e retentativas com backoff limitado; evitar loop agressivo a cada 30 s quando a rede estiver indisponível.
- Exibir horário da última cotação válida e indicador claro de dado atualizado/desatualizado.
- Bloquear entradas simuladas quando dados estiverem ausentes ou vencidos; liberar somente após recuperação e nova validação dos dados.

### B. Gemini e OpenRouter — integração real
- Verificar no código e nos logs se as chamadas saem de fato para os endpoints configurados.
- Testar cada provedor separadamente, usando credenciais já configuradas pelo usuário no aparelho/ambiente de teste; nunca copiar, registrar ou imprimir chaves.
- Registrar apenas metadados seguros: provedor, modelo (se disponível), horário, duração, status HTTP, categoria de erro e se a resposta foi válida.
- Diferenciar explicitamente: chave ausente/inválida (401/403), limite (429), indisponibilidade (5xx), timeout/rede, resposta vazia, JSON inválido e abstenção legítima do modelo.
- Não tratar latência baixa como sucesso. Confirmar sucesso somente com resposta válida do provedor e validação do conteúdo.
- Verificar por que ambos os agentes retornam `ABSTENCAO_OU_FALHA / AGUARDAR` nos dois aparelhos.

### C. Consenso e observabilidade
- Exibir motivo individual e estado técnico de cada agente (não chamado, sucesso, abstenção, falha).
- Explicar o motivo do consenso `DIVERGENCIA_OU_ABSTENCAO`.
- Criar/aperfeiçoar logs consultáveis no app com horário, ativo, agente, status, latência, categoria de erro e decisão, sem segredos.
- Separar falha de dados de mercado de falha de provedor de IA.

### D. Validação comparativa
Executar e documentar, sem instalar APK nem exigir ação destrutiva:
- testes automatizados;
- teste de integração com chamadas reais aos provedores, somente se houver credenciais de teste já configuradas e sem revelar valores;
- validação manual no HONOR X7c;
- validação manual no Xiaomi Redmi Note 14.
Para cada tipo, identificar claramente o que foi testado, ambiente, horário, resultado e evidência. Se não houver acesso físico aos aparelhos ou credenciais, marcar como **não validado**, sem presumir sucesso.

## Critérios de aceite
- Recuperação de conexão demonstrada ou causa do Errno 103 identificada com evidência.
- Estado de cotação obsoleta detectado e bloqueio seguro confirmado.
- Gemini e OpenRouter classificados individualmente com evidência de chamada real ou motivo objetivo para não chamada/falha.
- Consenso explica a abstenção/divergência.
- Relatório final em `bridge/outbox` com links para execução de testes, logs sanitizados e APK de laboratório (se gerado).
- Separar obrigatoriamente: **testes automatizados**, **chamadas reais a provedores de IA** e **validação física em cada aparelho**.

## Restrições obrigatórias
- **PAPER TRADING ONLY**: nenhuma ordem real e nenhuma chave de exchange.
- Não alterar `master`, motor ativo, nem Bridge V3/V3.1.
- Trabalhar somente na branch `feature/android-modular-integration-lab`.
- Não instalar APK nos aparelhos.
- Não expor, registrar ou incluir segredos, tokens, chaves ou cabeçalhos de autenticação nos relatórios.
- Não executar nem ativar Monte Carlo; manter o módulo preservado e desativado.
- Não executar tarefas fora do escopo desta investigação.
- Não fazer merge. Qualquer correção deve ficar isolada na branch de laboratório e ser reportada antes de qualquer integração.

## Retorno esperado
Publicar em `bridge/outbox` um relatório datado ainda hoje, contendo diagnóstico, alterações (se autorizadas e necessárias), comandos/testes executados, resultados, limitações, links diretos e a classificação inequívoca de cada evidência. Se não for possível validar algum item hoje, indicar exatamente o bloqueio e o próximo passo — sem declarar concluído.
