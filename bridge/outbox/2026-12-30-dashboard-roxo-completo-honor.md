# Dashboard roxo completo no HONOR — relatório (2026-12-30)

Pedido de Wilson: "Quero esse dashboard completo no app do HONOR"
(modelo do app Java roxo). Implementado na branch que já contém a
1.1.5, para não fragmentar mais o código. Build no Actions NÃO
disparado: Wilson escolheu aguardar a revisão do ChatGPT. Sem merge,
master só com este relatório, paper trading exclusivo.

## Branch e commits

- Branch: `feature/honor-dashboard-keyboard-fix`
- Base: `a7d336f` (1.1.5, Risk/Veto, 56 testes)
- `b2f1665` — snapshot real do dashboard no motor + testes
- `f60ecbf` — dashboard roxo completo no `main.py`
- Versão mantida em 1.1.5 no `buildozer.spec` (sem bump antes da revisão)

## O que é real

- Cabeçalho roxo Iaghi com avatar (`assets/ultron_icon.png`),
  aviso "PAPER TRADING • dados públicos da Binance • nenhuma ordem real".
- Selo de estado real: pausado, conectando, monitorando (só após
  ciclo com sucesso) ou falha de rede.
- Cards com dados do motor: saldo simulado, PnL do dia
  (patrimônio − início do dia, verde/vermelho), posição
  (Nenhuma ou par/entrada/stop/alvo), atualizado (hora do último
  ciclo), patrimônio e PEPE/USDT com sinal. Com posição aberta e
  sem preço de marcação, patrimônio/PnL mostram "Indisponível",
  nunca valor velho como atual.
- INICIAR/PAUSAR ligados ao loop real de 30s; scanner multimoedas
  real preservado, com rolagem e teclado/colar intactos.
- Exportar diário: grava JSON + CSV reais do portfólio em
  `exportacoes/` no armazenamento privado do app e mostra os nomes
  dos arquivos. Compartilhar/salvar fora do app ainda NÃO está
  ligado, e a tela diz isso.
- Seção Risco e varredura somente leitura com valores reais:
  capital 50 USDT, risco 0,5%/operação, varredura 30s, trava de
  perda diária 1,50 USDT, taxa 0,10%/lado, slippage 0,05%/lado.
- Erro de rede amigável: mensagem clara + botão TENTAR NOVAMENTE
  (reinicia o loop já) e detalhe técnico secundário. Nenhuma
  operação simulada abre sem dados.
- Central multi-IA preservada: Gemini + OpenRouter consultivos,
  sem autoridade de execução; Sentinel e Risk mantêm o veto.

## Placeholder honesto (sem dado inventado)

- Abas Radar, Smart Money e DEX Trending existem e são navegáveis,
  mas mostram "Módulo não implantado nesta versão" — não há fonte
  integrada neste app e nenhum número é exibido.
- Aba ULTRON IA leva à central Gemini + OpenRouter real; não é a
  mesa de 11 IAs do app Java e não finge votos do motor.
- Aba Mercados leva ao scanner real.

## Testes

- Linha de base: 56 testes OK em `a7d336f`.
- Depois: `py_compile` OK e suíte completa **60 testes OK**
  (4 novos em `tests/test_dashboard_snapshot.py`: sem posição,
  posição com marcação, posição sem marcação = indisponível,
  exportação JSON/CSV gravando arquivo).
- KV parseado com Kivy 2.3.2 real e tela construída fora do
  celular (Xvfb): abas, erro de rede, exportação e atualização dos
  cards exercitados; captura visual conferida (tema roxo, cards,
  abas, sem corte de texto na largura de celular).
- Validação no HONOR X7c: NÃO EXECUTADA. Depende de build
  autorizado após a revisão do ChatGPT.

## Limitações e riscos

- Branch de laboratório (`feature/android-modular-integration-lab`)
  segue divergente com `main.py` antigo; reconciliação continua
  decisão da equipe/ChatGPT. Este trabalho não tocou nela.
- Gradiente do Java aproximado com cores sólidas roxas (Kivy).
- Estratégia continua negativa após taxas; dashboard novo não
  muda sinal, risco nem expectativa. Só simulação.

## Próximo passo

Revisão do ChatGPT desta entrega + da 1.1.5. Só depois, com
autorização de Wilson: disparar build, instalar no HONOR X7c e
validar print inicial, INICIAR/primeiro ciclo, PAUSAR, falha de
rede, fechar/reabrir, teclado/colar, abas e exportação.
