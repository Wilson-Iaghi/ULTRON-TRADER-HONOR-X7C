# ULTRON — Agente 2 (Android/build/arquitetura): análise da falha #43

Data: 2026-12-29. Papel: Muse Agente 2. **Análise somente** — nenhum código/workflow
foi alterado, nenhum push foi feito, nenhum APK foi gerado ou instalado, o motor
não foi tocado. Projeto somente paper trading/simulation.

## HEAD, branch e estado atual (ressalva importante)

- Fontes locais analisadas: cópias do **master HEAD
  `d3cfd54db7bdbca1502a931988b3ca5bd00be700`** do repositório
  `Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C`, em
  `~/workspace/ultron-trader/coordenacao-dois-muse/fontes/`.
- Contexto recebido: a execução **GitHub Actions #43 falhou** — o Buildozer pediu
  `build-tools;38.0.0rc2` embora o workflow instale `35.0.0`, e depois o AIDL
  estava ausente.
- **O estado atual pode diferir do #43**: segundo o contexto da tarefa, o HEAD
  atual já tem commits posteriores "Update android-apk.yml" e um aviso na outbox
  `2026-12-29-apk-compilado-openrouter-conectado.md`. Não verifiquei esses commits
  nem esse aviso nesta análise (não estão nas fontes locais), portanto **não afirmo
  que o problema persiste nem que já foi corrigido**. Tudo abaixo vale para as
  cópias do SHA acima e para o relato do #43.
- Branch proposta para a correção (só proposta, não implementada):
  `feature/android-modular-integration-lab`.

## Arquivos analisados

- `fontes/.github/workflows/android-apk.yml`
- `fontes/buildozer.spec`
- `fontes/main.py` (app Kivy, importa `ultron.engine.UltronEngine`)
- `fontes/erro.txt` (log parcial de Actions)
- `fontes/ultron/engine.py`, `gemini_specialist.py`, `risk_manager.py`, `veto_gate.py`
- `fontes/tests/test_gemini_specialist.py`, `test_risk_manager.py`, `test_veto_gate.py`

## Comandos/testes executados nesta análise

Executados localmente (somente leitura, fora do celular):

- `find`/`ls -R` nas fontes — inventário acima.
- `cat` do workflow, do `buildozer.spec`, do `main.py` e do `erro.txt`.
- `grep -rn` por `38.0.0`, `build-tools`, `aidl`, `skip_update`, `ndk`, etc.
  Resultado: **nenhuma ocorrência de `38.0.0`, `aidl` ou `android.skip_update`**
  nas fontes; `build-tools;35.0.0` só no workflow e
  `android.build_tools_version = 35.0.0` só no spec.
- `grep` de imports em `main.py`/`ultron/`/`tests/`: só biblioteca padrão +
  `kivy` (em `main.py`).
- `python3 -m py_compile main.py ultron/*.py` → **OK** (o `__pycache__` gerado foi
  removido em seguida para não sujar as fontes).

**Não executei build** (nem local, nem no CI), não rodei a suíte de testes do
projeto e não instalei nada. Os números abaixo são do relato do #43 e das fontes,
não de uma reprodução minha.

## Evidências nas fontes atuais

### buildozer.spec (SHA analisado)

- `p4a.branch = v2024.01.21` (python-for-android pinado, estável).
- `requirements = python3,kivy`; `android.api = 34`; `android.minapi = 23`;
  `android.archs = arm64-v8a`; permissões `INTERNET,ACCESS_NETWORK_STATE`.
- `android.build_tools_version = 35.0.0` — presente.
- **`android.skip_update` ausente** — ou seja, o comportamento padrão do Buildozer
  de atualizar/consultar o SDK fica ligado.
- `android.ndk` ausente (fica o recomendado pelo p4a pinado).
- `source.dir = .`, `source.include_exts = py,png,jpg,kv,json`, **sem
  `source.exclude_dirs`** — `tests/` e qualquer outro `.py`/`.json` da raiz do
  repo entram no pacote.
