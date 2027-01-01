# ULTRON LAB 1.4.9 — Correção dos botões do dashboard em abas

- Data: 2027-01-01
- Versão: ULTRON LAB 1.4.9 (pacote `org.ultron.honorx7c.ultronlab`, lado a lado)
- Agente responsável: Muse
- Branch: `feature/android-modular-integration-lab` (sem merge, sem master)
- Modo: paper trading somente; nenhuma ordem real; sem chaves no APK

## Identificação

Wilson relatou em 2027-01-01 que, no ULTRON LAB compilado (1.4.8,
dashboard em abas da 1.4.7), nenhum botão funcionava. Esta entrega
diagnostica, reproduz, corrige e recompila como 1.4.9.

## Resumo executivo

Causa raiz encontrada e corrigida: as páginas de aba inativas ficavam
na árvore de widgets com `height: dp(0)` e `disabled: True`, mas os
filhos mantinham tamanho cheio e transbordavam sobre a tela inteira.
No Kivy, `Widget.on_touch_down` retorna `True` (consome o toque)
quando o widget está `disabled` e colide com o ponto tocado. Resultado:
uma camada invisível de widgets desabilitados cobria abas, botões de
ação e campos, e nenhum toque chegava aos botões visíveis.

Correção: só a página da aba ativa permanece na árvore de widgets
(`_sync_tab_pages`); as inativas são destacadas e reanexadas ao trocar
de aba, preservando `ids` e valores digitados (ex.: campos de chave).

## Diagnóstico técnico

Reprodução em desktop (Kivy 2.3.1, Xvfb, janela 400x800, árvore real
do `main.py` 1.4.8):

- Botões de páginas inativas apareciam com tamanho cheio e
  `disabled=True`, sobrepostos aos visíveis (ex.: "ATUALIZAR
  MULTIATIVOS", "Exportar diário" e "SALVAR CHAVES" sobre o botão de
  entradas da aba Início).
- Widgets desabilitados de abas inativas colidiam até com o centro do
  botão de aba "Cripto" (rótulo do Money Manager) e do botão "Iniciar
  monitoramento" (indicadores, Multiativos, Central IA, risco,
  TextInput de chave).
- Fonte do Kivy confirma o consumo: `kivy/uix/widget.py`,
  `on_touch_down`: `if self.disabled and self.collide_point(*touch.pos):
  return True`.
- Os handlers (`on_release: root.select_tab(...)`,
  `toggle_monitoring`, `refresh_multiativos`, `export_diary`,
  `save_provider_keys`) estavam corretos no KV; o toque é que nunca
  chegava. Os testes anteriores só conferiam texto no código, sem
  simular toque — por isso o bug passou.

## Implementação

- `main.py`: removidos `height`/`opacity`/`disabled` condicionais das
  sete páginas de aba; novo `_sync_tab_pages()` chamado na
  inicialização (após restaurar sessão) e em toda troca de
  `active_tab` (`on_active_tab`). Página ativa inserida antes do
  `keyboard_spacer` na ordem visual.
- `buildozer.spec`: versão 1.4.8 → 1.4.9.
- `tests/test_dashboard_tabs.py`: teste de regressão
  `test_botoes_sem_camada_invisivel_de_aba_inativa` e versão 1.4.9;
  `tests/test_side_by_side_package.py`: versão 1.4.9.
- Preservados: motor A/B, Money Manager, Central Multi-IA, indicadores
  Fase 1, Multiativos Fase 1 auditado, TLS certifi, chaves locais
  mascaradas, Sentinel/Risk soberanos, Monte Carlo desativado, trava
  diária sem alteração.

## Testes e validações

| Teste | Resultado | Evidência |
|---|---|---|
| Reprodução do bug 1.4.8 (geometria/colisão, desktop Xvfb) | PASS | Widgets disabled de abas inativas colidindo com aba Cripto e Iniciar monitoramento |
| Toque real simulado 1.4.9 (UnitTestTouch na árvore real) | PASS | Iniciar/pausar entradas, troca das 7 abas, Atualizar Multiativos, Exportar diário, Salvar/Apagar chaves: todos os handlers dispararam |
| Suíte completa automatizada | PASS | 177 testes OK (176 anteriores + 1 regressão de botões) |
| Compilação Python `main.py`/`service_main.py` | PASS | `py_compile` sem erro |
| Build APK LAB 1.4.9 | PASS | BUILD SUCCESSFUL (ver hashes na entrega) |
| Validação física no aparelho | BLOCKED | Wilson precisa atualizar o LAB por cima, sem desinstalar, e confirmar botões/abas com prints |

## Comparação antes/depois

- Antes (1.4.7/1.4.8): nenhuma aba nem botão respondia no aparelho;
  camada invisível desabilitada consumia todos os toques.
- Depois (1.4.9): só a página ativa existe na árvore; toque simulado
  na árvore real dispara todos os handlers conferidos.

## Segurança e gerenciamento de risco

Paper trading exclusivo, nenhuma ordem real, nenhuma chave de
negociação, nenhum segredo embutido no APK/GitHub/logs. Risco,
Sentinel/Risk e trava diária sem alteração. Monte Carlo desativado.
Sem merge e sem alteração na master.

## Pendências

- Validação física: atualizar ULTRON LAB 1.4.9 por cima do LAB atual
  (sem desinstalar, para manter chaves/dados), tocar cada aba,
  Iniciar/Pausar, Atualizar Multiativos, Exportar diário e Salvar
  chaves; enviar prints.
- Se algum botão específico ainda falhar no aparelho, enviar print da
  aba e dizer qual botão; log não é necessário nesta etapa.

## Próximas etapas

1. Wilson valida fisicamente a 1.4.9 com prints.
2. ChatGPT revisa este relatório na ponte.
3. Backtest Multiativos e fases seguintes seguem BLOCKED/aguardando
   decisão expressa, como já registrado.

## Conclusão

**IMPLEMENTADA, MAS NÃO VALIDADA** fisicamente. Causa raiz corrigida,
toque real simulado PASS em desktop, 177 testes PASS e APK 1.4.9
compilado; falta a confirmação no aparelho de Wilson.
