# ULTRON — Agente 1 (Segurança e motor): análise de `risk_manager.py`, `veto_gate.py` e integração com `engine.py`

Data: 2026-12-29 · Natureza: **análise somente** — nenhum código foi alterado, nenhum push foi feito, Bridge/SQLite/backups não foram tocados. Projeto somente paper trading/simulation, sem chave de API e sem ordens reais.

## 1. Identificação da base analisada

- Repositório: `Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C`
- Branch: `master`
- HEAD informado na tarefa: `d3cfd54db7bdbca1502a931988b3ca5bd00be700`
- Fonte da análise: cópias locais em `~/workspace/ultron-trader/coordenacao-dois-muse/fontes/` (não foi feita leitura nova do GitHub nesta tarefa; o SHA acima é o fornecido pelo coordenador, não reverificado remotamente aqui).

SHA-256 das cópias locais analisadas (para conferência de que a análise é sobre estes bytes):

| Arquivo | Linhas | SHA-256 |
|---|---:|---|
| `fontes/ultron/risk_manager.py` | 67 | `4127e04b2cc3af3cf6d0aa00f651a51541958b1d556b07ba34d2d665fe94d29f` |
| `fontes/ultron/veto_gate.py` | 28 | `0bfe4b3bab3fa0aa969f6b57216c33c7f33c9e2d9d31330f318355f56127e1a8` |
| `fontes/ultron/engine.py` | 189 | `fb5041e0b9268a7baa2f14f97bb7850536c8c532bbdf51d7a97d610d7c7c154d` |
| `fontes/ultron/gemini_specialist.py` | 60 | `bd94a6f2642b9697ae60967f40391074630eb8ff54fe58320dfde6508cecd67e` |
| `fontes/tests/test_risk_manager.py` | 35 | `8a778a6fb0cbddf88e152c306e751e2f798a7a767d2642a28aa2ed24a5728b93` |
| `fontes/tests/test_veto_gate.py` | 28 | `9b92c0fce98f0b05404cc9501fb2390d4df2959946dff8ab5078fa2f2120326c` |
| `fontes/tests/test_gemini_specialist.py` | 34 | `a58e35b2a2146dc5494dcaa6225eee805b99cb2f067ff7b2dced3661c7e91a09` |

Trechos centrais analisados:

- `risk_manager.py`: `_num()` (linhas 12–17), `size_position()` (21–67), teto `MAX_RISK_FRACTION = 0.02` (linha 10).
- `veto_gate.py`: `_valid()` (linhas 10–11), `decide()` (14–28).
- `gemini_specialist.py` (contexto de integração): `validate()` (15–33), `opinion()` (36–52), `final_decision()` (55–60).
- `engine.py`: `indicators()` (38–77), `UltronEngine.__init__` (80–91), `_paper_pepe()` (119–154), `scan_once()` (156–189). Busca textual confirmou: **nenhum arquivo fora dos testes importa ou chama** `risk_manager`, `veto_gate` ou `gemini_specialist` — os três módulos estão isolados e o motor atual não os usa.

## 2. Comandos e testes executados (resultado real)

Ambiente: Python 3.12.3, a partir de `fontes/`.

1. `python3 -m pytest -q tests/test_risk_manager.py tests/test_veto_gate.py tests/test_gemini_specialist.py`
   → **falhou por ausência da ferramenta**: `No module named pytest` (exit 1). Não é falha dos testes; pytest não está instalado neste ambiente e nada foi instalado.
2. `python3 -m unittest discover -s tests -v`
   → **14 testes executados, 14 OK, 0 falhas** (`Ran 14 tests in 0.001s / OK`, exit 0).
   Composição real: `test_risk_manager` 4 testes, `test_veto_gate` 6 testes, `test_gemini_specialist` 4 testes.
3. Sondas adversariais ad-hoc (somente leitura, via `python3` com heredoc, sem escrever arquivos): chamadas a `size_position`, `decide`, `validate` e `final_decision` com entradas inválidas/limítrofes. Resultados citados como evidência nos achados abaixo.

Limitação: os 14 testes são os que já existiam nas cópias; nenhum teste novo foi adicionado ao repositório nesta tarefa (análise somente). Contagens acima são as observadas, sem arredondamento.

## 3. Resumo executivo

