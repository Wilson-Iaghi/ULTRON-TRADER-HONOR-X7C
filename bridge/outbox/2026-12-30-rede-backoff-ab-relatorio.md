# ULTRON TRADER — Rede Binance, backoff, dado obsoleto e consistência A/B

## A. Identificação

| Item | Valor |
|---|---|
| Projeto | ULTRON TRADER |
| Tarefa | Diagnóstico Errno 103, reconexão automática, dado obsoleto e A/B idênticas |
| Data e horário | 2026-12-30, 12:18–12:31 America/Fortaleza |
| Agente responsável | Muse implementador |
| Branch de código | `feature/honor-dashboard-keyboard-fix` |
| Commit de código | `a1179b619da3bc24919bc45038cb173f55fb4b85` |
| Versão | 1.4.1 |
| APK | `ultron-1.4.1-rede-backoff-2026-12-30.apk` |
| SHA-256 APK | `505de80483c11976af7abacbf9b45ff5973d7a6474bab1607bdfefdf42fb48da` |
| SHA-256 ZIP | `85e9596b486aef047e6d9ffd9d0fc8eb7e6c74643a9649392c26e869797c1ad8` |

Divergência registrada: a auditoria pedia branch
`feature/android-modular-integration-lab`, mas a decisão direta anterior de
Wilson mantém a branch atual `feature/honor-dashboard-keyboard-fix`. Não houve
migração sem nova decisão dele. Na master entra somente este relatório.

## B. Resumo executivo

- Solicitado: auditar a falha de rede do print das 12:18, reconexão com
  backoff, dado desatualizado, bloqueio de entradas sem dado fresco,
  persistência durante a falha, consistência A+B, scanner após reconexão e
  mensagens por classe de erro; explicar A e B ambas em 49,70 USDT e caixa
  A+B de 0,05 USDT.
- Desenvolvido: módulo `ultron/market_network.py`, integração no motor e no
  loop Android, resumo compacto de posições e exposição/caixa na tela.
- Resultado: 101 testes automatizados aprovados e APK 1.4.1 compilado com o
  mesmo certificado da 1.4.0.
- Situação: implementado, aguardando validação física de Wilson na rede do
  aparelho. Não considerar resolvido só pelo botão TENTAR NOVAMENTE.

## C. Diagnóstico técnico

### Errno 103

`URLError: <urlopen error [Errno 103] Software caused connection abort>` é
`ECONNABORTED`: a conexão TCP foi abortada no transporte. Isso não prova queda
da Binance; é compatível com troca 4G/Wi-Fi, operadora, economia de bateria ou
o sistema encerrando o socket. A versão anterior usava um único host
(`api.binance.com`), timeout de 15 s, nenhuma classificação e repetia a cada
30 s indefinidamente. Se um candle do lote falhava, o ciclo inteiro falhava.

No print, última atualização válida 11:55:27 e print às 12:18: dado com
cerca de 23 minutos, sem idade exibida de forma destacada. Entradas já não
abriam sem coleta, mas a tela não diferenciava causa nem agenda de reconexão.

### A e B idênticas

Não é bug de cálculo encontrado: é consequência matemática do teto de valor
de 20% da equity por posição nova, autorizado por Wilson. Com equity de
50 USDT, o teto é 10 USDT. Sem teto, custo aproximado é
`orçamento de risco / distância percentual do stop`. O teto morde em A quando
a distância do stop é menor que cerca de 2,5% e em B quando é menor que
cerca de 10%. Stops típicos do motor são apertados; então A e B são cortadas
para o mesmo valor de 10 USDT, com mesma quantidade e mesmo risco efetivo,
anulando a diferença 0,5% versus 2% nesses casos. Com stop largo, o teto não
morde e B arrisca cerca de 4x A, provado em teste.

### Caixa quase zerada

Cinco posições por carteira a até 20% cada podem investir até cerca de 100%
da equity. Caixa A+B de 0,05 USDT com patrimônio de 99,41 USDT é coerente com
exposição quase total; não é perda nem erro de soma. O risco é concentração e
falta de caixa para novas oportunidades. Nenhuma reserva nova foi criada sem
autorização.

## D. Implementação

- Hosts públicos oficiais, nesta ordem: `data-api.binance.vision`,
  `api.binance.com`, `api-gcp.binance.com`, `api1`–`api4.binance.com`.
- Fallback entre hosts somente para transporte/DNS/TLS/timeout/5xx, no máximo
  4 tentativas por requisição, timeout de 8 s.
- HTTP 403/418/429 nunca gira de host, para não contornar limite/bloqueio por
  IP; respeita `Retry-After`.
- Classificação sanitizada: sem internet/DNS, timeout, conexão recusada,
  conexão interrompida, TLS, rate limit, IP bloqueado, Binance indisponível,
  HTTP e resposta inválida, com mensagem própria para cada classe.
- Backoff automático entre ciclos: 30, 60, 120, 240 e teto de 300 s, com
  jitter; `Retry-After` maior prevalece. Botão TENTAR NOVAMENTE permanece.