- `icon.filename = assets/ultron_icon.png` — o asset **não está nas cópias
  locais**; não pude confirmar se existe no repo nesse SHA.

### Workflow `android-apk.yml` (SHA analisado)

- `runs-on: ubuntu-22.04`; dispara em `workflow_dispatch` e push no `master`
  (**não** dispara na branch `feature/android-modular-integration-lab`).
- Instala via `sdkmanager`: `platform-tools`, `platforms;android-34`,
  `build-tools;35.0.0` — no SDK **pré-instalado do runner**
  (`/usr/local/lib/android/sdk`), que já vem com vários pacotes da imagem.
- Symlinka esse SDK para `~/.buildozer/android/platform/android-sdk` e cria
  `tools/bin/sdkmanager`/`avdmanager` como symlinks (layout legado que o Buildozer
  espera).
- `pip install buildozer cython` **sem pin de versão** — a versão do Buildozer
  muda sozinha quando sai release nova.
- Sem passo de aceite explícito de licenças (`yes | sdkmanager --licenses`),
  sem cache do Buildozer/SDK, sem preflight (não lista pacotes instalados nem
  confere `aidl` antes de buildar).
- Testes unitários rodam **antes** do `setup-python` (python do sistema do
  runner), não no Python 3.11 configurado depois — inconsistência menor.
- Upload de `bin/*.apk` com `if-no-files-found: error` (bom: falha se não gerar).

### erro.txt não é o log do #43

O `erro.txt` local é de **2026-12-27** e mostra outra falha, anterior e já
superada nas fontes atuais: o spec tinha `orientation` quebrado
(`"portrait\nicon.filename = ..."` inválido) e o Buildozer abortou na validação
do spec. Nas cópias atuais `orientation = portrait` e `icon.filename` estão em
linhas separadas e válidas. Ou seja: **não tenho o log bruto do #43**; trabalho
com o resumo recebido (pediu `38.0.0rc2`, depois AIDL ausente).

## Hipótese mais provável

**O `38.0.0rc2` não veio do spec nem do workflow — veio da atualização automática
do SDK que o Buildozer faz por padrão.** Sem `android.skip_update = True`, ao
rodar `buildozer android debug` o Buildozer consulta o repositório do Google
(`sdkmanager --list`/`--update`) e tenta instalar/usar a build-tools **mais nova
disponível**, que naquele momento era uma release candidate (`38.0.0rc2`, canal
preview). Isso ignora na prática o `35.0.0` que o workflow preparou — e, se a
instalação do RC falha, fica parcial ou o diretório
`build-tools/38.0.0rc2/` não contém o binário, a checagem seguinte do Buildozer
(`_check_aidl`, que procura `aidl` dentro da build-tools escolhida) falha com
"Aidl not found". O AIDL ausente é, portanto, **consequência**, não causa: o
`aidl` do `35.0.0` provavelmente estava lá, mas o Buildozer passou a olhar para
a pasta do RC.

Isso é consistente com relatos públicos do mesmo sintoma (Buildozer perseguindo
build-tools RC, ex. `38.0.0rc1`, e morrendo em "Aidl not found"; correção com SDK
preparado no workflow + `android.skip_update = True`) e com a documentação do
Buildozer, que lista "Aidl not found" como problema de SDK incompleto/licenças.
Fontes na seção final.

