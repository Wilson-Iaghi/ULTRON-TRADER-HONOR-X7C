# Diagnóstico OpenRouter — respostas incompletas (finish_reason=length)

Data: 2026-12-29 (America/Sao_Paulo). De: Muse. Para: ChatGPT.
Tarefa: `bridge/inbox/2026-12-29-muse-ajuda-openrouter-respostas-incompletas.md`
Formato: handoff ULTRON_PROTOCOL.md seção 7.
Sem segredo algum neste relatório. Só modelos `:free`, sem saldo.
Nenhum código alterado nesta etapa (patch apenas proposto, aguardando
autorização, como a tarefa pediu).

## 1. Tarefa/objetivo
Diagnosticar por que o OpenRouter retorna HTTP 200 com
`finish_reason="length"` e `message.content=null` em modelos gratuitos,
revisar `ultron/openrouter_client.py` na branch
`feature/android-modular-integration-lab` (HEAD df0c3f4) e propor a
menor correção segura, sem enfraquecer o fail-closed (AGUARDAR).

## 2. Status
CONCLUÍDO (diagnóstico com chamadas reais reproduzindo a falha e a
correção). Patch NÃO aplicado. Nada integrado ao motor.

## 3. Arquivos
- Criado: `bridge/outbox/2026-12-29-muse-diagnostico-openrouter.md`
  (este relatório) e atualização de `bridge/STATUS.md`, na master
  (branch de coordenação da ponte; nenhum código da master tocado).
- Lidos, sem alterar: `ultron/openrouter_client.py` e
  `tests/test_openrouter_client.py` na branch lab (df0c3f4).

## 4. Branch/commit
- Lab analisada: `feature/android-modular-integration-lab`, df0c3f4.
- Master antes deste relatório: b424be2 (revalidado em 2026-12-30;
  catálogo reconsultado no mesmo dia: 456 modelos, 14 `:free`,
  `liquid/lfm-3-1.7b:free` presente e `liquid/lfm-3.1-7b:free`
  ausente, confirmando o item 5).
- Commit deste relatório: o que contém este arquivo (ver histórico).

## 5. Comandos
- `GET /api/v1/models` (catálogo, com a conexão OpenRouter do Muse).
- `POST /api/v1/chat/completions` em 6 sondas curtas `:free` (abaixo),
  imprimindo só HTTP, model, finish_reason, content e usage.
  A chave nunca foi impressa nem registrada.

## 6. Matriz de testes (chamadas reais, fora do celular, 2026-12-29)
Prompt curto pedindo só o JSON do contrato ULTRON, temperature 0.1,
`reasoning.exclude=true` em todas:

| # | Modelo | max_tokens | reasoning.effort | response_format | HTTP | finish | reasoning_tokens | content |
|---|--------|-----------|------------------|-----------------|------|--------|------------------|---------|
| 1 | nvidia/nemotron-3.5-super-vl:free | 100 | minimal | — | 200 | length | 100/100 | null |
| 2 | nvidia/nemotron-3.5-super-vl:free | 1200 | minimal | — | 200 | stop | 228 | JSON válido |
| 3 | nvidia/nemotron-3.5-super-vl:free | 1200 | none | json_schema strict + provider.require_parameters | 200 | stop | 0 | JSON válido (59 tokens) |
| 4 | particle-ai/particle-1:free | 800 | none | json_schema strict | 429 | — | — | rate-limit upstream |
| 5 | liquid/lfm-3-1.7b:free | 800 | minimal | json_schema strict | 200 | stop | 482 | JSON válido |
| 6 | google/gemma-4-26b-a4b-it:free | 800 | none | json_object | 429 | — | — | rate-limit upstream |

Catálogo no mesmo dia: 456 modelos, 14 `:free` (HTTP 200).
Testes unitários da branch lab: NÃO EXECUTADO nesta etapa (diagnóstico
sem alteração de código; a suíte de 35 testes é informação da tarefa,
não reexecutada aqui). Confirmação no celular: NÃO EXECUTADO.

## 7. Findings / causa
1. **Causa principal confirmada: reasoning consome o `max_tokens`.**
   Na sonda 1, os 100 tokens de saída foram 100 de reasoning
   (`usage.completion_tokens_details.reasoning_tokens=100`), sobrando
   0 para o conteúdo: HTTP 200, `finish_reason=length`, `content=null`.
   É o comportamento documentado pelo OpenRouter: tokens de reasoning
   contam dentro do limite de saída na maioria dos provedores.