- Os dois módulos isolados têm base boa e fail-closed **dentro do próprio contrato**: `risk_manager` valida tipos/finitude/limites e dimensiona incluindo taxas e slippage dos dois lados; `veto_gate` bloqueia com veto, ausência ou resposta inválida de Sentinel/Risk, e nenhum voto positivo sobrepõe.
- O risco principal **não está nos módulos, está na distância até o motor**: `engine.py` não chama nenhum dos dois, dimensiona com fórmula própria que **estoura o orçamento de risco** (perda estimada no stop ≈ 0,270 contra orçamento de 0,25 no caso de referência, +8,2%) e pode gerar **stop negativo**. Enquanto não houver integração, os controles dão falsa sensação de proteção.
- Há duas implementações de veto com contratos diferentes (`veto_gate.decide` com dicts `{"liberado": ...}` e `gemini_specialist.final_decision` com booleanos) — integrar as duas como estão cria duas fontes de verdade que podem divergir.
- Nenhum achado crítico (não há dinheiro real, chave ou ordem); os achados altos são de integração/contrato e devem ser resolvidos **antes** de ligar os módulos ao motor, não depois.

## 4. Achados classificados

### Crítico

Nenhum. Justificativa: escopo paper trading, sem credenciais, sem envio de ordens, módulos puros sem I/O. Se um dia o escopo mudar (não deve, pelas regras), vários achados abaixo subiriam de severidade.

### Alto

**A1. Controles isolados não protegem o motor; fórmula atual do motor estoura o orçamento de risco.**
Evidência: busca textual em `fontes/` mostra zero imports de `risk_manager`/`veto_gate`/`gemini_specialist` fora dos testes. Em `engine.py` `_paper_pepe` (linhas 143–145), `qty = min((equity*self.risk)/stop_distance, self.cash/(price*(1+self.fee)))` ignora taxas e slippage na perda. Sonda com os valores de referência (equity 50, preço 100, ATR 2): `qty` do motor = 0,0833333333 contra 0,0770279184 do `risk_manager`; perda estimada no stop com a `qty` do motor = **0,270465 > orçamento 0,25**. Ou seja, o motor arrisca ~8,2% a mais que o orçamento declarado de 0,5% por operação.

**A2. Motor pode abrir posição com stop negativo (e alvo sem sentido).**
Evidência: `_paper_pepe` só rejeita `stop_distance <= 0` (linha 141); não valida `stop = fill - stop_distance > 0`. Sonda: preço 1, ATR 1 → `stop = -0,4995`, `qty = 0,1667` — posição seria aberta com stop abaixo de zero, que nunca é atingido por preço positivo (proteção inexistente). `risk_manager.size_position` já rejeita esse caso (`stop não positivo: inviável`), mas o motor não o usa. Relevante para ativos de preço muito baixo com ATR proporcionalmente alto (o motor opera PEPE).

**A3. Duas fontes de verdade para veto, com contratos incompatíveis.**
Evidência: `veto_gate.decide(votes, sentinel, risk)` espera dicts com `liberado is True`; `gemini_specialist.final_decision(op, sentinel_ok, risk_ok)` espera booleanos `is True` e devolve strings (`BLOQUEADO_VETO`/`ENTRADA_SIMULADA`). Nada garante que um futuro chamador passe o mesmo estado aos dois, nem qual decisão prevalece se divergirem. Além disso, `final_decision` **não é fail-closed para opinião inválida**: sonda mostrou `final_decision({}, True, True)` → `KeyError`, `final_decision(None, True, True)` → `TypeError`, decisão desconhecida → `KeyError`. Se o chamador capturar exceção e seguir um caminho padrão, o comportamento depende do chamador — exatamente o que um gate de segurança não pode deixar em aberto. (Em `opinion()` a falha vira `AGUARDAR`, o que é correto; o problema é `final_decision` aceitar qualquer `op` sem validar.)

**A4. Decisão de veto sem vínculo com contexto: sem símbolo, candle, validade ou idempotência.**
Evidência: `decide()` aceita `{"liberado": True, "expira": 0}` e libera (sonda: `entrada_simulada: True`) — campos extras são ignorados, não há expiração, timestamp do controle, símbolo ou identificador de candle/sinal. Um `liberado` velho, de outro símbolo ou de outro ciclo pode ser reaproveitado (replay) e o gate não tem como perceber. O registro retornado também **não guarda snapshot de sentinel/risk**, só `votes`, `motivo` e `responsavel` — auditoria posterior não consegue reconstruir por que foi liberado. Para paper trading o impacto é estatística contaminada (entradas que não deveriam existir no diário), não perda financeira.

