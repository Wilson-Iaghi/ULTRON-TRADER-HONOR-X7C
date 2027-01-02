# ULTRON LAB2 1.5.1 lado a lado — relatório

- Data: 2027-01-02
- Versão: 1.5.1 (ULTRON LAB2)
- Agente responsável: Muse (subagente)
- Branch: feature/android-modular-integration-lab (working tree local, sem merge/master, sem push nesta etapa)

## Resumo executivo

Gerado o ULTRON LAB2 1.5.1 com pacote Android diferente para instalar lado a lado com o ULTRON LAB atual, resolvendo o conflito de assinatura/pacote já existente relatado por Wilson. Menu com emojis, tabela de informações da sessão e logo antiga preservados da 1.5.1. APK compilado com BUILD SUCCESSFUL, não instalado por Muse.

## Diagnóstico técnico

- O APK 1.5.1 anterior (`org.ultron.honorx7c.ultronlab`) conflitou com o pacote já instalado no aparelho de Wilson.
- Solução: novo nome visível **ULTRON LAB2** e novo pacote **`org.ultron.honorx7c.ultronlab2`**, instalável lado a lado sem desinstalar o LAB atual.
- O serviço foreground já resolvia pelo pacote instalado (`activity.getPackageName() + ".ServiceUltron"`), então o LAB2 aponta para o próprio serviço, confirmado no manifesto gerado: `org.ultron.honorx7c.ultronlab2.ServiceUltron`.
- Dados e chaves locais do LAB2 começam separados dos do LAB atual (pacote diferente = sandbox diferente); Wilson precisará colar as chaves de API novamente no LAB2.

## Implementação

- `buildozer.spec`: `title = ULTRON LAB2`, `package.name = ultronlab2`, versão mantida 1.5.1, ícone `assets/ultron_logo.png` (logo antiga robô 3D roxo/verde/dourado).
- `main.py`: título da notificação do serviço e texto de configuração de chaves atualizados para ULTRON LAB2.
- Testes de identidade lado a lado atualizados (`tests/test_side_by_side_package.py`, `tests/test_dashboard_tabs.py`).
- Preservado sem alteração: menu com emojis (🏠 Início, 📋 Sessão, 🪙 Cripto, 📈 Multiativos, 🤖 IA, 🛡️ Risco, ⚙️ Config, 🧾 Relatórios), tabela 📋 INFORMAÇÕES DA SESSÃO, logo no cabeçalho/ícone, motor A/B, tokens/memecoin só análise paper, Multiativos leitura, Central Multi-IA consultiva, Sentinel/Risk.
- Build no diretório conhecido `~/workspace/ultron-trader/build-lab/repo` com `GRADLE_USER_HOME` local; distribuição Gradle 8.0.2 reutilizada do cache local (download bloqueado por SSL/proxy), sem baixar executável novo.

## Testes e validações

| Teste | Resultado | Evidência |
|---|---|---|
| Suíte completa | PASS | 195 testes OK |
| Menu emojis/tabela/logo no código | PASS | grep main.py/dashboard_tabs.py/buildozer.spec |
| Build APK | PASS | BUILD SUCCESSFUL, ultronlab2-1.5.1 |
| Manifesto/identidade | PASS | app_name ULTRON LAB2, versionName 1.5.1, serviço org.ultron.honorx7c.ultronlab2.ServiceUltron |
| Conteúdo APK | PASS | private.tar com ultron/token_analysis.pyc e assets/ultron_logo.png; res/mipmap/icon.png |
| Instalação lado a lado no aparelho | BLOCKED | aguarda Wilson instalar e mandar prints |
| Validação física botões/abas | BLOCKED | aguarda Wilson tocar as 8 abas/botões e mandar prints |

## Comparação antes/depois

- Antes: ULTRON LAB 1.5.1, pacote org.ultron.honorx7c.ultronlab, conflito ao instalar.
- Depois: ULTRON LAB2 1.5.1, pacote org.ultron.honorx7c.ultronlab2, instala lado a lado; mesmo conteúdo funcional.

## Segurança e gerenciamento de risco

Paper trading exclusivo, nenhuma ordem real, sem chaves de negociação/seed, Sentinel/Risk soberanos e fail-closed, Monte Carlo desativado, risco A/B e trava diária sem alteração, nenhum segredo exposto, sem merge/master, APK não instalado por Muse.

## Pendências

- Wilson instalar o LAB2 lado a lado (sem desinstalar o LAB atual), colar as chaves de API no LAB2, tocar as 8 abas/botões, atualizar Tokens/Multiativos e mandar prints.
- Publicação no GitHub da identidade LAB2 ficou fora desta etapa (working tree local).

## Próximas etapas

1. Validação física do LAB2 1.5.1 com prints.
2. Decisões pendentes de risco: trava diária 15% e teto de posição A10%/B20%.

## Conclusão

**IMPLEMENTADA, MAS NÃO VALIDADA** fisicamente.

Artefatos:
- APK `ultron-lab2-1.5.1-lado-a-lado-2027-01-02.apk` — SHA-256 `c9f5e4ea1e6f72fb17f0749a823affff02657f07973372d553109242f0bb3f01`
- ZIP `ultron-lab2-1.5.1-lado-a-lado-2027-01-02.zip` — SHA-256 `4481f8e6e1b78fd1490527c70c3f54a4cac7dfd3e9db7d4c17d2d24e39478d6f`