- `exchangeInfo` em cache por 30 minutos para reduzir peso de rede; tickers e
  candles continuam frescos por ciclo.
- Falha de candle de um símbolo não derruba o lote: esse símbolo fica sem
  entrada/saída no ciclo e a contagem de falhas aparece no status. Rate
  limit/bloqueio interrompe o ciclo inteiro.
- Idade do dado: última coleta válida registrada; dado é vencido após 90 s.
  Entrada só é avaliada com coleta fresca do ciclo; coleta que já nasce
  vencida desliga entradas daquele ciclo, mantendo saídas apenas com candle
  fresco do próprio símbolo.
- Durante a falha, posições, saldos, histórico e patrimônio persistem e a
  tela mostra última atualização válida e que entradas estão bloqueadas.
- Card de posições compacto: dois símbolos e `+N outras`, sem truncar no meio.
- Seção de risco mostra exposição atual A+B, caixa livre percentual e o
  aviso de que o teto de 20% pode igualar A e B com stop apertado.
- Arquivos: `ultron/market_network.py` novo; `ultron/engine.py`, `main.py`,
  `buildozer.spec`, `tests/test_market_network.py` novo e
  `tests/test_dashboard_snapshot.py` alterados.

## E. Testes e validações

| Teste | Resultado | Evidência |
|---|---|---|
| Funcional | PASS | Suíte automatizada completa: 101 testes OK |
| Cálculos | PASS | Teto iguala A/B com stop apertado e B ≈ 4x A com stop largo |
| Persistência | PASS | Falha simulada de scan preserva posições, caixa, equity e histórico |
| Integração | PASS | Fallback de host após Errno 103; 429/418 sem girar host |
| Segurança | PASS | Paper only, sem chave Binance, sem ordem real, risco inalterado |
| Android | BLOCKED | APK 1.4.1 compilado; validação física na rede de Wilson pendente |

Testes automatizados não são validação física. O print das 12:18 é evidência
da falha na versão anterior, não da correção.

## F. Comparação antes e depois

| Item | Antes | Depois |
|---|---|---|
| Host | Só `api.binance.com` | Hosts oficiais com fallback limitado |
| Retry | 30 s fixo indefinido | Backoff 30–300 s com jitter e Retry-After |
| Erro | Genérico com detalhe técnico | Classe e mensagem por causa |
| Dado vencido | Horário antigo sem idade | Última válida, idade e bloqueio explícitos |
| Falha de 1 candle | Derrubava o ciclo | Símbolo isolado, sem entrada nele |
| Card posições | Lista truncada | Resumo com `+N outras` |
| Exposição | Não comunicada | Exposição e caixa livre percentuais |

Problemas ainda existentes: a rede do aparelho pode continuar abortando
conexões; a correção recupera e classifica, não conserta operadora/sistema.
A igualdade A/B com stop apertado continua enquanto o teto de 20% for igual
nas duas carteiras.

## G. Segurança e gerenciamento de risco

- PAPER TRADING mantido.
- Nenhuma ordem real enviada e nenhuma chave de negociação Binance usada.
- Parâmetros de risco preservados: A até 0,5%/teto agregado 10%, B até
  2%/teto 20%, até 10 posições, valor máximo 20% por posição, perda diária
  máxima de 15%.
- Sentinel e Risk Manager/Veto Gate soberanos e fail-closed.
- Monte Carlo preservado e desativado.
- Nenhuma credencial ou segredo exposto; logs de rede sanitizados.

## H. Pendências

- Wilson instalar a 1.4.1 por cima da 1.4.0, sem desinstalar, e validar
  reconexão alternando Wi-Fi/4G e aguardando o backoff sem tocar no botão.
- Confirmar no aparelho: última atualização válida, idade do dado, mensagem
  por classe e scanner/oportunidades voltando após reconectar.
- Decisão de Wilson sobre A/B: manter teto igual de 20% aceitando igualdade
  com stop apertado, ou autorizar tetos diferentes por carteira.
- Decisão de Wilson sobre reserva de caixa, se quiser limitar exposição
  total abaixo de cerca de 100% com 5 posições.

## I. Próximas etapas

| Prioridade | Tarefa | Responsável | Critério de conclusão |
|---|---|---|---|
| 1 | Validar reconexão no aparelho | Wilson | Prints antes/durante/depois da falha |
| 2 | Revisar este relatório | ChatGPT | Parecer por critério, sem presumir validação física |
| 3 | Decidir teto A/B e reserva | Wilson | Autorização expressa antes de mudar parâmetro |

## J. Conclusão

**IMPLEMENTADA, MAS NÃO VALIDADA.**

Causa classificada, recuperação automática com backoff implementada e
testada em automação, nenhuma entrada sem dado fresco nos testes, sem perda
de posições/saldos/histórico na falha simulada e valores A+B consistentes.
Falta a prova física de reconexão na rede do aparelho de Wilson.