**A5. `equity` ≠ caixa livre: risco de dupla contagem na integração.**
Evidência: `size_position` limita `entry_cost <= equity` (affordability sobre o patrimônio passado), enquanto o motor mantém `self.cash` e posição aberta separadamente e calcula `equity = cash + qty*preço` em `scan_once` (linha 171). Se a integração passar `equity` total com posição já aberta (ou múltiplas posições no futuro), o dimensionamento pode autorizar custo maior que o caixa livre. O contrato precisa dizer explicitamente: passar **caixa livre** (ou equity menos margem/compromissos), e o chamador deve garantir uma posição por vez enquanto esse for o desenho. Hoje o motor só tem uma posição (`self.position`), mas nada no contrato do `risk_manager` impede o uso errado.

### Médio

**M1. `target_rr` não é validado em `size_position`.**
Evidência (sondas): `target_rr=nan` → `target_price = nan`; `target_rr=-5` → alvo 85,05 **abaixo** da entrada 100,05; `target_rr="x"` → `TypeError` (exceção de tipo diferente das demais, que são `ValueError`); `target_rr=True` → aceito como 1. Todos os outros parâmetros passam por `_num()`; `target_rr` é o único fora. Um alvo `nan`/negativo propagado ao motor quebraria comparações de saída silenciosamente (`preço >= nan` é sempre falso → alvo nunca dispara).

**M2. `decide()` não valida `votes`: exceções e truthiness frouxa.**
Evidência (sondas): `votes=None` → `TypeError`; `votes` lista → `AttributeError`; `votes={"a": "sim"}` → **libera entrada** (qualquer truthy conta como voto positivo, não apenas `True`). O contrato documentado diz "dict agente→bool", mas não é imposto. Exceção aqui é fail-closed apenas se o chamador tratar exceção como bloqueio — de novo, depende do chamador. Voto truthy não-bool é bypass acidental plausível (ex.: agente que retorna string de status).

**M3. ATR minúsculo gera posição "poeira" com stop = entrada = alvo.**
Evidência (sonda): `size_position(50, 100, 1e-320)` retorna quantidade 0,4993 (limitada pelo capital), `stop_price == entry_fill == target_price == 100,05`, custo ≈ 50 (todo o capital) para risco modelado de 0,125. Não há quantidade mínima, notional mínimo nem distância mínima de stop em relação ao preço/tick. No motor, isso viraria posição com todo o caixa e stop/alvo no mesmo preço. Relacionado: `equity=1e-300` também retorna quantidade positiva ínfima em vez de "capital insuficiente" — sem piso de materialidade, o diário acumula operações sem significado.

**M4. Concorrência: módulos puros são seguros; o motor não é.**
Evidência: `size_position` e `decide` são funções puras (sem estado global mutável; `decide` copia `votes` com `dict(votes)` — sonda confirmou que mutar o dict original depois não altera o registro). Já `UltronEngine` guarda estado mutável (`cash`, `position`, `last_pepe_candle`) sem lock, e `_paper_pepe` faz check-then-set em `last_pepe_candle` (linhas 123–125) e check-then-act em `position`/`cash`. Se `scan_once` for chamado por mais de uma thread (ex.: painel + loop), há janela para dupla entrada no mesmo candle e caixa inconsistente. Hoje não há evidência de uso multithread nas cópias analisadas — é risco de integração, não bug confirmado em produção. A integração deve assumir **um único executor** ou serializar com lock em volta de decisão+execução simulada (o veto e o dimensionamento precisam ser atômicos em relação à abertura da posição; caso contrário há TOCTOU entre "liberado" e "abriu").

**M5. Saída e reentrada no mesmo candle; preenchimento de stop otimista no motor.**
Evidência: em `_paper_pepe`, após fechar posição por STOP/TARGET (linhas 126–138) o fluxo **não retorna** — cai na checagem de compra do mesmo candle (linha 139) e pode reabrir imediatamente com o mesmo sinal. E o fill de saída é exatamente o stop/alvo ajustado por slippage fixo, mesmo se o candle abriu muito além do stop (gap): perda real simulada fica subestimada justamente nos cenários ruins. O docstring do `risk_manager` reconhece que "stop não garante perda máxima", mas o motor não modela gap. Isso distorce o backtest/diário a favor da estratégia — números ruins precisam continuar ruins (regra do projeto).

