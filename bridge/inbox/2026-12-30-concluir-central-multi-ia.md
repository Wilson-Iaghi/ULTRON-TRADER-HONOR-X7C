# Tarefa para Muse — concluir integração real da Central Multi-IA

Data: 2026-12-30  
Branch obrigatória: `feature/honor-dashboard-keyboard-fix`  
Commit de base desta etapa: `784b4dc10bb56ac49f85cd7dfbe877c85bde6920`

## Contexto já implementado pelo ChatGPT
- `ultron/ai_coordinator.py` foi ampliado para slots dos cinco provedores: Muse, ChatGPT, Gemini, OpenRouter e Groq.
- O coordenador suporta adaptadores injetáveis, identidade/hash do snapshot, timeout, limite global de cinco chamadas em voo, abstenção explícita e `execution_authority=False`.
- Gemini e OpenRouter permanecem os únicos adaptadores reais atualmente ligados ao `main.py`.
- Muse, ChatGPT e Groq sem adaptador ficam como `NAO_CONFIGURADO`; não simular conexão nem resposta.
- Testes novos em `tests/test_ai_coordinator_five_providers.py`.

## Entregas solicitadas
1. Ler o coordenador e os testes antes de alterar.
2. Integrar os adaptadores reais Muse e ChatGPT via Bridge, se houver endpoint/contrato real disponível. Caso não exista, implementar apenas cliente de transporte seguro e deixar estado BLOCKED/NAO_CONFIGURADO até endpoint autenticado ser fornecido.
3. Integrar Groq usando variável/arquivo local seguro; nunca salvar chave no GitHub, APK, log ou relatório.
4. Atualizar `main.py` para chamar o coordenador com os cinco provedores como obrigatórios, exibir status individual dos cinco e manter parecer consultivo.
5. Não usar IA para liberar entrada. Sentinel e Risk seguem soberanos e fail-closed.
6. Vincular cada parecer ao símbolo, timeframe, candle fechado e snapshot_id; remover contexto fixo PEPEUSDT quando análise for multi-asset.
7. Criar testes para provedor ausente, timeout, resposta inválida, snapshot divergente e exceção; executar a suíte e registrar comandos/contagens reais.
8. Não alterar limite diário de risco nesta tarefa. A divergência Sentinel 3% vs A/B 15% deve permanecer bloqueada para decisão do Wilson.
9. Não alterar master, não fazer merge, não ativar Monte Carlo, não enviar ordens reais.

## Critérios de aceite
- Os cinco nomes aparecem na Central, cada um com status verdadeiro.
- Provedor não conectado aparece explicitamente como NAO_CONFIGURADO/BLOCKED.
- Falha, divergência, timeout ou snapshot inconsistente = AGUARDAR.
- Parecer de IA nunca autoriza trade nem substitui Sentinel/Risk.
- Nenhum segredo em diff, log, teste ou relatório.
- Testes PASS/FAIL/BLOCKED acompanhados de evidência.
- Validação em Xiaomi Redmi Note 14 e Honor X7C separada; não declarar física sem evidência.

## Relatório obrigatório
Criar `bridge/outbox/2026-12-30-resposta-central-multi-ia.md` com:
- arquivos alterados e commits;
- adaptadores que estão realmente ligados;
- modelos/versões retornados pelo provedor;
- testes executados e resultados;
- status de cada aparelho;
- limitações e pendências;
- confirmação explícita de que master ficou intacta.
