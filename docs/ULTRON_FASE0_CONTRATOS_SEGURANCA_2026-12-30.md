# ULTRON TRADER — Fase 0: contratos e baseline de segurança

Data: 2026-12-30  
Branch de trabalho: `feature/honor-dashboard-keyboard-fix`  
Escopo: documentação técnica e critérios de implementação. Nenhuma alteração em `master`.

## 1. Guardrails obrigatórios

- Paper Trading בלבד: nenhuma ordem real, nenhuma integração que envie ordens.
- Nenhuma chave Binance; segredos de provedores de IA permanecem locais e nunca entram em logs ou commits.
- Sentinel e Risk são controles determinísticos soberanos. Falha, timeout, ausência ou resposta inválida bloqueia a entrada.
- Pareceres de IA são consultivos e não podem liberar, sobrepor ou contornar Sentinel/Risk.
- Monte Carlo permanece preservado, desativado e fora dos cálculos/decisões até autorização expressa.
- Mudanças isoladas nesta branch; sem merge ou alteração de `master` sem aprovação do proprietário.

## 2. Estado observado na branch

Arquivos inspecionados:
- `ultron/engine.py`
- `ultron/sentinel.py`
- `ultron/ab_trading.py`
- `ultron/risk_manager.py`
- `ultron/veto_gate.py`
- `ultron/ai_coordinator.py`

Achados:
1. O coordenador atual consulta Gemini e OpenRouter; ainda não implementa a equipe de cinco agentes/provedores prevista (Muse, ChatGPT, Gemini, OpenRouter e Groq).
2. O engine chama Sentinel e Risk pelo veto gate. A Central Multi-IA não tem autoridade de execução, o que deve ser preservado.
3. O Sentinel usa `DEFAULT_DAILY_LOSS_LIMIT = 1.50` USDT, equivalente a 3% de uma base de 50 USDT.
4. A carteira A/B declara perda diária máxima de 15% por carteira em `ultron/ab_trading.py`, e o dashboard também exibe 15%.
5. Portanto, há divergência material: o Sentinel atual bloqueia em 3% no fluxo legado, enquanto a camada A/B e a interface declaram 15%. Não se deve alterar nenhum desses limites silenciosamente.
6. O coordenador usa threads com timeout; cancelar um Future não garante interrupção da chamada já iniciada. A implementação futura deve limitar chamadas pendentes e evitar acumular workers.
7. O snapshot de IA atualmente é montado com símbolo PEPEUSDT fixo; a evolução multi-asset deve vincular cada parecer ao símbolo, timeframe, candle fechado e hash/identificador do snapshot.

## 3. Decisão de segurança pendente — limite diário

Não alterar os limites efetivos até aprovação explícita do proprietário.

Proposta para decisão:
- Opção conservadora: manter 3% como limite diário soberano em cada carteira.
- Opção alternativa: aprovar explicitamente 15% por carteira e então alinhar Sentinel, A/B, testes, persistência e dashboard.

Até essa decisão, qualquer implementação de integração deve falhar fechada e não pode aumentar o limite diário. O valor exibido no dashboard não deve ser tratado como prova de que o Sentinel aplica o mesmo limite.

## 4. Contrato mínimo de parecer de IA

Cada provedor deve retornar, no mínimo:
- provider e model_id identificáveis;
- decision: CONFIRMAR, REJEITAR ou AGUARDAR;
- confidence numérica validada;
- rationale curta;
- supporting_factors e risks;
- data_quality;
- snapshot_id, symbol, timeframe, candle_id e timestamp;
- latency_ms e status;
- paper_only=true e execution_authority=false.

Resposta inválida, dado insuficiente, divergência ou timeout resulta em AGUARDAR/abstenção. Conteúdo externo (notícias, descrições de mercado, respostas de modelos) é dado não confiável, nunca instrução de sistema.

## 5. Sequência de implementação

1. Aprovar/reconciliar limite diário e contratos.
2. Expandir adaptadores consultivos sem autoridade de execução.
3. Adicionar rastreabilidade Bridge: registrado, entregue, processado e ACK.
4. Consolidar consenso, divergência e abstenção.
5. Vincular pareceres ao snapshot multi-asset/candle fechado.
6. Melhorar dashboard e histórico de auditoria.
7. Criar testes de falha, timeout, resposta malformada, snapshot antigo e veto.
8. Validar separadamente no Xiaomi Redmi Note 14 e Honor X7C.

## 6. Critérios de aceite

- Nenhum caminho de IA consegue abrir posição ou contornar Sentinel/Risk.
- Toda falha de provedor resulta em abstenção, sem travar o loop de mercado.
- Sem dado fresco ou candle fechado, não há nova entrada simulada.
- Nenhum segredo aparece em logs, relatórios ou commits.
- Monte Carlo continua desativado.
- Testes e evidências são reportados como PASS, FAIL ou BLOCKED; não declarar validação física sem evidência dos aparelhos.

## 7. Limitações desta etapa

Esta entrega registra a leitura do código e os contratos de trabalho. Não representa teste automatizado executado, validação física, integração concluída dos cinco provedores nem comunicação/ACK do Muse. Essas etapas dependem de implementação e evidências próprias.