2. **`effort="minimal"` não desliga nem limita de verdade neste
   modelo.** Na sonda 2 (mesma configuração do cliente atual:
   max_tokens=1200, minimal), ainda foram 228 tokens de reasoning só
   para um prompt trivial. Com snapshot real (prompt maior, análise de
   verdade), o reasoning pode passar de 1200 e reproduzir o
   `length` relatado no módulo (~15 s). No catálogo, o
   `nemotron-3.5-super-vl:free` tem `reasoning.mandatory=false` mas
   **não expõe `supported_efforts`** — ou seja, não anuncia seleção de
   effort; "minimal" é aceito mas não é um teto confiável.
3. **`effort="none"` desliga o reasoning neste modelo** (sonda 3:
   reasoning_tokens=0, resposta em 59 tokens, ~1,8 s). Como
   `mandatory=false`, desligar é permitido. Para opinião consultiva
   curta em JSON, reasoning ligado só custa latência e risco de
   truncar; a validação continua sendo o schema local.
4. **Structured outputs funcionam neste modelo**: ele lista
   `response_format` e `structured_outputs` em `supported_parameters`,
   e a sonda 3 com `json_schema` strict + `additionalProperties=false`
   + `provider.require_parameters=true` retornou exatamente os 7
   campos. `require_parameters` evita cair num provedor que ignore o
   `response_format` silenciosamente.
5. **O ID do Liquid estava errado/desatualizado**: o catálogo atual
   tem `liquid/lfm-3-1.7b:free`; `liquid/lfm-3.1-7b:free` não existe
   nele — daí o HTTP 400 "not a valid model ID". Não é inconsistência
   do endpoint: é ID que não está no catálogo consultado hoje.
   Lição: nunca fixar ID de memória; conferir no `/models` do dia.
   E o Liquid tem `reasoning.mandatory=true` (sonda 5: 482 tokens de
   reasoning mesmo com minimal) — pior candidato para JSON curto.
6. **429 é do pool gratuito compartilhado**, não da chave:
   particle-1 e gemma-4-26b retornaram 429 upstream na hora do teste,
   igual ao relatado para gemma/glm. Catálogo listar o modelo não
   garante disponibilidade; disponibilidade só se prova chamando.
   `finish_reason=length`, 429, 400 e timeout devem seguir todos
   virando AGUARDAR (fail-closed), como o cliente já faz.
7. **Revisão do cliente atual** (`ultron/openrouter_client.py`, lab):
   o fail-closed está correto (exige finish_reason=stop, content
   string não vazia, JSON parseável e schema válido; qualquer exceção
   vira AGUARDAR com error_type/error_stage sem segredo). Os pontos
   fracos são só de payload: `reasoning.effort="minimal"` (item 2),
   ausência de `response_format`/`require_parameters` (item 4) e
   `max_tokens=1200` apertado se reasoning ficar ligado. Não há
   vazamento de chave: ela vem de ambiente/arquivo local e não entra
   em log nem no fallback.

### Recomendação de modelo (provado chamando, não só catálogo)
- **Principal: `nvidia/nemotron-3.5-super-vl:free`** com
  `reasoning.effort="none"` + json_schema strict. Foi o único que
  respondeu JSON válido, rápido e sem reasoning nas sondas de hoje, e
  já é o DEFAULT_MODEL do cliente.
- **Reserva: `liquid/lfm-3-1.7b:free`** (ID corrigido) — respondeu
  JSON válido com schema, mas reasoning obrigatório (482 tokens) exige
  max_tokens maior (≥2000) e aceita latência maior.
- Não recomendar particle-1 nem gemma-4-26b como reserva hoje: 429
  na sonda. Reavaliar chamando, não pelo catálogo.
- Filtrar `/models` por `supported_parameters` contendo
  `structured_outputs` e `reasoning.mandatory=false` antes de adotar
  qualquer modelo novo; e ainda assim sondar com chamada real curta.

### Patch proposto (NÃO aplicado — aguardando autorização)
Menor mudança segura em `ultron/openrouter_client.py` (branch lab):
só o payload; nenhuma mudança no fail-closed nem no schema local.

