# ULTRON TRADER — Trava diária temporária de coleta em 100%

## Identificação
- Data: 2026-12-30
- Agente: Muse, coordenação técnica
- Decisão de Wilson: “Isso, trava diária de 100% do saldo simulado”
- Branch de código: `feature/android-modular-integration-lab`
- Commit de código: `667adeb3d513f31ea9a7fb7dce3483fbd6c1aa36`
- Conclusão: **IMPLEMENTADA MAS NÃO VALIDADA** no aparelho

## Resumo
A trava diária foi alterada para 100% do saldo/equity simulado de referência do dia, por carteira A/B, como modo temporário de coleta para desenvolver o gerenciamento e reunir informações em paper trading. Não é ausência de trava: perda igual ou maior que a referência bloqueia novas entradas.

## Diagnóstico anterior
- Carteiras A/B: trava diária de 15%.
- Sentinel legado PEPE: trava absoluta de 1,50 USDT.
- Dashboard e Money Manager exibiam 15%.

## Implementação
- `DAILY_LOSS_LIMIT = 1.0` e `DAILY_LOSS_MODE = "coleta_temporaria_100pct"` nas carteiras A/B.
- Estado de cada carteira registra fração, modo, referência do dia e evento de auditoria `trava-diaria-coleta-100pct`.
- Virada de dia atualiza a referência com equity atual, nunca negativa; restauração preserva a referência.
- Sentinel calcula o limite como 100% da equity de referência quando nenhum limite absoluto explícito é fornecido.
- Dashboard, tela de risco e Money Manager exibem o modo de coleta em 100%.
- Preservados: paper trading, dados públicos Binance, sem chave de negociação, sem ordem real, Monte Carlo desativado, Sentinel/Risk soberanos fail-closed, risco por operação A até 0,5% e B até 2%, teto de valor de 20%, tetos agregados A 10% e B 20%, última porta de risco e veto.

## Testes
| Teste | Resultado | Evidência |
|---|---|---|
| Perda menor que 100% não bloqueia pela trava diária | PASS | `tests/test_daily_loss_collection_mode.py` |
| Perda igual/maior que 100% bloqueia novas entradas | PASS | equity 0 e negativa retornam `perda_diaria`/`trava_perda_diaria` |
| Virada de dia e restauração preservam referência | PASS | referência 50, depois 40 após virada e reabertura |
| Outras travas continuam bloqueando | PASS | duplicado, risco por operação e Sentinel por volatilidade |
| Suíte completa | PASS | `python3 -m unittest discover -s tests -q`: 135 testes OK |
| Validação física Xiaomi/HONOR | BLOCKED | aguardando Wilson e APK novo |
| APK novo | BLOCKED | build release depende de keystore de assinatura de Wilson |

## Comparação antes/depois
- Antes: A/B bloqueavam a 15% e Sentinel legado a 1,50 USDT.
- Depois: A/B e Sentinel bloqueiam somente ao atingir 100% da referência do dia; demais controles seguem ativos.

## Segurança e risco
- Somente paper trading e dados públicos da Binance.
- Nenhuma chave de negociação, ordem real, merge ou alteração de master além deste relatório na ponte.
- Saldo negativo não é aceito para nova entrada e sizing inválido continua rejeitado sem inflar caixa.
- Modo temporário de coleta não valida estratégia nem autoriza dinheiro real.

## Pendências e próximas etapas
- Wilson validar fisicamente quando houver APK instalável.
- Definir quando encerrar o modo de coleta e qual trava diária permanente adotar.
- Decisões restantes: cooldown, diferenciação A/B, abstenção de IA, boot receiver, keystore release e Android Keystore.

## Conclusão classificada
**IMPLEMENTADA MAS NÃO VALIDADA** — código e testes publicados na branch de laboratório; validação física e APK pendentes.