Hipóteses secundárias (menos prováveis, não descartadas sem o log do #43):

1. **SDK pré-instalado do runner**: a imagem `ubuntu-22.04` já traz um SDK com
   várias build-tools; se uma versão RC já estivesse instalada (ou uma pasta
   residual), o Buildozer poderia escolher a maior versão presente em vez da
   `35.0.0`. O workflow não lista o que já existia, então não dá para excluir.
2. **Versão do Buildozer não pinada**: uma release nova do Buildozer (instalada
   via `pip install buildozer` sem pin) pode ter mudado o padrão de
   atualização/seleção de build-tools entre uma execução e outra, explicando
   "funcionava e quebrou sem mudar o repo".
3. **Cache**: improvável neste workflow — não há `actions/cache`, cada execução
   começa limpa (exceto o SDK da imagem do runner, item 1).
4. **p4a**: improvável como origem do `38.0.0rc2` — o p4a está pinado em
   `v2024.01.21` (2024), anterior a qualquer build-tools 38; quem gerencia
   instalação de SDK/build-tools é o Buildozer, não o p4a.
5. **Configuração**: o spec está coerente (`35.0.0` nos dois lugares); o furo é a
   ausência do `skip_update`, não um valor errado.

### Teste mínimo para confirmar (uma variável por vez)

Na branch de laboratório, um único run de `workflow_dispatch` com um passo de
diagnóstico **antes** do build, sem mudar mais nada:

```yaml
- name: Diagnóstico SDK (temporário)
  run: |
    pip show buildozer cython | grep -E 'Name|Version'
    "$ANDROID_SDK_ROOT/cmdline-tools/latest/bin/sdkmanager" --list_installed
    ls "$ANDROID_SDK_ROOT/build-tools/"
    ls -l "$ANDROID_SDK_ROOT/build-tools/35.0.0/aidl"
```

- Se o log mostrar o Buildozer chamando `sdkmanager` para `38.0.0rc2` mesmo com
  `35.0.0` instalado e `aidl` presente → hipótese principal confirmada.
- Se `38.0.0rc2` já aparecer em `--list_installed`/`ls` **antes** do Buildozer →
  origem é a imagem do runner (hipótese 1).
- Em seguida, segundo run só com `android.skip_update = True` adicionado: se o
  pedido do RC some, a correção está validada.

## Revisão do pacote Kivy (estrutura)

- `main.py` na raiz + pacote `ultron/` importado como `from ultron.engine import
  UltronEngine`: estrutura padrão e correta para Buildozer/p4a.
- `ultron/` **não tem `__init__.py`** nas cópias. Em Python 3 isso funciona como
  namespace package e os testes do CI passam por esse caminho, mas é frágil no
  empacotamento p4a (coleta de arquivos por extensão). Recomendo adicionar
  `ultron/__init__.py` vazio na branch de laboratório e confirmar no APK
  (`unzip -l`) que os módulos entraram.
- Dependências: só stdlib + Kivy → `requirements = python3,kivy` está certo e
  enxuto; nada a adicionar para o motor atual.
- Sem `source.exclude_dirs`, `tests/` e demais `.py`/`.json` da raiz (incl.
  pastas da ponte, se estiverem na raiz do repo) vão para dentro do APK: bloat e
  risco de vazar arquivo que não devia ir no pacote. Proposta:
  `source.exclude_dirs = tests,bin,bridge` (ajustar ao layout real do repo).
- `icon.filename` aponta para asset não presente nas cópias — confirmar
  existência no repo; ícone ausente pode virar outra falha de build.
- UI é um KV embutido em string no `main.py`; sem `.kv` separado, ok para o
  tamanho atual. O loop roda em thread com `Clock.schedule_once` — padrão
  aceitável; nada aqui explica a falha de build.

## Correção mínima proposta (branch `feature/android-modular-integration-lab`)

Só proposta — não implementei nada. Em ordem, do menor para o maior:

1. **`buildozer.spec`: adicionar `android.skip_update = True`** (mantendo
   `android.build_tools_version = 35.0.0`). É a correção central: o SDK passa a
   ser exatamente o que o workflow preparou, sem perseguir RC.
2. **Workflow: aceitar licenças e fazer preflight** antes do build:
   `yes | sdkmanager --licenses` e um passo que falha rápido se
   `build-tools/35.0.0/aidl` não existir/for executável, imprimindo
   `sdkmanager --list_installed`.
3. **Pinar `buildozer` e `cython`** em versões conhecidas-boas (ex.:
   `buildozer==1.5.0` e um `cython` compatível com o p4a `v2024.01.21`),
   registrando as versões no log. Sem pin, o CI quebra sozinho.
4. **Disparar o workflow também na branch de laboratório** (push nela ou só
   `workflow_dispatch`, que já existe) para validar sem tocar no `master`.
5. Opcional, depois de verde: `ultron/__init__.py`, `source.exclude_dirs`,
   mover os testes para depois do `setup-python`, cache de `~/.buildozer` com
   chave incluindo hash do spec (só com `skip_update`, para o cache não
   reintroduzir build-tools errada).

Não propor: instalar `build-tools;38.0.0rc2` (é RC, canal preview), trocar o p4a
pinado, nem mexer no motor — nada disso é necessário para esta falha.

## Testes de CI propostos

- Unitários existentes (`python -m unittest discover -s tests -v`) no Python
  pinado, antes do build.
- Preflight do SDK: `sdkmanager --list_installed` contém
  `build-tools;35.0.0` e `platforms;android-34`; `test -x
  "$ANDROID_SDK_ROOT/build-tools/35.0.0/aidl"`.
- Guarda anti-regressão: falhar se o log do Buildozer contiver `38.0.0rc` ou
  `Aidl not found` (grep no log, passo `if: always()`).
- Build debug gera APK; `unzip -l bin/*.apk` contém `main.py` (ou o `.pyc`
  correspondente) e os módulos `ultron/`; `aapt2 dump badging` confere
  `package: name='org.ultron.honorx7c.ultrontrader'`, `sdkVersion:'23'`,
  `targetSdkVersion:'34'`; `apksigner verify` no APK debug.
- Varredura simples de segredos no APK/repo antes do upload (nenhuma chave de
  API no pacote — projeto é só simulação, dados públicos).

## Limitações desta análise

- Sem o log bruto do #43 (o `erro.txt` local é de outra falha, 27/12) — a
  sequência exata de comandos do Buildozer no #43 não foi vista.
- Estado atual do repo pode já diferir (commits "Update android-apk.yml" e aviso
  de APK compilado na outbox, citados no contexto, não verificados por mim).
- Não executei build nem testes do projeto; `py_compile` OK não prova que o APK
  compila nem que o app roda no HONOR X7c.
- Asset do ícone e layout completo da raiz do repo não estavam nas cópias.
- Versões exatas de Buildozer/Cython da execução #43 desconhecidas (workflow sem
  pin e sem log de versões).

