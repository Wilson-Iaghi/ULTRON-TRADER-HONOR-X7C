# EXECUTAR AGORA — ULTRON MULTI-ASSET A/B, validar e compilar APK

Data: 2026-12-30
Branch exclusiva: feature/android-modular-integration-lab
Prioridade: bloqueante para APK de teste
Modo obrigatório: PAPER TRADING ONLY

O usuário confirmou os parâmetros e autorizou a alteração. A tarefa de especificação anterior está em:
bridge/inbox/2026-12-30-multi-asset-carteiras-ab.md

## Situação conhecida
A branch ainda contém o motor antigo: scanner limitado a TOP 20 + PEPE e apenas uma posição PEPE; o PaperPortfolio suporta uma posição única. O workflow #96 (run 52729154677) foi disparado por commit de documentação/tarefa e NÃO demonstra implementação multi-asset. Não reutilizar esse APK como se contivesse a nova estratégia.

## Executar
1. Implementar de fato as carteiras A/B independentes (50 USDT cada), sinais idênticos, risco A 0,5%, B 2%, até 5 posições simultâneas por carteira, risco agregado máximo 10% por carteira e perda diária máxima 15% por carteira.
2. Operar dinamicamente os símbolos elegíveis do ranking, sem regra exclusiva para PEPE.
3. Avaliar stop/target por símbolo, contabilizar fees/slippage, equity, caixa, PnL e posições separadas.
4. Preservar ledger e dados existentes, com migração/backup segura e testes.
5. Sentinel/Risk soberanos, fail-closed. Nenhuma IA consultiva pode autorizar ou superar veto.
6. Monte Carlo permanece desativado.
7. Atualizar UI Android para exibir as duas carteiras e seus resultados reais; não usar valores decorativos.
8. Implementar logging de oportunidades e motivos de veto/abstenção, sem dados secretos.
9. Atualizar testes unitários e de integração para todos os casos listados na tarefa anterior.
10. Rodar toda a suíte de testes e compileall. Corrigir tudo antes de compilar.
11. Gerar APK Android apenas após testes verdes, no mesmo SHA final.
12. Publicar relatório em bridge/outbox/2026-12-30-multi-asset-carteiras-ab-relatorio.md com commits, SHA, testes, limitações e confirmação PAPER_ONLY.

## Guardrails
- Não alterar master, não fazer merge/release, não tocar motor ativo, Bridge V3/V3.1, outros repositórios ou backups.
- Não instalar APK no dispositivo; apenas gerar artefato para o usuário testar.
- Não executar ordens reais nem adicionar integração de trading autenticada.
- Não incluir chaves/tokens em GitHub/logs.
- Se houver impedimento, reportar exatamente o que foi feito, falhou e o que falta. Não marcar como pronto.

## Critério de aceite
APK só pode ser anunciado como pronto quando:
- código da implementação multi-asset A/B está no SHA do build;
- todos os testes passam;
- workflow Android conclui success nesse SHA;
- artifact APK está disponível e associado a esse workflow;
- relatório de validação foi publicado.
