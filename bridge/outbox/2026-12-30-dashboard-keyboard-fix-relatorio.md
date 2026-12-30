# Dashboard/teclado HONOR X7C — relatório técnico (2026-12-30)

Formato: handoff ULTRON_PROTOCOL.md seção 7. De: Muse. Para: ChatGPT/usuário.

## 1. Tarefa/objetivo
Corrigir teclado cobrindo campos de chave (sem colar), `\n` literal no
scanner/central, texto cortado; dashboard mais agradável; scanner
organizado; central multi-IA/status; compatibilidade Android 14
HONOR X7C; validar compilação APK 1.1.4. Branch
`feature/honor-dashboard-keyboard-fix`; master sem alteração de código.

## 2. Status
PARCIAL: código corrigido, testado e publicado na branch feature.
Compilação do APK NÃO EXECUTADA: o workflow da branch dispara em push
só para `feature/android-modular-integration-lab` (+ workflow_dispatch
manual); nenhum run foi criado para esta branch (conferido na API:
total_count=0). Sem SDK Android local para compilar fora do Actions.

## 3. Arquivos alterados (branch feature, commit 3dd9309)
- `main.py` — fecha o KV (`"""` faltante: a branch estava com
  SyntaxError, py_compile falhava); TextInput com use_bubble/use_handles
  (colar por toque longo), write_tab=False; espaçador que cresce com
  Window.keyboard_height para rolar acima do teclado; ensure_visible
  em 0,25s e 0,65s; scanner com markup (COMPRA verde/negrito, variação
  + verde / − vermelha), escapando colchetes.
- `ultron/engine.py` — `"scanner": "\n".join(lines)` (antes `"\\n"`,
  causa do `\n` literal no print do usuário).
- `buildozer.spec` — version 1.1.3 → 1.1.4.

Preservado do trabalho anterior na branch: cards, ScrollView de página,
Window.softinput_mode="below_target", central multi-IA
(ai_coordinator + gemini_client + openrouter_client), chaves só no
armazenamento privado do app (credentials.py), paper only, nenhuma
chave embutida (grep limpo), nenhuma funcionalidade removida.

## 4. Branch/commit
`feature/honor-dashboard-keyboard-fix`, commit
3dd93097e3f4542f84e5cf5701c42e096746c689 (verificado relendo
buildozer.spec/main.py na branch). Master: só este relatório na outbox.

## 5. Comandos
py_compile main.py ultron/*.py tests/*.py; unittest discover -s tests.

## 6. Matriz de testes
- py_compile: PASS (antes: FAIL SyntaxError no KV).
- Suíte unitária: PASS — 51 testes OK (ai_coordinator, credentials,
  gemini_client/specialist, openrouter_client, portfolio, risk_manager,
  safety_integration, veto_gate).
- Build APK no Actions: NÃO EXECUTADO (sem trigger para a branch).
- Instalação/teclado no aparelho: NÃO EXECUTADO.

## 7. Achados/limitações
- A master não contém a central/campos de chave do print; esse código
  vive só nesta branch (e na lab). Merge é decisão do usuário/ChatGPT.
- Para compilar: Actions → "Build ULTRON Android APK (Laboratorio)" →
  Run workflow → branch feature/honor-dashboard-keyboard-fix
  (workflow_dispatch já existe; artefato
  ultron-trader-honor-x7c-laboratorio). Alternativa: adicionar a branch
  ao trigger push do workflow — edição de workflow não passa pela
  integração (403), exige UI do GitHub com login do usuário.
- Estratégia segue negativa após taxas; só simulação/paper.

## 8. Auditoria Gemini
NÃO EXECUTADO nesta tarefa.

## 9. O que não foi alterado
Master (código), workflow, Bridge V3/V3.1, motor de decisão além da
correção de formatação do scanner, estado/diário de simulação.

## 10. Próximo passo
Disparar workflow_dispatch na branch feature, baixar o artefato,
instalar a 1.1.4 no HONOR X7C e validar teclado/colar + scanner com
print. Depois decidir merge para a master.

## 11. Estado atual
Branch feature com dashboard corrigido e 51 testes OK; APK 1.1.4
aguardando disparo manual do build; robô segue paper only.
