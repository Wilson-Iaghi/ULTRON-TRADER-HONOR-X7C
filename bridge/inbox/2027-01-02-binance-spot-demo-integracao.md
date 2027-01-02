# Tarefa — Integração controlada Binance Spot Demo no ULTRON

**Solicitante:** Wilson  
**Coordenação/implementação:** Muse  
**Revisão de segurança e arquitetura:** ChatGPT  
**Branch autorizada:** `feature/android-modular-integration-lab`  
**HEAD conhecido no momento da abertura:** `9dbc21bb513df60c97dbdb4d2ca7064dc3774176`

## Autorização e escopo

Wilson autorizou iniciar o planejamento e a implementação de um adaptador **Binance Spot Demo/Testnet**, começando exclusivamente pelo mercado Spot. O objetivo é testar conectividade e ciclo de ordens simuladas em ambiente Demo da Binance, sem dinheiro real.

Esta autorização **não** autoriza conectar a conta Binance real, enviar ordens a produção, adicionar Futures, alterar estratégia, sizing ou controles de risco.

## Requisitos obrigatórios

1. Antes de codificar, verificar a documentação oficial atual da Binance Spot Demo/Testnet e registrar URLs, ambiente suportado, autenticação, endpoints e limitações.
2. Inspecionar a arquitetura existente e propor o menor diff possível. Não duplicar motor de estratégia nem misturar o adaptador Demo com o Paper Trading interno.
3. Manter dois modos claramente separados:
   - `PAPER_INTERNAL`: simulação atual do ULTRON, sem envio de ordens externas.
   - `BINANCE_SPOT_DEMO`: ambiente de demonstração, somente endpoints Demo/Testnet.
4. Implementar allowlist explícita dos hosts Demo e bloqueio fail-closed de qualquer host de produção. Não confiar apenas em variável de ambiente ou nome da configuração.
5. Não aceitar nem armazenar chaves de produção. Segredos Demo somente em armazenamento local seguro do dispositivo/ambiente; nunca em código, Git, APK assets, logs, bridge, relatórios ou prompts para IAs.
6. Não habilitar a integração por padrão. Exigir ativação explícita no app e mostrar permanentemente o rótulo DEMO.
7. Primeira fase deve ser **read-only**: teste de conectividade, horário, exchangeInfo, saldo Demo e leitura de estado. Nenhum envio de ordem nesta etapa.
8. Só após revisão do código e testes de isolamento, preparar uma segunda etapa separada para ordens Demo limitadas, com confirmação explícita de Wilson antes de habilitar.
9. Preservar Sentinel e Risk Manager/Veto Gate como autoridades soberanas. Qualquer falha, timeout, dado inválido, host não permitido, chave ausente ou divergência deve bloquear a operação.
10. Registrar auditoria sem expor segredos: modo, host sanitizado, timestamp, request-id, resultado e motivo de bloqueio.
11. Criar testes unitários com HTTP mock para garantir que nenhum caminho alcance produção. Não usar credenciais reais nem fazer testes de negociação em conta real.
12. Não integrar Binance Futures nesta fase. Não ativar alavancagem, margem, transferências, saques, depósitos ou endpoints de conta real.
13. Não alterar os limites atuais de risco, inclusive a trava diária temporária de 100% nas carteiras A/B. Não criar carteira, estratégia ou sizing.
14. Manter Monte Carlo desativado e arquivos preservados.
15. Não alterar `master`, não fazer merge e não misturar a branch `research/three-bots-prototypes`.

## Etapas e entregáveis

**Etapa A — Auditoria/planejamento**
- Inspecionar os módulos atuais de exchange, configuração, armazenamento de segredos, Risk Manager e Sentinel.
- Documentar endpoints Demo oficiais e diferenças de Spot Testnet/Demo.
- Publicar proposta de arquitetura, riscos e plano de testes antes de modificar código.

**Etapa B — Adaptador read-only**
- Implementar cliente Demo isolado, validação estrita de host e configuração desabilitada por padrão.
- Testar conectividade e leitura de informações/saldo com mocks e, se Wilson fornecer credenciais Demo diretamente no aparelho, teste read-only no ambiente Demo.
- Não solicitar que Wilson envie chaves no chat.

**Etapa C — Revisão**
- Publicar diff/commits, arquivos alterados, testes executados e resultados.
- Informar explicitamente se cada teste foi mock, integração Demo real ou validação física.
- Aguardar autorização explícita de Wilson antes de qualquer implementação de envio de ordens Demo.

## Critérios de aceite

- Não existe caminho de execução para host Binance de produção.
- Paper interno continua funcionando sem alteração.
- Demo é opt-in e visualmente identificado.
- Segredos não aparecem em logs, arquivos versionados ou artefatos.
- Sentinel/Risk bloqueiam em falhas e estados incertos.
- Testes comprovam isolamento e bloqueio de host não autorizado.
- Nenhuma ordem é enviada nesta primeira entrega.
- APK debug somente depois de testes; instalação e validação física ficam pendentes até Wilson testar.

## Relatório

Publicar em:
`bridge/outbox/2027-01-02-binance-spot-demo-integracao-relatorio.md`

Incluir evidências, URLs oficiais, commit SHA, diff, testes e pendências. Não declarar integração real se apenas mocks foram usados.
