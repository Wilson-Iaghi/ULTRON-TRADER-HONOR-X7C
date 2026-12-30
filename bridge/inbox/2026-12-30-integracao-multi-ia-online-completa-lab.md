# Tarefa — Integração multi-IA online completa (LAB)

**Data:** 30/12/2026  
**Branch autorizada:** `feature/android-modular-integration-lab`  
**Modo obrigatório:** PAPER TRADING ONLY  
**Escopo:** laboratório isolado. Não alterar `master`, motor ativo, Bridge V3/V3.1, ULTRON CONNECT, APK de produção ou outros repositórios.

## Decisão aprovada
A arquitetura será **online**: o ULTRON consultará serviços de IA pela internet. Prioridade: **integração completa** entre Muse, Gemini, modelos via OpenRouter e agentes/coordenador ULTRON, com resultados visíveis e auditáveis.

## Objetivo
Construir uma camada de orquestração multi-IA funcional, não apenas telas ou stubs. Cada provedor deve ser chamado por adaptador próprio, produzir resposta estruturada e identificada, e entregar sua análise ao coordenador para comparação e síntese.

## Requisitos funcionais
1. Adaptadores independentes para Gemini e OpenRouter; integrar Muse por interface documentada e segura, sem presumir acesso direto a conversas privadas. Se Muse só puder comunicar por Bridge/GitHub, documentar e usar esse canal.
2. Consultas paralelas com timeout, limite de concorrência, retry limitado para erros transitórios, tratamento de 429/5xx, cancelamento e fallback seguro.
3. Contrato JSON versionado e validado: provider, model, timestamp, status, market/symbol/timeframe, bias, confidence, evidence, risks, invalidation, latency e error. Rejeitar campos inválidos, resposta vazia, truncada ou fora do schema.
4. Consensus com rastreabilidade: mostrar respostas individuais, concordâncias, divergências, evidências e motivos de abstenção. Não converter confiança declarada pelo modelo em probabilidade estatística.
5. Sentinel e Risk Manager permanecem independentes e soberanos. Nenhum LLM pode alterar risco, contornar veto, autorizar execução ou enviar ordens. Falha, timeout, resposta inválida ou divergência crítica deve resultar em AGUARDAR/BLOQUEAR.
6. Interface Android de laboratório: estado de cada provedor (online/offline/erro/limite), modelo utilizado, hora da última resposta, latência, resultado resumido e histórico de consenso. Não mostrar IA como conectada sem chamada real bem-sucedida.
7. Chaves somente em armazenamento seguro local/ambiente de execução; nunca embutir no APK, código, logs, relatórios ou Git. Nunca solicitar ao usuário que publique chaves.
8. Controle de custo e limites: permitir lista configurável de modelos, priorizar modelos selecionados pelo operador, respeitar limites de taxa e não fazer chamadas ilimitadas. Não trocar modelo silenciosamente.
9. Auditoria: registrar metadados, status, tempos e hashes/IDs de execução sem registrar segredos. Registrar quando cada opinião foi omitida e por quê.
10. O app permanece PAPER_ONLY, sem chaves de exchange e sem ordens reais.

## Plano de entrega
- Fase A: inventariar e documentar interfaces já existentes; não duplicar módulos nem declarar funcionalidades sem prova.
- Fase B: implementar adaptadores e schema comum; testes unitários/mocks para sucesso, timeout, 429, 5xx, JSON inválido, resposta truncada e indisponibilidade.
- Fase C: implementar orquestrador paralelo e Consensus com auditoria e fail-closed.
- Fase D: integrar painel Android de laboratório e estados reais dos provedores.
- Fase E: validar em CI, gerar APK LAB e fornecer relatório de arquivos/commits, testes e limitações.
- Fase F: testes controlados no HONOR X7c com dados públicos e Paper Trading; não promover a master.

## Critérios de aceite
- Testes automatizados passam.
- Cada provedor só aparece ONLINE após resposta real válida; mocks devem ser claramente identificados como testes.
- Respostas individuais e consenso são reproduzíveis/auditáveis.
- Timeout, rate limit, falha ou conteúdo inválido nunca gera autorização de operação.
- Sentinel/Risk Manager continuam com veto final.
- APK de laboratório compila e não contém API keys.
- Nenhuma alteração é feita em `master` ou nos componentes explicitamente fora do escopo.

## Relatório obrigatório
Publicar `bridge/outbox/2026-12-30-relatorio-integracao-multi-ia-online.md` na própria branch de laboratório, informando commits, arquivos alterados, provedores realmente testados, modelos/IDs, resultados de chamadas reais versus mocks, testes, build/APK e limitações. Nunca incluir chaves ou tokens.

**Importante:** não afirmar que IAs conversam entre si até haver evidência de chamadas reais e troca de respostas pelo orquestrador. Se credenciais ou conectores estiverem indisponíveis, relatar exatamente o bloqueio e parar sem improvisar acesso.
