# ULTRON — Central Multi-IA + Indicadores Fase 1 (lab 1.4.3)

Data: 2026-12-31
Agente: Muse
Branch: feature/android-modular-integration-lab
Versão: 1.4.3 (base lab 1.4.2)
Autorização: Wilson — "Publica na lab e compila APK"

## Identificação
Port do trabalho de 2026-12-31 (Groq + histórico + indicadores) para a lab 1.4.2, adotada por Wilson como fonte única após auditoria das duas branches.

## Resumo executivo
Central Multi-IA consultiva com Gemini, OpenRouter e Groq; histórico/auditoria local; indicadores Fase 1 como filtro/veto. Paper trading only.

## Diagnóstico técnico
Branch feature/honor-dashboard-keyboard-fix remota estava em 1.1.5; lab em 1.4.2 com A/B, Money Manager, scanner, persistência e foreground service. Trabalho de hoje nasceu sobre base antiga e foi portado.

## Implementação
- ultron/groq_client.py: Groq consultivo, modelo openai/gpt-oss-20b, chave local/env, fail-closed AGUARDAR.
- ultron/ai_history.py: histórico JSONL provider/modelo/decisão/motivo/quando, sem segredos.
- ultron/ai_coordinator.py: 3 provedores em paralelo, consenso ≥2 sem decisão contrária, execution_authority=False.
- ultron/credentials.py + main.py: campo/status Groq mascarado.
- ultron/indicators/: SuperTrend, RSI, EMA200, ADX, ATR, MarketState; só candle fechado, anti-repaint.
- ultron/engine.py: 300 candles, buy exige MarketState permissivo além do score; snapshot/scan expõem indicadores.
- main.py/service_main.py: seção indicadores e gravação de histórico.
- buildozer.spec: versão 1.4.3.

## Testes e validações
| Teste | Resultado | Evidência |
|---|---|---|
| Suíte completa lab + novos | PASS | 150 testes, python3 -m unittest discover -s tests |
| Compilação Python | PASS | main.py, service_main.py, ultron/*.py |
| Provedores mock | PASS | testes automatizados Gemini/OpenRouter/Groq |
| Chamada real no APK | BLOCKED | exige chave real no aparelho |
| Validação física Xiaomi/Honor | BLOCKED | layout, histórico, serviço |
| Backtest/ablation Fase 1 | BLOCKED | eficácia não concluída |
| Trava diária | PASS — decisão confirmada | Wilson confirmou em 31/12/2026 manter temporariamente DAILY_LOSS_LIMIT=1.0 (100%) nas carteiras A/B exclusivamente para Paper Trading e coleta de informações. Não reduzir para 15% nem alterar sem nova autorização. Demais controles permanecem inalterados. |

## Comparação antes/depois
Antes: Gemini+OpenRouter, sem Groq, sem indicadores Fase 1, sem histórico unificado. Depois: 3 provedores consultivos, histórico, MarketState com veto por indicador.

## Segurança e gerenciamento de risco
Paper trading, nenhuma ordem real, nenhuma chave Binance, Sentinel/Risk soberanos fail-closed, IA/indicador não libera entrada sozinho, Monte Carlo desativado, sem merge/master, limites A/B preservados exceto trava diária divergente acima.

## Decisão de Wilson — trava diária de coleta
Em 31/12/2026, Wilson confirmou que prefere manter o limite diário temporário em 100% da referência do dia nas carteiras A e B para testes e coleta de informações, exclusivamente em Paper Trading. A configuração é intencional nesta fase e não deve ser tratada como erro nem reduzida para 15% sem nova autorização explícita. Esta decisão não altera os demais limites ou controles de risco. Sentinel e Risk Manager permanecem soberanos e fail-closed.

## Pendências
- Compilar APK (Actions na lab) e validar fisicamente no Xiaomi/Honor.
- Executar chamadas reais controladas dos provedores, distinguindo-as dos testes mock.
- Backtest/ablation antes de concluir eficácia dos indicadores.

## Próximas etapas
APK 1.4.3, instalação por Wilson, prints, chamada real provedores, backtest.

## Conclusão
IMPLEMENTADA, MAS NÃO VALIDADA. A trava diária em 100% está confirmada por Wilson como configuração temporária de coleta em Paper Trading, não como falha.