**M6. Sem kill-switch diário, apesar dos campos existirem.**
Evidência: `__init__` define `day_start` e `day` (linhas 90–91) e nenhum outro trecho os lê (busca textual). Não há limite de perda diária, número máximo de operações nem pausa após stops consecutivos em nenhum dos três módulos. `MAX_RISK_FRACTION = 0,02` limita risco **por operação**, não acumulado. Se Sentinel for o dono dessa regra, o contrato dele precisa ser definido (ver proposta); hoje Sentinel/Risk são apenas dicts `{"liberado": ...}` sem produtor definido nas cópias.

**M7. Falha de um símbolo derruba o ciclo inteiro do motor.**
Evidência: `scan_once` (linhas 156–189) não tem `try/except` por símbolo; `get_json`/`indicators` levantando (rede, histórico insuficiente) interrompe o scan e a avaliação do PEPE naquele ciclo — inclusive a checagem de stop/alvo de posição aberta. Fail-closed para **entrada** é desejável; fail-silent para **saída** não é. Na integração, veto/erro deve bloquear entrada, mas **nunca** bloquear fechamento por stop/alvo.

### Baixo

**B1. Bypass por subclasse de `dict` com `get` adulterado.** Sonda: classe `Evil(dict)` com `get` retornando sempre `True` libera o gate. Dentro do mesmo processo Python isso não é fronteira de segurança real (quem executa código no processo já controla tudo); registrado apenas para não tratar `decide()` como barreira contra código malicioso local. O mesmo vale para mutação de `votes` entre a checagem e o uso pelo chamador.

**B2. Limites de `fee`/`slippage` permissivos (`< 0,1`).** Sonda com `fee=slippage=0,099` dimensiona normalmente. É matematicamente consistente (perda estimada = orçamento), mas 9,9% de taxa/slippage provavelmente indica erro de unidade (percentual vs fração) de quem chama. Um teto mais apertado ou alerta ajudaria a pegar erro de integração. Erro clássico relacionado: passar `risk_fraction=0,5` (50%) já é rejeitado pelo teto de 2% — bom; passar `fee=0,1` querendo 0,1% passaria no limite atual (`< 0,1` rejeita 0,1 exato, aceita 0,099).

**B3. `float` em vez de `Decimal`; tolerâncias absolutas fixas.** `affordability_ok`/`within_risk_limit` usam `+1e-9` absoluto — irrelevante na escala atual (capital 50), mas a tolerância não escala com equity. Para paper trading com esses valores, impacto prático nulo; registrar para não reutilizar o módulo em outra escala sem rever.

**B4. Registro de decisão sem fuso consistente e sem snapshot dos controles** (ver A4): `at` usa hora local com `%z`; `gemini_specialist.opinion` idem. Misturar registros de fontes diferentes pode gerar ordenação confusa. Preferir UTC ISO-8601 com `Z` em todos.

**B5. `opinion()` devolve cópia rasa**: `dict(out)` compartilha as listas internas com o dict validado do provider; mutação posterior do provider alteraria a opinião registrada. E `validate()` aceita `rationale` vazia e listas vazias com `CONFIRMAR` — schema válido, conteúdo vazio. Baixo porque é consultivo e nunca executa.

**B6. ATR do motor é média de range, não true range** (`indicators`, linhas 55–56: `high-low`, ignora gap entre fechamento anterior e abertura). Subestima volatilidade em gaps, o que encolhe o stop. Não é bug de segurança dos módulos novos, mas afeta qualquer dimensionamento que consuma esse ATR — inclusive o `risk_manager` quando integrado.

**B7. Cobertura de testes fina nos contratos.** Os 14 testes cobrem bem o caminho feliz e vetos básicos, mas não cobrem: `target_rr` inválido (M1), `votes` inválido/truthy (M2), ATR minúsculo/poeira (M3), `final_decision` com `op` inválido (A3), replay/expiração (A4), limites exatos (`risk_fraction=0,02` aceito — sonda confirmou perda estimada 1,0 = orçamento; `fee=0,1` rejeitado), nem propriedades (ex.: para entradas aleatórias válidas, `estimated_loss_at_stop <= risk_budget` e `entry_cost <= equity` sempre). Teste de referência do `risk_manager` recalcula a fórmula de forma independente — bom padrão, manter.

## 5. O que está bem feito (manter)

