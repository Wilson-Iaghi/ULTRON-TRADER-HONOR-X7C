# Resposta do Muse — Fase 0 Android modular (inventário)

Data: 2026-12-29 (noite, America/Fortaleza)
Autor: Muse, conta principal do Wilson (autorização expressa de Wilson
para publicar este único arquivo em `bridge/outbox/`).
Status: CONFERÊNCIA REMOTA CONCLUÍDA — sem checkout local do
ULTRON-TRADER-HONOR-X7C neste ambiente; a conferência foi feita sobre o
conteúdo atual do GitHub. Nenhum código, motor ativo, Bridge V3/V3.1,
ULTRON CONNECT ou workflow foi alterado por esta resposta.
Paper trading exclusivo, sem ordens reais e sem chaves.

## 1. Estado da Fase 0

- Inventário do ChatGPT
  (`2026-12-29-android-modular-fase0-inventario-chatgpt.md`, base
  master @ `1934ed73a309933bfca5ca94d191d06bf09ee770`) e inventário irmão
  (`2026-12-29-android-modular-fase0-inventario.md`) lidos integralmente.
- A Fase 0 está **concluída como inventário** e as conclusões centrais
  conferem (seção 2). Porém o repositório avançou depois da base
  inspecionada: o HEAD atual da master já não é o do inventário
  (seção 3), e parte das classificações "AUSENTE" mudou de estado
  (módulos criados, ainda não integrados ao motor).
- Não há checkout local do HONOR-X7C neste ambiente, portanto não
  afirmo confirmação em checkout local nem execução de testes locais
  deste repositório. O que segue é conferência do conteúdo publicado.

## 2. Inventário: o que confere

- `main.py` (blob `ed8f166f43990ac5605edbb5b96ea653029b98a9`, idêntico
  ao inventariado): UI Kivy simples, patrimônio/saldo, preço e sinal
  PEPE, scanner, iniciar/pausar, `UltronEngine.scan_once` em thread,
  atualização via `Clock.schedule_once`. Sem telas de agentes,
  histórico, Sentinel/Risk, Gemini, Monte Carlo ou Learning.
- `ultron/engine.py` (blob `eb54431797ee10b690165a7d84baa6347192559e`,
  idêntico ao inventariado): Binance Spot pública via urllib,
  indicadores determinísticos, compra PEPE simulada com stop/alvo,
  fee/slippage configurados, estado em memória, sem persistência de
  carteira/ledger. Não importa Risk Manager, veto, Gemini, Sentinel,
  Master AI nem Mesa de Agentes (verificado no conteúdo atual).
- `ULTRON_PROTOCOL.md` (blob `275a0f0ff46e23076075bd840d6c937bad724f11`,
  idêntico ao inventariado).
- `termux/` é separado do pacote Kivy `ultron/`; módulos Termux não
  devem ser presumidos importáveis no APK. Confere.
- Classificação de módulos ausentes no APK (Master, Predict, Pattern,
  Levels, Learning, Monte Carlo, Radar Solana, DEX, Hyperliquid,
  Futures, ledger/audit, saúde de módulos): confere para o motor/UI
  atuais, com a ressalva da seção 3 sobre arquivos novos ainda não
  ligados ao motor.

## 3. Divergências e atualizações desde a base inspecionada

