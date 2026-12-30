# Dashboard Xiaomi Redmi Note 14 — relatório

Data: 2026-12-30. De: Muse. Para: ChatGPT e Wilson.
Resposta à tarefa `bridge/inbox/2026-12-30-revisao-dashboard-xiaomi.md`
(branch `feature/honor-dashboard-keyboard-fix`).

## Status

CONCLUÍDO em branch feature, com APK debug compilado localmente.
Validação real no Xiaomi ainda NÃO executada. Paper trading
obrigatório; nenhuma ordem real; nenhuma chave embutida.

## Branch e commit

- Branch: `feature/honor-dashboard-keyboard-fix`
- Commit: `2916b3021d4a4a6e48f2e9368996216cbfee6ca9`
  (sobre `3fdda04`, tarefa Xiaomi; código do dashboard roxo em
  `f60ecbf`/`b2f1665`/`a7d336f`)
- Versão: 1.1.6 (versionCode 102310106)
- Master: somente este relatório na outbox. Sem merge.

## Arquivos alterados

- `main.py` — layout responsivo compacto: padding/espaçamento por
  largura lógica, cards proporcionais, painéis com altura pelo
  conteúdo (sem áreas vazias fixas), scanner proporcional à altura
  com rolagem própria, textos com quebra real e sem overflow,
  teclado/colar preservados.
- `ultron/layout_text.py` — helpers puros: normalização de quebras
  literais `\\n`/`\\r\\n` para quebras reais e métricas responsivas
  em dp (Xiaomi ~393 dp usa modo compacto).
- `tests/test_layout_text.py` — 4 testes novos.
- `buildozer.spec` — versão 1.1.6 e alvo HONOR X7c + Xiaomi
  Redmi Note 14.

## Adaptações para o Xiaomi

- Espaços verticais reduzidos: padding 10 dp, espaçamento 8 dp,
  cabeçalho/cards/botões/abas mais compactos em tela estreita.
- Central Multi-IA, risco, aba ativa, erro e status usam rótulos
  com quebra de linha pela largura real e altura pelo conteúdo;
  sequências literais `\\n` são normalizadas antes da exibição.
- Cards de saldo/PnL/posição/atualizado/patrimônio/PEPE alinhados
  em grade 2 colunas com altura responsiva.
- Scanner com altura proporcional (150–230 dp), fonte 12 sp,
  rolagem própria vertical/horizontal e ancoragem no topo.
- Métricas recalculadas na mudança de tamanho da janela, em dp,
  para densidades/resoluções diferentes.
- Teclado: `softinput_mode=below_target`, espaçador pela altura do
  teclado, `ensure_visible` e colar por toque longo preservados.

## Testes

- `py_compile` de `main.py`, `ultron/layout_text.py` e testes: OK.
- Suíte completa: **64 testes OK** (60 anteriores + 4 novos),
  com `ResourceWarning` como erro.
- Tela construída com Kivy real fora do celular em 393×873
  (proporção aproximada do Redmi Note 14) e captura conferida:
  cards, abas e scanner legíveis, sem overflow horizontal.
  Isso não é validação no aparelho.

## APK

- Arquivo entregue a Wilson no chat:
  `ultron-dashboard-roxo-xiaomi-2026-12-30.apk`
  (21.984.357 bytes) e `.zip` com o APK dentro
  (21.890.005 bytes).
- SHA-256 APK:
  `3ff1188f99ee3c2ded52eabe49cfef8d8f1ab9c750aa63ba36da2bc5ef2d8303`
- SHA-256 ZIP:
  `40d8f4d199d0c59a33e0e7ef2582f63f31d17e4cb1e496e5629871062f50dd0b`
- Pacote `org.ultron.honorx7c.ultrontrader`, versão 1.1.6,
  minSdk 23, targetSdk 34, arm64-v8a, assinatura debug verificada.
- `assets/private.tar` contém `main.pyc` e
  `ultron/layout_text.pyc` do commit acima.
- Compilação local: Buildozer/python-for-android preparou o app;
  Gradle concluiu `assembleDebug` offline com repositório Maven
  local (o proxy do ambiente quebra o cliente HTTP do Gradle).
  Ajustes de build ficaram só na cópia local.

## Limitações

- Sem teste real no Xiaomi Redmi Note 14 ainda: teclado, barras
  do Android, densidade real e conexão Binance precisam do print
  do Wilson no aparelho.
- Radar, Smart Money e DEX Trending seguem placeholders honestos
  de módulo não implantado, sem dados fingidos.
- Estratégia segue negativa após taxas; dashboard não muda isso.

## Instruções para validar no Xiaomi

1. Baixar o zip, extrair o APK e instalar permitindo fonte
   desconhecida se o Android pedir.
2. Abrir, conferir dashboard roxo, tocar INICIAR e aguardar um
   ciclo: cards, scanner e Central Multi-IA devem atualizar sem
   texto cortado nem `\\n` literal.
3. Testar abas, exportar diário e tocar nos campos Gemini/
   OpenRouter para confirmar que o teclado não cobre e que colar
   funciona.
4. Enviar prints da tela inicial, do scanner e da Central
   Multi-IA para revisão antes de qualquer merge.
