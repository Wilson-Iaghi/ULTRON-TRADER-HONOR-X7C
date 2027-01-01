# ULTRON LAB 1.4.7 — dashboard moderno em abas

## Identificação
- Projeto: ULTRON TRADER / ULTRON LAB lado a lado
- Data: 2027-01-01
- Agente responsável: Muse
- Branch: feature/android-modular-integration-lab
- Versão: 1.4.7
- Pacote: org.ultron.honorx7c.ultronlab
- Tarefa de origem: Wilson autorizou dashboard moderno em abas na lab, cada informação/caixa em uma aba, mais organizado e explicado, com chaves API registradas localmente.

## Resumo executivo
Dashboard reorganizado em 7 abas principais — Início, Cripto, Multiativos, IA, Risco, Config e Relatórios — com painel explicativo da aba ativa, explicação curta dentro de cada página e status em linguagem direta. Motor A/B, Multiativos Fase 1, Central Multi-IA, indicadores, Sentinel/Risk, serviço em segundo plano e TLS certifi da 1.4.6 preservados. Paper trading somente, sem merge/master e sem instalação por Muse.

## Diagnóstico técnico
A 1.4.6 concentrava resumo, scanner, oportunidades, carteiras, Money Manager, indicadores, Multiativos, Central IA e chaves numa página longa; os atalhos clássicos apenas rolavam até a seção. Isso dificultava acompanhar junto e saber onde cada caixa mora. As chaves já persistiam localmente com autosave e status mascarado, mas ficavam no fim da página, sem área própria nem explicação de registro.

## Implementação
- `ultron/dashboard_tabs.py` (novo): mapa puro das 7 abas, ordem, rótulos, título, explicação, dica de status e tradução das abas antigas salvas em sessão (mercados/radar/smart/dex/oportunidades/operacoes/money/indicadores → Cripto; historico → Relatórios; desconhecida → Início).
- `main.py`: barra de abas principais fixa sob o cabeçalho; painel explicativo da aba ativa; páginas `tab_inicio`, `tab_cripto`, `tab_multiativos`, `tab_ia`, `tab_risco`, `tab_config` e `tab_relatorios`, mostrando só a ativa (altura/opacidade/disabled) e mantendo os mesmos IDs internos e callbacks.
  - Início: selo de estado, 4 cards, erro/tentar novamente, iniciar/pausar monitoramento e pausar/retomar entradas.
  - Cripto: subnavegação clássica Mercados/Radar/Smart Money/DEX/ULTRON IA/Multiativos e atalhos Carteiras A/B, Money Manager e Indicadores, com scanner, oportunidades, caixa A/B, Money Manager e indicadores.
  - Multiativos: scanner B3/ETF somente leitura e botão atualizar.
  - IA: Central Multi-IA consultiva e consenso.
  - Risco: risco e varredura explicados, sem alterar parâmetros.
  - Config: chaves Gemini/OpenRouter/Groq/brapi/FRED registradas neste aparelho, campos password, autosave ao sair do campo/fechar, salvar/apagar e status mascarado CONFIGURADA/AUSENTE com data. Campo vazio preserva a salva. Nenhum segredo embutido no APK, no repositório ou em log.
  - Relatórios: exportar diário sem chaves e status do aparelho.
- `buildozer.spec`: versão 1.4.7, pacote lado a lado e certifi preservados.
- `tests/test_dashboard_tabs.py` (novo), `tests/test_dashboard_classic.py` e `tests/test_side_by_side_package.py`: expectativas da nova organização e da versão.

## Testes e validações
| Teste | Resultado | Evidência |
|---|---|---|
| Suíte completa automatizada | PASS | 169 testes OK (164 anteriores + 5 novos de abas) |
| Abas na ordem e caixas na página certa | PASS | tests/test_dashboard_tabs.py |
| Sessão antiga traduzida para aba nova | PASS | normalize_tab testado |
| Chaves persistentes/mascaradas, sem segredo embutido | PASS | testes de abas + credenciais |
| Parser KV do Kivy | PASS | Parser(content=KV) sem erro, 8 regras |
| Instância visual Kivy desktop | BLOCKED | ambiente sem display/libmtdev; não declarado como validado |
| Build APK LAB 1.4.7 | PASS | BUILD SUCCESSFUL, manifesto versionName 1.4.7 |
| SHA-256 APK | PASS | 219d0f41966b6d30d989d287efc5663b62d0d2c24ccbdf9e009eca774487353a |
| SHA-256 ZIP | PASS | 2430ac1ae3fd022704b43cbae8becff78bf8d258cf24e657d0ba114bfb3194a8 |
| Validação física Xiaomi/Honor | BLOCKED | Wilson atualizar o LAB por cima, conferir abas/teclado/rolagem, salvar chaves, atualizar Multiativos e mandar prints |

## Comparação antes/depois
Antes: página única longa, atalhos rolando até seções, chaves no fim. Depois: 7 abas nomeadas, só a página ativa visível, explicação e status por área, Config própria para chaves registradas e Relatórios próprio para diário/status. Nenhuma regra de entrada, risco, carteira ou veto foi alterada pela reorganização.

## Segurança e gerenciamento de risco
Paper trading exclusivo, nenhuma ordem real, sem chave de corretora/Binance, sem segredo no APK/repositório/log/chat. Chaves de API continuam só no sandbox privado do aparelho (0600, sem backup Android, limitação de texto puro já declarada; Android Keystore segue pendência futura). Sentinel e Risk Manager soberanos e fail-closed, Monte Carlo desativado, trava diária não alterada, TLS certifi da 1.4.6 preservado, sem merge/master.

## Pendências
- Wilson instalar/atualizar o ULTRON LAB 1.4.7 por cima do LAB atual (não desinstalar, para preservar chaves/dados locais) e validar com prints: abas, rolagem, teclado na Config, chaves CONFIGURADA após reabrir, Multiativos com preços/macro e serviço em segundo plano.
- Decisões antigas seguem abertas: trava diária 100% coleta temporária versus 15% e teto de valor por posição A/B.
- Criptografia de chaves com Android Keystore continua fora desta etapa.

## Próximas etapas
1. Validação física da 1.4.7 com prints de Wilson.
2. Revisão ChatGPT/Gemini deste relatório na ponte.
3. Só depois, próxima fase autorizada por Wilson.

## Conclusão
IMPLEMENTADA, MAS NÃO VALIDADA