- `_num()` rejeita `bool`, não-números e não-finitos (`nan`/`inf`) em todos os parâmetros validados — sondas confirmaram `ValueError` para `equity=True`, `"50"`, `nan`, `inf`.
- Teto duro de risco por operação (`MAX_RISK_FRACTION = 0,02`) dentro do módulo, não dependente do chamador.
- Perda por unidade inclui slippage adverso na entrada e na saída e taxas dos dois lados; quantidade é o mínimo entre limite de risco e limite de capital; stop não positivo é rejeitado.
- `_valid()` exige `liberado is True` (identidade, não truthiness): `1`, `"sim"`, `{}`, `None` e `"erro"` bloqueiam — confirmado por testes e sondas.
- Ordem de checagem em `decide()`: Sentinel e Risk são avaliados **antes** dos votos; sem voto positivo também não entra; motivo/responsável registrados.
- `gemini_specialist`: schema estrito (conjunto exato de campos — campo extra como `quantity` invalida), falha/timeout/inválido vira `AGUARDAR`, `CONFIRMAR` com `data_quality != OK` é rejeitado, `confidence=nan` é rejeitado (sonda). Saída do modelo tratada como dado não confiável, sem poder de dimensionar — desenho correto.
- Docstrings honestas sobre limites do modelo (gap/liquidez podem executar pior que o stop).

## 6. Proposta de integração com `engine.py` (sem alterar o motor agora)

Princípio: **um único ponto de decisão**, fail-closed para entrada, saída nunca bloqueada, e integração primeiro em modo sombra (shadow) para medir divergência antes de valer.

### 6.1 Contratos a fechar antes de qualquer código de integração

1. **Produtores de Sentinel e Risk**: definir quem produz `{"liberado": bool, ...}` e com quais regras. Sugestão de divisão: Risk = resultado de `size_position` (liberado sse dimensionamento válido e dentro dos limites) + limites acumulados (perda diária, operações/dia — M6); Sentinel = saúde de dados/processo (candle fresco, sem erro de rede recente, relógio ok, posição/estado consistentes). Sem produtor definido, o gate é teatro.
2. **Controle com contexto e validade** (resolve A4): cada controle carrega `symbol`, `candle_id` (timestamp de abertura do candle fechado usado), `issued_at` (UTC) e `valid_until` curto (ex.: até o fim do ciclo). `decide` (ou adaptador) rejeita controle de outro símbolo/candle ou expirado. Registro da decisão guarda snapshot dos dois controles.
3. **Votos estritos** (resolve M2): voto positivo é somente `True` (identidade); qualquer outro valor conta como não-positivo ou invalida a decisão — escolher uma regra e testar. `votes` não-dict vira bloqueio registrado, não exceção.
4. **Uma só função de decisão final** (resolve A3): `veto_gate.decide` como autoridade única; Gemini entra apenas como um voto consultivo (`CONFIRMAR` → voto positivo; `REJEITAR`/`AGUARDAR`/falha → não positivo), nunca via `final_decision` em paralelo. Se `final_decision` for mantida, ela deve validar `op` e retornar bloqueio em vez de levantar exceção.
5. **Caixa livre explícito** (resolve A5): integração passa `cash` livre (não equity com posição) como base de affordability, ou o contrato ganha parâmetro separado. Documentar no docstring.
6. **`target_rr` validado** (resolve M1) e pisos de materialidade (resolve M3): distância mínima de stop (ex.: fração mínima do preço) e notional/quantidade mínimos; abaixo disso, sem operação e motivo registrado.

### 6.2 Ponto de encaixe no motor (desenho, não implementação)

- Em `_paper_pepe`, separar claramente três fases: (a) **saída** — stop/alvo da posição aberta, executada sempre, sem passar por veto; sem reentrada no mesmo candle após saída (resolve M5); (b) **decisão de entrada** — montar votos (sinal do motor, Gemini consultivo), obter controles Sentinel/Risk frescos para aquele `candle_id`, chamar `decide` uma única vez; (c) **dimensionamento** — se liberado, `size_position(cash_livre, price, atr, risk_fraction=self.risk, fee=self.fee, slippage=self.slippage)` substitui a fórmula das linhas 143–145, usando `quantity`, `stop_price` e `target_price` retornados (resolve A1/A2). Qualquer `ValueError`/exceção nessas etapas = sem entrada, motivo registrado, ciclo continua.
- Atomicidade (M4): decisão + abertura dentro da mesma seção crítica (lock do motor ou garantia de executor único documentada e imposta). Idempotência por `candle_id`: o `last_pepe_candle` atual já evita repetir o mesmo candle em chamadas sequenciais; manter e estender para a decisão (mesmo `candle_id` não gera duas decisões de entrada).
- ATR: decidir se mantém média de range ou migra para true range (B6) **antes** de comparar resultados, e registrar a escolha — trocar ATR e dimensionamento ao mesmo tempo mistura efeitos no diário.
- Registro: cada decisão (liberada ou bloqueada) vira linha de diário com `candle_id`, votos, snapshot dos controles, dimensionamento e motivo. Sem isso, não há como auditar se o gate ajudou ou atrapalhou.

