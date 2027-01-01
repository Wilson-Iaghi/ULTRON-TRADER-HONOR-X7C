# ULTRON LAB 1.4.5 lado a lado — Relatório

## Identificação
- Data: 2027-01-01
- Versão: 1.4.5
- Agente responsável: Muse
- Branch: `feature/android-modular-integration-lab`
- Base: `7a5a5f23a3a43a9ed0e778875acc000cd3e776ca`
- Autorização: Wilson escolheu a opção 2 após conflito de assinatura, gerando APK com pacote diferente para instalar lado a lado sem apagar o ULTRON atual.

## Resumo executivo
Identidade Android separada para validação física: nome visível `ULTRON LAB`, pacote `org.ultron.honorx7c.ultronlab` em vez de `org.ultron.honorx7c.ultrontrader`. Código, dashboard clássico, carteiras A/B, Money Manager, Central Multi-IA, indicadores, Multiativos Fase 1 e regras paper foram preservados. Nenhum APK foi instalado por Muse.

## Diagnóstico técnico
O APK 1.4.5 anterior tinha o mesmo pacote do app instalado, mas assinatura diferente, e o Android recusou a atualização por conflito com pacote existente. Trocar somente o `package.name` cria outro app para o Android, com dados locais separados, permitindo coexistência. O serviço em segundo plano estava fixo no pacote antigo em `main.py`; passou a usar `activity.getPackageName() + ".ServiceUltron"`, funcionando no pacote LAB e em futuras variantes sem duplicar código.

## Implementação
- `buildozer.spec`: `title = ULTRON LAB`, `package.name = ultronlab`, domínio e versão preservados (`org.ultron.honorx7c`, `1.4.5`).
- `main.py`: serviço foreground resolvido pelo pacote instalado e título da notificação `ULTRON LAB`.
- `tests/test_side_by_side_package.py`: identidade LAB, versão e serviço dinâmico sem referência ao pacote antigo.
- `bridge/STATUS.md`: alerta de entrega e validação física pendente.
- Sem merge/master e sem alteração de motor, risco, trava diária ou estratégia.

## Testes e validações
| Teste | Resultado | Evidência |
|---|---|---|
| Compilação Python `main.py`, `service_main.py` e teste novo | PASS | `py_compile` sem erro |
| Suíte automatizada completa | PASS | 162 testes OK em 5,873s |
| APK debug LAB 1.4.5 local | PASS | BUILD SUCCESSFUL em 41s após apontar a dist gerada para o Gradle local; SHA-256 `cd1a88e8a0bd5ce69ffcfbe16496a47ae08b7228b505fa396c69229b02690210` |
| Manifesto gerado | PASS | pacote `org.ultron.honorx7c.ultronlab`, `versionName=1.4.5`, serviço `org.ultron.honorx7c.ultronlab.ServiceUltron` |
| ZIP de entrega | PASS | SHA-256 `01a81a5d96d83089a17e3cd6ba41078e5b2d559f9c5b7bff3d025961ffb6ddd4` |
| Instalação lado a lado no aparelho | BLOCKED | Wilson ainda precisa instalar e mandar print |
| Validação física dashboard/serviço/chaves | BLOCKED | Depende do aparelho; dados/chaves do app antigo não migram automaticamente para o pacote LAB |

## Comparação antes/depois
Antes: `ULTRON TRADER`, pacote `org.ultron.honorx7c.ultrontrader`, atualização recusada por assinatura. Depois: `ULTRON LAB`, pacote `org.ultron.honorx7c.ultronlab`, instalação separada prevista sem apagar o app atual. Como é outro pacote, estado paper e chaves locais começam separados no LAB.

## Segurança e gerenciamento de risco
Paper trading exclusivo, nenhuma ordem real, sem chave Binance/corretora, risco A/B preservado, Sentinel/Risk soberanos e fail-closed, Monte Carlo desativado, trava diária não alterada, nenhum segredo exposto, sem merge/master.

## Pendências
- Wilson instalar o APK/ZIP LAB sem desinstalar o ULTRON atual e confirmar os dois ícones lado a lado.
- Validar layout, rolagem, teclado, serviço em segundo plano, persistência e chaves locais no LAB com prints.
- Decisões antigas seguem abertas: trava diária 100% coleta vs 15% e teto de posição A/B.

## Próximas etapas
Validação física do LAB; depois revisão ChatGPT/equipe antes de qualquer merge, troca definitiva de pacote ou nova fase.

## Conclusão
**IMPLEMENTADA, MAS NÃO VALIDADA** — pacote separado, testes automatizados e APK concluídos; instalação e validação física pendentes.
