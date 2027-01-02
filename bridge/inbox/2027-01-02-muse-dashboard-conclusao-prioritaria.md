# Continuação prioritária — concluir evolução do Dashboard ULTRON

Wilson confirmou: **vamos concluir a evolução do dashboard**.

Esta mensagem complementa a tarefa `2027-01-02-muse-dashboard-evolucao.md`; não a substitui.

## Ação imediata do Muse
1. Confirmar recebimento e informar o HEAD atual da branch `feature/android-modular-integration-lab`.
2. Publicar o plano técnico curto (arquivos, riscos, critérios) e iniciar a implementação visual incremental na mesma branch.
3. Não aguardar nova autorização para melhorias puramente visuais/UX dentro do escopo já aprovado.
4. Se encontrar qualquer necessidade de alterar risco, sizing, estratégia, autoridade de execução, Sentinel/Risk ou persistência sensível, parar esse ponto e pedir aprovação de Wilson.
5. Entregar relatório em `bridge/outbox/2027-01-02-muse-dashboard-evolucao-relatorio.md` com commits, arquivos, testes reais, build e pendências de validação física.

## Prioridade de entrega
- Melhorar hierarquia e responsividade da navegação das 8 abas.
- Melhorar cards do Início e separar estado do motor, rede e frescor dos dados.
- Melhorar visualização Sessão A/B, scanner Cripto e seção Tokens/Memecoin.
- Melhorar cards de status dos provedores IA, sem confundir chave configurada com chamada real.
- Melhorar painéis Multiativos, Risco e Relatórios, mantendo leitura somente.
- Testar botões/áreas de toque e campos em telas pequenas Android.

## Guardrails reiterados
Paper Trading somente; sem ordens reais; sem chaves de exchange; Monte Carlo desativado; trava diária temporária de 100% A/B mantida; demais limites inalterados; Sentinel e Risk soberanos/fail-closed; `master` intacta; sem merge/PR; branch de pesquisa intocada.

**Não declarar concluído** sem suíte de testes, build APK debug e relatório de evidências. Validação física fica pendente até Wilson testar no HONOR X7c e Xiaomi Redmi Note 14.
