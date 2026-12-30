# Integração Risk Manager + Veto Gate — handoff (protocolo seção 7)

## 1. Tarefa/objetivo
Usuário aprovou (2026-12-30): correções mínimas + integrar Risk
Manager e Veto Gate ao motor, em laboratório, antes de nova hipótese
(convergência Gemini+OpenRouter, commit e363d68).

## 2. Status
CONCLUÍDO em branch lab. Master sem código alterado (só este
relatório na outbox). Paper only, sem chave Binance, sem ordens reais.

## 3. Arquivos
- ultron/engine.py — revalidação numérica do sizing no risk_control
  (não confia só nas flags): quantidade/entrada/stop/alvo/custo/
  orçamento finitos e >0, stop<entrada<alvo, perda estimada<=
  orçamento, orçamento<=caixa*risco, custo<=caixa.
- ultron/portfolio.py — open_position rejeita stop<=0, alvo<=entrada,
  sizing sem paper_only, perda estimada>orçamento.
- ultron/veto_gate.py — decide(..., context) registra
  symbol/candle_id/price/atr na decisão (anti-replay).
- tests/test_risk_veto_integration.py — 5 testes novos.
- buildozer.spec — versão 1.1.4 -> 1.1.5.

Nota: a branch já trazia integração parcial do ChatGPT (engine
chamando sentinel+risk via veto fail-closed, sentinel determinístico,
portfolio persistente). Esta entrega fechou as lacunas restantes:
confiança nas flags, stop<=0 aceito pelo portfolio, decisão sem
contexto.

## 4. Branch/commit
feature/honor-dashboard-keyboard-fix (mesma do dashboard/PR #1,
para não fragmentar), commit a7d336f. Base 3dd9309.

## 5. Comandos
python3 -m py_compile main.py ultron/*.py tests/*.py
python3 -m unittest discover -s tests

## 6. Matriz de testes
- Suíte completa fora do celular: 56 testes OK (51 anteriores + 5).
- Caso de referência (equity 50, preço 100, ATR 2, risco 0,5%):
  perda estimada <= 0,25 (antes ~0,2705, estouro +8,2%) PASS.
- Stop negativo (ATR 80/preço 100): bloqueado, sem posição PASS.
- Sizing adulterado (stop -5/0, perda 99, orçamento 99, qty texto):
  bloqueado pelo Risk PASS.
- Portfolio rejeita stop<=0/alvo inválido/sem paper_only PASS.
- Decisão com contexto symbol/candle/preço PASS.
- Validação no aparelho: NÃO EXECUTADO.

## 7. Achados/limitações
- Build 1.1.4 (run #94, 52723996220): artefato
  ultron-trader-honor-x7c-laboratorio gerado (21.899.266 bytes) —
  build verde; download/instalação dependem do navegador do usuário.
- Estratégia segue negativa após taxas (-0,107R 15m; -0,043R 1h).
  Integração de risco não torna a estratégia lucrativa.
- Stop modelado não garante perda máxima (gap/liquidez).
- Validação long-only (stop<entrada<alvo): short futuro exige
  direção explícita (achado Gemini).

## 8. Auditoria Gemini
Real, gemini-flash-latest, ~13,3 s: APROVADO, severidade baixa.
Achados: acoplamento long-only; tolerância float (já há 1e-9 nas
comparações de perda/orçamento; custo ganhou +1e-9); floats no
contexto anti-replay (candle_id é a chave, preço/ATR são registro).

## 9. O que não foi alterado
Master (código), Bridge V3/V3.1, estado/diário, workflow, estratégia/
sinais, dashboard. Nenhuma funcionalidade removida.

## 10. Próximo passo
Disparar build workflow_dispatch da branch (1.1.5), instalar no
HONOR X7C, validar teclado/colar + entrada simulada com veto.
Depois: revisão ChatGPT do PR #1 antes de qualquer merge.

## 11. Estado atual (seção 3)
APK 1.1.3 no aparelho; 1.1.4 compilado (artefato no run #94);
1.1.5 com RM+Veto integrados na branch lab, 56 testes OK,
Gemini APROVADO. Expectancy negativa; só simulação.