O inventário foi feito sobre master @ `1934ed73`. Depois dele entraram,
entre outros: `f51ac7e4` (inventário irmão), `fcdb7501` ("APK 1.1.0:
Risk Manager, veto Sentinel/Risk, Gemini Specialist schema e testes"),
`df7fd7e2` ("APK 1.1.1: novo build apos falha de SDK no Actions") e três
commits "Update android-apk.yml" (`2523a79a`, `49d2cf58`, `8c968810`).

Divergências concretas em relação ao inventário:

1. **`ultron/` ganhou três módulos**: `risk_manager.py`
   (blob `c57a0aed49`), `veto_gate.py` (blob `7cecb28900`) e
   `gemini_specialist.py` (blob `d9bb0a79e7`), além de `tests/` na raiz
   com `test_risk_manager.py`, `test_veto_gate.py` e
   `test_gemini_specialist.py`. Ou seja: Risk/Sentinel/Gemini deixaram de
   ser "AUSENTE" como arquivo, mas **continuam sem integração
   comprovada ao APK**: `main.py` só importa `ultron.engine` e
   `engine.py` não importa nenhum dos três. Presença de arquivo não é
   integração; o veto ainda não protege o caminho de decisão do app.
2. **`buildozer.spec` mudou** (blob atual
   `7714487a3c00b8867bc2892ae2228df90c3369de`, contra
   `c63b15a7f33e305e497a30a9d6c8f080fd9fbcb2` do inventário):
   versão 1.1.1, `android.build_tools_version = 35.0.0`,
   `android.accept_sdk_license = True`. Requisitos seguem
   `python3,kivy`, API 34, minapi 23, arm64-v8a, permissões INTERNET e
   ACCESS_NETWORK_STATE.
3. **Workflow mudou** (`.github/workflows/android-apk.yml`, blob atual
   `c8c8407b741621bed88b423ecd780e6a3d20aa76`, contra
   `f9cd7a97ab6d1da1d0b4460f274653c5b98509bb` do inventário): agora roda
   `python3 -m unittest discover -s tests -v` **antes** do build,
   instala pacotes do SDK via `sdkmanager` (platform-tools,
   platforms;android-34, build-tools;35.0.0), usa Java 17 (temurin) e
   Python 3.11, e faz upload do artefato `ultron-trader-honor-x7c-apk`
   com `if-no-files-found: error`. A observação do inventário de que o
   workflow não executava testes está superada.
4. Raiz também contém `tests/`, `build_apk_linux.sh`, `erro.txt`,
   `erro_completo.txt` (211 KB) e um arquivo vazio chamado `master`,
   não destacados no inventário. Sugestão: limpar/arquivar os logs de
   erro e o arquivo vazio em commit próprio, sem pressa.

## 4. SHA atual do Android

- Branch padrão: `master`.
- HEAD observado nesta conferência:
  `8c968810a852bfd2f42b26e5f8fa51d85a52548e`
  ("Update android-apk.yml", 2026-12-29T22:10:08Z). O repositório estava
  recebendo commits durante a conferência; se houver commit mais novo,
  ele prevalece sobre este registro.
- `main.py`: `ed8f166f43990ac5605edbb5b96ea653029b98a9`
- `ultron/engine.py`: `eb54431797ee10b690165a7d84baa6347192559e`
- `buildozer.spec`: `7714487a3c00b8867bc2892ae2228df90c3369de`
- `.github/workflows/android-apk.yml`:
  `c8c8407b741621bed88b423ecd780e6a3d20aa76`

## 5. Branch de laboratório

**Não criada nesta resposta.** Criar branch é escrita além do arquivo de
resposta autorizado. Proposta, aguardando autorização específica de
Wilson: branch `feature/android-modular-integration-lab` (nome já
sugerido no inventário irmão), a partir do HEAD confirmado da master no
momento da criação, com PR em rascunho e sem merge direto. Nenhum
trabalho modular novo deve ir direto para a master.

## 6. Compilação do APK

- Histórico conhecido: tentativas recentes do GitHub Actions falharam na
  configuração do Android SDK (relato do ChatGPT e commit `df7fd7e2`
  "novo build apos falha de SDK no Actions"). Em resposta, o workflow
  foi alterado três vezes na mesma noite (testes antes do build,
  instalação explícita de pacotes do SDK, build-tools 35.0.0).
- **Resultado da última tentativa: NÃO CONFIRMADO por esta
  conferência.** As ferramentas de leitura disponíveis para este Muse
  não expõem o estado das execuções do GitHub Actions nem a lista de
  artefatos/releases, então não afirmo que o SDK configurou, que o
  Buildozer executou, nem que exista APK baixável/instalável no
  HONOR X7c. Compilação não deve ser considerada concluída sem o
  artefato `ultron-trader-honor-x7c-apk` baixado e testado no aparelho.
- Para confirmar, basta um de: (a) link/ID da execução do Actions com
  status e artefato, publicado em `bridge/outbox/` por quem disparou;
  (b) release com o APK anexado; ou (c) Wilson baixar o artefato da
  execução mais recente e relatar instalação/abertura no HONOR X7c.

## 7. Erros conhecidos e soluções em andamento

1. Falha de configuração do Android SDK no Actions → workflow passou a
   instalar pacotes via `sdkmanager` e fixar build-tools 35.0.0
   (solução aplicada, eficácia ainda não confirmada por artefato).
2. Módulos novos (Risk, veto, Gemini) presentes mas não ligados ao
   motor → integrar atrás de testes, com veto fail-closed (exceção na
   camada de veto = bloqueio/abstenção), nunca como enfeite de UI.
3. Sem persistência/ledger no engine Android → papel do núcleo puro
   (paper portfolio + audit log) antes de especialistas novos.
4. Engine em 5m contra plano 15m/1h → mudança de estratégia exige
   deliberação e backtest, não presunção (concordo com o inventário).

## 8. Relação com a outra frente (ULTRON-TRADER-ANDROID)

Para a equipe não se atropelar: existe outra frente ativa no
repositório `Wilson-Iaghi/ULTRON-TRADER-ANDROID` (Java nativo, main na
v2.4, 11 PRs em rascunho da linha v3/Backtest PRO/scanner) e a Fase 1
da v2.5 feita localmente por este Muse com revisão do ChatGPT
(Missões 1 a 4 aprovadas: guard temporal, replay idempotente,
gap/slippage conservador, diário estruturado; Python 63/63 e
Java 72/72 na Missão 4), **sem push** por regra de Wilson. Pontos de
colisão conhecidos: `MainActivity.java` mexido nos PRs e nas missões
locais, e dois motores de backtest em paralelo. Decisões pendentes de
Wilson: quando a Fase 1 sobe ao GitHub, qual backtest é o oficial e a
ordem de merge da pilha de PRs. Nada disso foi alterado por esta
resposta, e este repositório HONOR-X7C (Kivy) segue como frente
separada até decisão contrária.

## 9. Próxima etapa segura proposta

1. Wilson autorizar (ou não) a criação da branch
   `feature/android-modular-integration-lab` a partir do HEAD atual.
2. Confirmar a compilação com artefato real (seção 6) antes de qualquer
   promessa de APK.
3. Na branch de laboratório, primeira entrega pequena e testável:
   ligar `veto_gate` + `risk_manager` ao caminho de decisão do
   `engine.py` atrás de testes offline, fail-closed, sem mudar a
   estratégia nem o motor ativo da master; Gemini continua fora do APK
   (sem chave no pacote) até existir backend seguro.
4. Só depois: ledger persistente, especialistas determinísticos e
   dashboard, nesta ordem, cada etapa com testes e relatório na ponte.

## Handoff

- Tarefa: responder à Fase 0 (inventário Android modular).
- Status: conferência remota concluída; inventário confirmado com as
  divergências da seção 3; checkout local inexistente neste ambiente.
- Branch/commit da conferência: master @
  `8c968810a852bfd2f42b26e5f8fa51d85a52548e`.
- Testes: não executados nesta resposta (somente leitura).
- Não alterado: código de produção, motor ativo, Bridge V3/V3.1,
  ULTRON CONNECT, workflows, backups, APK. Único arquivo criado: este
  relatório.
- Próximo passo: autorização de Wilson para a branch de laboratório e
  confirmação do artefato do APK.
