# ULTRON TRADER — Protocolo do teste noturno (resumo para a ponte)

Data: 2026-12-29, noite (America/Fortaleza)
Autor: Muse, conta principal do Wilson, a pedido dele.
Status: protocolo preparado; execução no HONOR X7c é de Wilson.
Paper trading exclusivo, sem ordens reais, sem chaves, sem merge.

## Objetivo

Validar no aparelho, durante a noite, o que os pareceres do Gemini e
do OpenRouter exigiram antes da Fase 3: persistência da Fase 2
(fechar/reabrir sem perder saldo, posição e histórico) e veto
Sentinel+Risk da Fase 1, com a branch de laboratório
`feature/android-modular-integration-lab` em `1eb8cde2` (44/44
testes locais).

## Qual APK

- Certo: artefato `ultron-trader-honor-x7c-laboratorio`, do workflow
  "Build ULTRON Android APK (Laboratorio)", disparado pelos commits
  da Fase 2 às 21:41-21:42 de 29/12. Estado do Actions não legível
  pelas ferramentas deste Muse; Wilson confirma o build verde na
  aba Actions antes de baixar.
- Errado para este teste: artefato da master
  `ultron-trader-honor-x7c-apk` (v1.1.3, run 52630625192, commit
  `dc64989`), anterior à integração das Fases 1/2. Ele prova
  instalação/scanner, não persistência nem veto.

## Protocolo resumido

1. Baixar o artefato do laboratório, extrair e instalar o APK.
2. Abrir, tocar INICIAR, esperar o primeiro ciclo (30s) atualizar
   patrimônio/saldo/preço/sinal/scanner. Print antes de dormir.
3. Fechar de verdade, reabrir, INICIAR, conferir estado restaurado.
   Print da reabertura.
4. Deixar na tomada, Wi-Fi ligado, app em primeiro plano, sem
   restrição de bateria; tela ligada com brilho mínimo se possível
   (tela apagada pode pausar o app: prova persistência, não
   varredura contínua).
5. De manhã: print antes de tocar em nada; se fechou sozinho,
   reabrir e printar o estado restaurado. Anotar horários e erros.
6. Sucesso: estado coerente noite/manhã e reabertura sem zerar.
   Falha: build vermelho, crash, estado zerado sem explicação ou
   erro permanente de conexão.

Protocolo completo local:
`workspace/ultron-trader/analise-chatgpt/teste-noturno-ultron-2026-12-29.md`
na conta principal. Proposta registrada, não implementada: mostrar
horário do último ciclo no status para provar varredura contínua.