### 6.3 Modo sombra primeiro

Rodar a integração em shadow por um período definido: o motor continua operando como hoje (paper), mas a cada sinal calcula também o que `decide` + `size_position` fariam e registra divergências (teria bloqueado? quantidade menor? stop diferente?). Só depois de revisar as divergências é que a decisão nova passa a valer — ainda em paper. Isso mede o impacto real (ex.: quantas entradas atuais o veto cortaria) sem mudar comportamento de surpresa.

### 6.4 Testes necessários para a integração (antes de valer)

1. Contrato: controle expirado/de outro símbolo/candle bloqueia; voto truthy não-`True` não libera; `votes` inválido bloqueia sem exceção; `target_rr` inválido rejeitado; ATR poeira sem operação.
2. Propriedades do dimensionamento: varredura de entradas válidas garantindo `estimated_loss_at_stop <= risk_budget + eps` e `entry_cost <= caixa_livre + eps`; monotonicidade (ATR maior ⇒ quantidade menor ou igual).
3. Motor com fakes (sem rede): sinal de compra + veto Sentinel ⇒ sem posição e motivo registrado; veto Risk idem; Gemini `CONFIRMAR` + veto ⇒ sem posição; exceção no provider Gemini ⇒ `AGUARDAR` e sem entrada se era o único voto; posição aberta + veto ⇒ stop continua fechando; saída e sinal no mesmo candle ⇒ sem reentrada; mesmo `candle_id` chamado duas vezes ⇒ uma decisão só.
4. Regressão numérica: caso de referência (50/100/2) com quantidade 0,0770279184 e perda estimada ≤ 0,25 — trava a correção do A1.
5. Concorrência (se houver mais de um chamador): chamadas simultâneas a `scan_once` não duplicam entrada nem corrompem caixa; se executor único for a regra, teste/documentação que imponha isso.

## 7. Limitações e dúvidas desta análise

- Análise sobre cópias locais fornecidas; o HEAD `d3cfd54...` não foi reverificado no GitHub nesta tarefa, e arquivos fora da lista (ex.: `main.py`, painel, Bridge) não foram analisados — em especial, **não sei quem chamaria `scan_once` nem se há threads**, o que afeta M4/M7.
- Sentinel e Risk não têm produtor nas cópias: não é possível avaliar se as regras reais deles são boas, só o contrato do gate.
- Sem pytest no ambiente; testes rodados via `unittest` (os testes são `unittest.TestCase`, então a cobertura executada é a mesma). Nenhum teste de performance/carga foi feito — irrelevante na escala atual.
- Sondas foram ad-hoc e não viraram testes permanentes; os casos citados devem ser promovidos a testes na etapa de integração (seção 6.4).
- Números de backtest/estratégia não foram reavaliados aqui; nada neste relatório afirma que a estratégia é lucrativa — os registros anteriores seguem negativos após taxas, e corrigir o dimensionamento (A1) tende a reduzir tamanho de posição, não a criar edge.

## 8. Recomendações priorizadas e próximo passo seguro

1. **Não integrar ainda.** Primeiro fechar os contratos da seção 6.1 (produtores de Sentinel/Risk, validade/contexto, voto estrito, decisão única, caixa livre) — são decisões de desenho, não de código.
2. Corrigir nos módulos isolados, com testes: `target_rr` validado (M1), `votes` estrito sem exceção (M2), pisos de materialidade (M3), `final_decision` fail-closed ou remoção em favor de `decide` (A3). Tudo fora do celular, suíte verde, antes de qualquer comando no aparelho.
3. Integrar em **modo sombra** com diário de decisões e divergências; revisar os dados; só então fazer a decisão valer — sempre paper trading.
4. Ao integrar, substituir a fórmula de dimensionamento do motor pela do `risk_manager` (A1/A2) e separar saída de entrada sem reentrada no mesmo candle (M5/M7).

**Próximo passo seguro (único):** aprovar/ajustar os contratos da seção 6.1 e, em seguida, uma tarefa separada e delimitada para corrigir M1/M2/M3/A3 nos módulos isolados com testes novos rodando fora do celular — sem tocar em `engine.py`, Bridge, SQLite ou backups, e sem push sem aprovação.
