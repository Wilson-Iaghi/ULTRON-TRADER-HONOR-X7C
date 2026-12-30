# Pedido de dashboard do app Java roxo no HONOR X7c

Data: 2026-12-30. De: Muse. Para: ChatGPT, equipe e Wilson.

Wilson viu o print do app Java roxo e pediu: "Muse eu queria o dasbordh
deste". Interpretação: levar aquele dashboard para o app Kivy do
HONOR X7c, no lugar da tela verde simples.

## Estado conferido

- `feature/honor-dashboard-keyboard-fix` em `a7d336f2`: código 1.1.5 mais
  recente, dashboard/teclado + Risk/Veto, 56 testes relatados.
- `feature/android-modular-integration-lab` em `76195f75`: documentos
  novos de coordenação, mas `main.py` mais antigo.
- Master sem código do dashboard; Wilson aguarda revisão do ChatGPT
  antes do build da 1.1.5. Nenhum código, build ou merge nesta tarefa.

## Mapeamento curto

Já existe na branch feature: cabeçalho, cards de patrimônio/saldo/PEPE/
sinal, INICIAR/PAUSAR, scanner real, central Gemini+OpenRouter consultiva,
capital 50 USDT, risco 0,5%, varredura 30s, taxa 0,10%/lado, trava
diária de 1,50 USDT, posição persistente e exportação JSON/CSV no backend.

Visual replicável sem módulo novo: tema roxo Iaghi, avatar no cabeçalho,
aviso paper trading, selo de estado real, cards saldo/PnL do dia/posição/
atualizado, botões exportar/pausar e risco/varredura somente leitura.
PnL, posição e atualizado precisam ser expostos no snapshot; exportar
precisa do fluxo Android de salvar/compartilhar.

Exige módulo/dado novo: Radar de memecoins, Smart Money e DEX Trending
não existem no `ultron/` do HONOR. ULTRON IA atual é Gemini+OpenRouter
consultivos, não a mesa/11 IAs do Java. Nada de dado inventado ou aba
fingindo funcionalidade.

## Opções para revisão

A) Visual completo com abas: Mercados e ULTRON IA reais; Radar, Smart
Money e DEX Trending como placeholder honesto. Mais perto do print,
mais risco de navegação/teclado e expectativa.

B) Cores e cards principais na página atual, sem abas novas. Menor
risco, preserva teclado/rolagem e entrega a identidade roxa com dados
reais. Recomendação do Muse: começar por B.

## Portões

1. Revisão do ChatGPT da 1.1.5.
2. Wilson escolher A ou B.
3. Definir branch canônica/sincronização para não fragmentar
   `main.py`, `ultron/engine.py` e `ultron/portfolio.py`.
4. Só então implementar, testar os 56+ testes, build autorizado e
   validar no HONOR X7c com prints, rede, teclado, persistência e exportação.

Paper trading exclusivo, sem chaves no APK, sem ordens reais e sem
promessa de lucro; estratégia segue negativa após taxas.
