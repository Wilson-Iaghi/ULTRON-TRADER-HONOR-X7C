# ULTRON TRADER — Relatório: robô reiniciando ao reabrir (segundo plano)

## Identificação

- Data: 2026-12-30
- Relato do Wilson (15:47): “está reiniciando toda vez que eu abro, não está rodando em segundo plano”
- Aparelho: Xiaomi Redmi Note 14 (Android 14/HyperOS)
- Versão anterior: 1.4.1 · Versão entregue: **1.4.2**
- Branch: `feature/honor-dashboard-keyboard-fix` (sem merge, master intacta)
- Modo: paper trading apenas, sem ordens reais, sem chaves novas, estratégia e parâmetros de risco inalterados (A/B, até 10 posições, tetos vigentes)

## Resumo

O motor rodava numa thread dentro do processo da tela. Ao fechar/minimizar, o Android matava o processo; ao reabrir, o app sempre nascia pausado porque o estado “ligado” nunca era persistido. A correção move o loop para um serviço Android em primeiro plano (foreground, sticky) com notificação persistente, persiste o desejo ligado/pausado e o último ciclo, e restaura tudo ao reabrir sem resetar saldo/posições.

## Diagnóstico

1. `start_bot()` criava `threading.Thread(daemon=True)` no processo da interface; nenhum serviço Android existia no `buildozer.spec` nem permissões de foreground/notificação.
2. `running` era só memória: `_restore_session()` restaurava aba/scanner/status, mas sempre exibia “Pausado — toque em INICIAR”.
3. `entries_enabled` (modo híbrido) também não era persistido.
4. `on_pause`/`on_stop` salvavam sessão e diário, mas nada mantinha o processo vivo com a tela fechada — comportamento esperado do Android/HyperOS sem foreground service.

## Implementação

- `services = ultron:service_main.py:foreground:sticky` no `buildozer.spec`; permissões `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_DATA_SYNC`, `POST_NOTIFICATIONS`, `WAKE_LOCK`. Versão 1.4.2.
- `service_main.py`: processo separado do motor, wake lock parcial só enquanto o loop estiver ativo (liberado ao sair), flush do estado ao encerrar.
- `ultron/runtime_state.py`: estado compartilhado tela↔serviço (`runtime_state.json`, gravação atômica com fsync): `desired_running`, `entries_enabled`, geração, horário/resultado do último ciclo e snapshot. Trava entre processos (`cycle_lock`) impede dois ciclos simultâneos e duplicação de entradas/fechamentos; trava órfã expira.
- `ultron/service_runner.py`: loop testável fora do Android; respeita pausa persistida, sincroniza entradas a cada ciclo, grava snapshot e horário mesmo em falha de rede (com backoff existente), preservando snapshot anterior.
- `main.py`: INICIAR grava o desejo e sobe o serviço via `startForegroundService` (pedindo permissão de notificação no Android 13+); PAUSAR grava o desejo e para o serviço; reabrir com desejo ligado restaura snapshot, mostra “Monitorando em segundo plano”, religa o serviço e passa a acompanhar os ciclos do serviço (polling de 2s, recarregando A/B do disco); minimizar (`on_pause`) não pausa o robô; orientação de bateria/notificações na tela.
- Manifesto do APK: serviço `ServiceUltron` em processo `:service_ultron` com `foregroundServiceType="dataSync"` (o template do python-for-android não emite o tipo; ele foi declarado no manifesto gerado antes do Gradle — ver Pendências).
- Assinatura: APK reassinado com a mesma keystore da 1.4.1 (certificado SHA-256 `367c5a53…f42d`, conferido com `apksigner`), para instalar por cima preservando dados. SHA-256 do APK 1.4.2: `904b6533a1ce1810c7563c7b645c7462853c2c79811b74be59729873810793d5`.

## Testes