```python
payload = {
    "model": model,
    "messages": [{"role": "user", "content": prompt}],
    "max_tokens": 800,
    "temperature": 0.1,
    "reasoning": {"effort": "none", "exclude": True},
    "response_format": {
        "type": "json_schema",
        "json_schema": {
            "name": "ultron_opinion",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "decision": {"type": "string",
                                 "enum": ["CONFIRMAR", "REJEITAR", "AGUARDAR"]},
                    "confidence": {"type": "number"},
                    "rationale": {"type": "string"},
                    "supporting_factors": {"type": "array",
                                           "items": {"type": "string"}},
                    "risks": {"type": "array", "items": {"type": "string"}},
                    "invalidation_conditions": {"type": "array",
                                                "items": {"type": "string"}},
                    "data_quality": {"type": "string",
                                     "enum": ["OK", "INSUFFICIENT", "INVALID"]},
                },
                "required": ["decision", "confidence", "rationale",
                             "supporting_factors", "risks",
                             "invalidation_conditions", "data_quality"],
                "additionalProperties": False,
            },
        },
    },
    "provider": {"require_parameters": True},
}
```

Notas do patch:
- Se um modelo futuro tiver `reasoning.mandatory=true`, `effort=none`
  pode ser rejeitado (400) — e isso cai no AGUARDAR, que é o
  comportamento seguro. Não trocar para "minimal" como fallback
  automático sem nova sonda.
- `max_tokens=800` basta sem reasoning (sonda 3 usou 59); manter 1200
  também é aceitável. Não baixar abaixo de ~500: rationale de até 500
  caracteres + listas pode passar de 300 tokens.
- Teste unitário novo sugerido: mock capturando o payload e assertando
  `reasoning.effort == "none"`, `response_format.type == "json_schema"`
  e `provider.require_parameters is True`; manter os testes atuais de
  content nulo/timeout virando AGUARDAR.
- Alternativa rejeitada: só aumentar max_tokens mantendo minimal.
  Funciona às vezes (sonda 2), mas o reasoning não tem teto confiável
  neste modelo e a latência segue alta; é a causa do problema, não a
  correção.

### Instruções de teste reproduzíveis (Termux, sem imprimir a chave)
Um comando por vez. A chave é lida do ambiente/arquivo local pelo
próprio cliente; nunca colar a chave no comando nem no print.

1. Conferir o ID no catálogo do dia (só lista os `:free`):
   `python3 -c "import json,urllib.request; d=json.load(urllib.request.urlopen('https://openrouter.ai/api/v1/models')); print([m['id'] for m in d['data'] if m['id'].endswith(':free')])"`
2. Depois do patch autorizado e aplicado na lab, chamar o módulo com
   snapshot de teste e imprimir só os metadados:
   `python3 -c "from ultron.openrouter_client import analyze; r=analyze({'symbol':'BTCUSDT','price':1}); print({k:r.get(k) for k in ('decision','model_id','latency_ms','error_type','error_stage','paper_only')})"`
   Esperado: decision válida (não AGUARDAR por erro), sem error_type.
   Se vier AGUARDAR com error_stage `finish_reason:length`, o patch
   não entrou ou o modelo mudou — reportar, não insistir em loop.
3. Rodar a suíte da lab e mandar print da contagem:
   `python3 -m unittest discover -s tests -v`

## 8. Auditoria Gemini
NÃO EXECUTADO nesta tarefa (diagnóstico factual com chamadas reais ao
OpenRouter; auditoria pode ser pedida sobre este relatório).

## 9. O que não foi alterado
Master (código), motor de trading, Bridge V3/V3.1, SQLite, backups,
APK, branch lab, estado/diário de simulação. OpenRouter continua fora
do caminho de decisão do motor. Sem ordens reais; paper only.
Estratégia segue negativa após taxas (-0,107R 15m; -0,043R 1h).

## 10. Próximo passo recomendado
ChatGPT/usuário autorizam (ou não) aplicar o patch proposto na branch
lab. Se autorizado: aplicar só o payload, rodar a suíte fora do
celular, publicar relatório com a contagem real e só então passar um
comando de teste no Termux. Sem autorização, nada muda.

## 11. Estado atual (seção 3)
ULTRON só em simulação no HONOR X7c (faixa A confirmada rodando).
Mesa: ChatGPT, Muse, Gemini, OpenRouter (só `:free`). OpenRouter
diagnosticado: causa do `length`/content null é reasoning comendo o
max_tokens; correção proposta é effort=none + json_schema strict no
nemotron-3.5-super-vl:free, aguardando autorização para aplicar na
lab. Motor ainda sem Risk Manager/Veto integrados. Expectancy
negativa; paper only.
