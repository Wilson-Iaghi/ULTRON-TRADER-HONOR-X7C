# Tarefa para Muse — evolução do Dashboard ULTRON LAB 1.5.x

**Solicitante:** Wilson  
**Coordenação/revisão:** ChatGPT  
**Responsável pela implementação:** Muse  
**Branch autorizada:** `feature/android-modular-integration-lab`  
**Prioridade:** alta — UX, legibilidade e integração visual das mudanças recentes.

## Objetivo
Evoluir o dashboard Android/Kivy do ULTRON TRADER para uma interface mais clara, moderna, responsiva e fácil de operar no HONOR X7c e Xiaomi Redmi Note 14, aproveitando os módulos já existentes sem duplicar lógica.

O estado atual contém as abas Início, Sessão, Cripto, Multiativos, IA, Risco, Config e Relatórios; o mapa de abas está em `ultron/dashboard_tabs.py` e a UI principal em `main.py`. Antes de editar, confirme o HEAD atual e faça leitura do código e dos testes da branch.

## Escopo visual/funcional solicitado
1. **Início / visão geral**
   - Hierarquia visual melhor: status do monitoramento, conexão/dados atualizados, saldo paper, PnL do dia, posições simuladas e alertas/vetos.
   - Separar claramente estado do motor, estado da rede e estado dos dados (fresco/desatualizado/indisponível).
   - Mostrar horário da última atualização e idade do dado; nunca apresentar dado antigo como atual.
   - Ações Iniciar/Pausar e Tentar novamente com feedback visual claro, mantendo as ações existentes.

2. **Sessão A/B**
   - Cards comparáveis para carteira A e B: saldo paper, PnL, posições, vitórias/derrotas e bloqueios.
   - Alertas pendentes e filtros de horário/evento com rótulos explícitos de ALERTA ou VETO.
   - Não introduzir controles editáveis para risco.

3. **Cripto / scanner**
   - Melhorar tabela/lista de ativos: símbolo, preço, variação, sinal, estado e motivo resumido.
   - Distinguir oportunidade informativa de entrada simulada aprovada.
   - Exibir tokens/memecoin em área separada, com origem dos dados, idade do snapshot, checklist de segurança e motivo do VETO.
   - Preservar o comportamento fail-closed atual: token sem comprovação suficiente permanece VETO; nenhum score pode sobrepor veto.

4. **Multiativos**
   - Manter B3/ETF e macro em área isolada das carteiras cripto.
   - Mostrar fonte, timestamp, estado do cache e motivo de indisponibilidade.
   - Somente leitura; não criar integração com corretora.

5. **Central Multi-IA**
   - Cards por provedor (Gemini, OpenRouter, Groq): estado real da chamada, modelo/provedor quando disponível, latência, horário, decisão e motivo.
   - Diferenciar CONFIGURADA, CHAMADA REAL, ERRO, TIMEOUT, MOCK/TESTE e ABSTENÇÃO; não afirmar que houve chamada quando não houve.
   - Consenso consultivo, histórico e divergências legíveis.
   - IA não altera risco, não executa e não contorna Sentinel/Risk.

6. **Risco e auditoria**
   - Painel somente leitura com os limites vigentes, origem/configuração e estado dos vetos.
   - Não modificar qualquer limite, sizing, trava, regra de carteira ou autoridade de veto.
   - Preservar expressamente a trava diária temporária de 100% das carteiras A/B nesta fase de coleta Paper Trading.

7. **Relatórios e experiência móvel**
   - Melhorar leitura do histórico, exportação e estado de exportação.
   - Garantir botões e campos com área de toque adequada, texto sem corte, rolagem previsível, teclado sem encobrir campos, e navegação consistente em telas pequenas.
   - Evitar sobrecarga de cores; usar cor e ícone com significado consistente e também texto acessível.

## Regras invioláveis
- Paper Trading exclusivamente. Sem ordens reais, sem cliente de execução, sem chaves de exchange.
- Não alterar limites/controles de risco, inclusive trava diária 100% A/B.
- Sentinel e Risk Manager/Veto Gate soberanos e fail-closed.
- Monte Carlo permanece desativado; não apagar seus arquivos.
- Não implementar estratégia MHI, martingale, soros ou lógica de execução derivada dos robôs de terceiros.
- Não enviar segredos/tokens/chaves para logs, screenshots, relatórios ou Git.
- Não alterar `master`; não fazer merge nem PR sem autorização.
- Não misturar nem modificar `research/three-bots-prototypes`.
- Não substituir dados ausentes por números inventados; indicar N/D, desatualizado ou VETO.

## Plano de trabalho exigido
1. Fazer inventário do dashboard atual e mapear cada componente/aba para os módulos já existentes.
2. Publicar primeiro um plano curto com arquivos que pretende alterar, riscos de regressão e critérios de aceite.
3. Implementar em commits pequenos somente na branch autorizada, preservando APIs e lógica de negócio sempre que possível.
4. Criar/atualizar testes para navegação, estados de dados, renderização/responsividade, labels de IA, VETO e persistência.
5. Rodar a suíte completa e informar número real de testes, comandos, resultados e falhas.
6. Fazer build APK debug, registrar SHA-256 e artefato; não instalar nem declarar validação física.
7. Publicar relatório detalhado em `bridge/outbox/2027-01-02-muse-dashboard-evolucao-relatorio.md`.

## Critérios de aceite
- Nenhuma regressão nos testes existentes.
- Todas as abas acessíveis e conteúdo legível no Android em telas pequenas.
- Estado de rede/dados separado de estado do motor.
- IA mostra status de chamada com honestidade e sem confundir configuração com chamada real.
- Tokens e oportunidades mostram origem/idade e motivo de veto.
- Nenhum caminho de UI consegue alterar risco ou liberar operação que Sentinel/Risk vetaram.
- Paper Trading confirmado; Monte Carlo desativado; master intacta.
- Validação física marcada como PENDENTE até Wilson testar o APK nos aparelhos e enviar evidências.

**Wilson é a autoridade final.** Se qualquer melhoria exigir alterar risco, estratégia, autoridade de execução ou arquitetura de segurança, interrompa e peça aprovação explícita antes de implementar.