| Teste | Tipo | Resultado | Evidência |
|---|---|---|---|
| Suíte completa do repositório | automatizado/desktop | PASS | `python3 -m unittest discover -s tests -q` → 109 testes OK (101 anteriores + 8 novos) |
| Desejo ligado sobrevive a processo novo | automatizado | PASS | `test_desejo_ligado_sobrevive_reabertura` |
| Estado corrompido não inventa “ligado” | automatizado | PASS | `test_estado_corrompido_nao_inventa_ligado` |
| Ciclo grava snapshot e horário | automatizado | PASS | `test_ciclo_grava_snapshot_e_horario` |
| Pausado não roda ciclo | automatizado | PASS | `test_pausado_nao_roda_ciclo` |
| Trava impede ciclo duplicado | automatizado | PASS | `test_trava_impede_ciclo_duplicado` |
| Loop para com pausa persistida | automatizado | PASS | `test_loop_para_quando_pausa_persistida` |
| Falha registra e preserva snapshot | automatizado | PASS | `test_falha_registra_e_preserva_snapshot_anterior` |
| Buildozer declara serviço foreground/sticky | automatizado | PASS | `test_buildozer_declara_servico_foreground_sticky` |
| Build do APK 1.4.2 | build local | PASS | Gradle `assembleDebug` BUILD SUCCESSFUL; `aapt2` confirma versionName 1.4.2, permissões e `ServiceUltron` com `foregroundServiceType=0x1 (dataSync)` |
| Certificado igual ao da 1.4.1 | build local | PASS | `apksigner verify --print-certs` idêntico nos dois APKs |
| Segundo plano no Xiaomi (minimizar, bloquear tela, reabrir) | físico | BLOCKED | Aguardando validação do Wilson no aparelho |
| Reinício do aparelho com robô ligado | físico | BLOCKED | Sem receiver de boot (ver Pendências); reabrir o app religa pelo desejo persistido |

## Comparação antes × depois

| Aspecto | 1.4.1 | 1.4.2 |
|---|---|---|
| Onde o motor roda | thread da tela | serviço em primeiro plano, processo separado |
| Fechar/minimizar a tela | processo morre, varredura para | notificação persistente, varredura continua |
| Reabrir o app | sempre “Pausado”, toque em INICIAR | restaura ligado/pausado, snapshot e último ciclo |
| Entradas pausadas (híbrido) | perdia ao fechar | persistido e sincronizado com o serviço |
| Ciclos simultâneos tela+serviço | n/a | trava entre processos, um ciclo por vez |

## Segurança e risco

- Paper trading mantido no núcleo; nenhuma ordem real, nenhuma chave nova, nenhum parâmetro de estratégia/risco alterado.
- `runtime_state.json` não guarda segredos; chaves continuam no armazenamento privado existente.
- Wake lock parcial apenas com o robô ligado; pausar libera e encerra o serviço.
- Serviço sticky: se o sistema matar o processo, o Android pode recriá-lo; o loop só roda se o desejo persistido for “ligado”.
- Bateria: serviço contínuo consome bateria e dados; o HyperOS ainda pode restringir se a otimização de bateria estiver ativa — orientação na tela e abaixo. Não se promete segundo plano ilimitado.

## Pendências

- Validação física no Xiaomi pelo Wilson (roteiro abaixo).
- Reinício do aparelho: sem receiver de `BOOT_COMPLETED` nesta versão (o template do python-for-android não oferece ponto simples para declarar receiver + tipo do serviço no manifesto versionado). Ao reabrir o app após reiniciar, o desejo ligado é restaurado e o serviço religa sozinho.
- `foregroundServiceType="dataSync"` foi declarado no manifesto gerado localmente; para builds futuros (CI/outra máquina) é preciso reproduzir esse passo ou migrar o template, senão o Android 14 pode derrubar o serviço.
- Push/commit da branch e deste relatório: aguardando sincronização pela ponte (código local na branch feature, sem merge).

## Próximas etapas

1. Wilson instalar a 1.4.2 por cima da 1.4.1 e validar o roteiro físico.
2. Se o HyperOS ainda matar o serviço, revisar bateria/autostart do app e registrar evidência (horário do último ciclo).
3. Avaliar receiver de boot e declaração versionada do tipo do serviço numa próxima versão.

## Roteiro de validação física (Wilson)

1. Instale o APK 1.4.2 por cima do atual (não desinstale; dados e chaves são preservados). Se o instalador recusar, pare e avise antes de desinstalar.
2. Abra o ULTRON, permita notificações se pedir e toque em INICIAR. Deve aparecer notificação persistente do ULTRON.
3. Em Ajustes do Xiaomi: Apps → ULTRON TRADER → Bateria → Sem restrições (retirar otimização) e permita notificações/autostart se houver a opção.
4. Anote saldo, posições A/B e horário “atualizado”. Minimize o app, bloqueie a tela por 5–10 minutos.
5. Reabra: o app deve mostrar “Monitorando em segundo plano”, horário do último ciclo avançando, saldo e posições preservados, sem precisar tocar em INICIAR.
6. Toque em PAUSAR: a notificação deve sumir e o robô ficar pausado ao reabrir.

## Conclusão

**IMPLEMENTADA MAS NÃO VALIDADA** — correção completa em código, testes automatizados e APK gerado/assinado; falta a validação física no Xiaomi para confirmar o comportamento do HyperOS.
