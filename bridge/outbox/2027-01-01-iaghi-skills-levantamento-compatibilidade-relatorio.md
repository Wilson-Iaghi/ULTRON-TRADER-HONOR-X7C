# IAGHI-SKILLS — levantamento de compatibilidade

Data: 2027-01-01
Agente: Muse
Branch ULTRON: feature/android-modular-integration-lab
SHA inicial ULTRON: 3a3e1eeebdf6a59df9cb703c4c514ddfe77e2563
Escopo: somente análise; nenhuma integração implementada.

## Skills examinadas (SHA-256 do SKILL.md no snapshot local)
| Skill | SHA-256 | Prontidão |
|---|---|---|
| ultron-backtest | a6cd57eae6daccd3f7e5de5608d99f5155875ef487d737226ace3b8d667cb7aa | READY FOR DESIGN |
| ultron-quant-testing | 0f3e3869be490a87e324466041ee9a51bbae6b0771b437ae36b23b66a8377937 | READY FOR DESIGN |
| ultron-market-data | 6a2b044b39cc384601ae8ba1cc000cb394341ab00ea8036c26b6ab3bc6ad1d2a | BLOCKED para B3 sem especificação própria |
| ultron-android-services | 7e23bffb831407560bae22b30731509866db64fa1fdaa748aee1490aea78b3f6 | READY FOR DESIGN |
| ultron-security-audit | 0d958f12e124d306e3746bbc4d3bb484eb94bfebba9550ffc33ba8726516e14b | READY FOR DESIGN |

O HEAD remoto exato de IAGHI-SKILLS não foi provado pelo snapshot local; hashes acima identificam o conteúdo examinado.

## Inventário ULTRON confirmado
- CRYPTO/motor: `ultron/engine.py`, `ab_trading.py`, `portfolio.py`, `opportunities.py`, `market_network.py`, `candle_quality.py`.
- Risco/veto: `ultron/sentinel.py`, `risk_manager.py`, `veto_gate.py`, `money_manager.py`.
- Multiativos: `ultron/multiativos/{client,cache,calendar,scanner,macro,dashboard,universe}.py`.
- Indicadores: `ultron/indicators/{supertrend,rsi,ema,adx,atr,market_state}.py`.
- IA consultiva: `ai_coordinator.py`, `ai_history.py`, clientes Gemini/OpenRouter/Groq.
- Android/serviço: `main.py`, `service_main.py`, `service_runner.py`, `runtime_state.py`, `session_state.py`, `file_lock.py`, `credentials.py`, `buildozer.spec`.
- Backtest/testes: `backtest_live.py`, `backtest_ab.py`, `tests/` com 176 testes na rodada da auditoria.

## Matriz
| Skill | Consumidor potencial | Integração futura proposta | Lacunas/riscos |
|---|---|---|---|
| backtest | backtest_live.py, multiativos scanner | harness offline fora do APK, walk-forward/custos | fonte B3 ajustada/plano/termos BLOCKED; Binance != B3 |
| quant-testing | tests/, risk/veto | checklist CI e casos de borda versionados | não executar texto da skill como código |
| market-data | market_network.py; multiativos/client.py | adaptadores separados Binance e B3 | skill é Binance-only; calendário/liquidez B3 próprios |
| android-services | main/service/persistência | checklist build/serviço/validação física | Keystore, HyperOS/MagicOS e assinatura exigem aparelho |
| security-audit | CI/revisão diff | scanner de segredos/permissões somente leitura | falso positivo/negativo; rotação continua humana |

## Arquitetura recomendada
Menor privilégio: skills fora do APK, consultadas por agentes/CI; catálogo somente leitura com nome, hash, origem e versão; nenhum Loader executando código/texto como instrução; adaptadores são código ULTRON testado, não skill embutida; logs de consulta sem segredos; atualização por hash aprovado e rollback para hash anterior; indisponibilidade não altera Sentinel/Risk nem libera entrada.

Diagrama: IAGHI-SKILLS (referência) -> agentes/CI (leitura) -> proposta aprovada por Wilson -> código/testes ULTRON -> Sentinel/Risk soberanos. Sem seta de execução das skills para ordens.

## Futura implementação, se Wilson aprovar
Arquivos prováveis: novo catálogo documental, testes de conformidade e relatórios; nenhum arquivo foi alterado por este levantamento. Fases: desenho, protótipo CI somente leitura, auditoria, decisão Wilson. Critérios: hash íntegro, sem segredo, sem autoridade de execução, regressão verde e validação física quando Android.

## Testes e bloqueios
| Item | Resultado | Evidência |
|---|---|---|
| Leitura das 5 skills e hashes | PASS | tabela acima |
| Inventário de módulos | PASS | caminhos concretos |
| Registry/Loader/adaptadores | NOT TESTED | não autorizado implementar |
| HEAD remoto IAGHI-SKILLS | BLOCKED | snapshot local sem prova remota |
| Validação física | BLOCKED | depende Wilson/aparelho |

## Conclusão
Levantamento concluído; integração NÃO INICIADA. Parar e aguardar revisão ChatGPT e decisão expressa de Wilson.