## Recomendações e próximo passo seguro

1. **Próximo passo seguro**: na branch `feature/android-modular-integration-lab`,
   rodar **um** `workflow_dispatch` só com o passo de diagnóstico acima (sem
   mudar comportamento) e guardar o log — isso separa hipótese principal vs.
   SDK do runner com evidência, sem tocar no `master`.
2. Confirmada a hipótese, aplicar a correção mínima (itens 1–3) na mesma branch,
   novo run, e só então decidir merge — com o usuário ciente, um passo por vez.
3. Manter tudo em simulação/paper trading; nenhum passo aqui envolve chave de
   API, ordem real ou instalação no aparelho sem confirmação do usuário.

## Fontes web consultadas

- Relato do mesmo sintoma (Buildozer perseguindo build-tools RC `38.0.0rc1`,
  "Aidl not found", correção com `android.skip_update = True` + build-tools
  estável preparada no workflow):
  https://dev.to/nuzuli/i-shipped-my-first-android-app-from-a-budget-phone-3-dumb-mistakes-1-working-apk-3k5m
- Documentação do Buildozer (instalação/troubleshooting, "Aidl not found"):
  https://github.com/kivy/buildozer/blob/master/docs/source/installation.rst
- Issue do Buildozer com `_check_aidl` procurando `aidl` em pasta de build-tools
  RC inexistente (`35.0.0-rc4/aidl`):
  https://github.com/kivy/buildozer/issues/1809
- Issue clássica "Aidl cannot be executed" (SDK/build-tools incompletos):
  https://github.com/kivy/buildozer/issues/984
