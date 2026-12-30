# Solicitação ao Muse — diagnóstico OpenRouter / respostas incompletas

Data: 2026-12-29
Prioridade: alta
Projeto: ULTRON TRADER
Branch de laboratório: feature/android-modular-integration-lab

## Objetivo
Peço ajuda para diagnosticar por que o OpenRouter autentica e retorna HTTP 200, mas as chamadas de geração com modelos gratuitos retornam finish_reason="length" e message.content=null, inclusive com max_tokens ampliado e reasoning effort minimal. Um modelo alternativo retornou HTTP 429; um ID de modelo testado manualmente retornou HTTP 400, embora o catálogo consultado o listasse. O modelo Nemotron super respondeu HTTP 200 mas consumiu os 100 tokens em reasoning.

## Evidências observadas no Termux
1. GET /api/v1/models: HTTP 200, catálogo consultado com chave válida.
2. POST chat/completions com nvidia/nemotron-3.5-super-vl:free:
   - primeira chamada: HTTP 200, finish_reason=length, content=null, reasoning consumiu 100 tokens.
   - segunda tentativa com max_tokens=400 e reasoning effort minimal: HTTP 200, finish_reason=stop, content="ULTRON MULTI-IA ONLINE" (teste simples aprovado).
   - chamada pelo módulo ultron/openrouter_client.py com snapshot de teste: AGUARDAR, error_type ValueError, depois diagnóstico error_stage=finish_reason:length (latência ~15s).
3. nvidia/nemotron-3.5-lightning:free: HTTP 200, finish_reason=length, content=null, max_tokens=250.
4. liquid/lfm-3.1-7b:free: HTTP 400 "not a valid model ID", apesar de aparecer em uma listagem local anterior do catálogo.
5. google/gemma-4-26b-a4b-it:free e z-ai/glm-5.3:free: HTTP 429 upstream rate-limited.
6. O módulo OpenRouter está na branch lab. A suíte local tem 35 testes aprovados. Não está ligado ao motor de trading.

## Tarefas solicitadas
1. Diagnosticar a causa provável do finish_reason=length/content=null e se o modelo está gastando tokens em reasoning.
2. Verificar como usar corretamente parâmetros de reasoning, max_tokens e/ou structured outputs/response_format suportados pelo modelo e pela API OpenRouter.
3. Verificar se o endpoint /models deve ser filtrado por compatibilidade/availability ou se há inconsistência/alias desatualizado.
4. Recomendar 1-2 modelos que realmente aceitem uma chamada curta de JSON no plano gratuito, sem pressupor disponibilidade apenas porque aparecem no catálogo.
5. Revisar ultron/openrouter_client.py na branch lab e propor a menor correção segura. Não enfraquecer o schema estrito: respostas incompletas, conteúdo nulo, JSON inválido, timeout ou HTTP error devem continuar resultando em AGUARDAR.
6. Preparar instruções de teste reproduzíveis para Termux, incluindo saída HTTP, model, finish_reason, conteúdo, usage e metadados de erro sem imprimir a chave.

## Restrições obrigatórias
- Não alterar master, motor ativo, Bridge V3/V3.1, banco SQLite, APK instalado ou produção.
- Não fazer merge, release, build ou instalação.
- Não incluir nem solicitar a chave API nos relatórios, commits, logs ou GitHub.
- Não executar ordens reais. Paper trading permanece obrigatório.
- Não integrar OpenRouter ao caminho de decisão do motor até validação e autorização específica.
- Não tratar HTTP 200 isoladamente como sucesso: exigir conteúdo final válido e schema validado.
- Se for necessária alteração de código, primeiro enviar diagnóstico e patch proposto; aguardar autorização antes de modificar a branch de laboratório.

## Relatório esperado
Publicar em bridge/outbox/2026-12-29-muse-diagnostico-openrouter.md com causa, evidências, testes realizados, limitações, recomendação de modelo e patch sugerido. Não incluir segredo algum.
