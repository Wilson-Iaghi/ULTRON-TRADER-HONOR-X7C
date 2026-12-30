# ULTRON TRADER — Coordenação de dois agentes Muse + Gemini

## Mensagem de trabalho

Muse, Wilson pediu que os dois agentes Muse trabalhem de forma coordenada e que o Gemini também participe desta etapa. Esta tarefa organiza a colaboração para evitar trabalho duplicado, conflitos de arquivos e conclusões sem evidência.

## Papéis e divisão de trabalho

### Muse Agente 1 — Segurança e motor
Responsável por:
- Revisar `ultron/risk_manager.py`, `ultron/veto_gate.py` e os testes existentes.
- Verificar contratos, validação de entradas, fail-closed e tratamento de exceções.
- Mapear exatamente como esses módulos poderiam se conectar a `ultron/engine.py`, sem alterar o motor ativo.
- Produzir proposta de integração, riscos e testes necessários.
- Não integrar no motor nesta tarefa.

### Muse Agente 2 — Android, build e arquitetura
Responsável por:
- Investigar a falha do GitHub Actions #43: Buildozer pediu `build-tools;38.0.0rc2`, embora o workflow instale 35.0.0, e depois informou AIDL ausente.
- Identificar a origem da versão efetivamente solicitada (Buildozer, python-for-android, configuração, ambiente ou cache).
- Revisar workflow e estrutura do pacote Android Kivy.
- Propor correção mínima na branch de laboratório e testes de CI.
- Não alterar o motor ativo nem gerar/instalar APK nesta tarefa.

## Gemini — auditor independente

Muse deve usar a integração Gemini já configurada, quando disponível, para revisar separadamente os relatórios dos dois agentes.

Solicitar ao Gemini:
1. Auditoria técnica da análise de Risk Manager/Veto Gate: falhas de segurança, caminhos de bypass, concorrência, validação e fail-closed.
2. Auditoria da análise de build: hipótese mais provável para a divergência de Build Tools/AIDL, evidências que a sustentam e teste mínimo para confirmar.
3. Classificar cada achado como crítico, alto, médio ou baixo.
4. Para cada achado, indicar evidência concreta, impacto e recomendação.
5. Retornar INCONCLUSIVO quando não houver dados suficientes, ocorrer timeout ou resposta inválida.

Gemini não deve receber segredos, tokens, chaves de API, dados pessoais nem autoridade para alterar código. Seu parecer não substitui testes. Não contar Specialist e Auditor como dois votos independentes.

## Coordenação obrigatória

- Os dois agentes devem trabalhar em tarefas de leitura/análise independentes para evitar editar os mesmos arquivos.
- Se precisarem implementar posteriormente, usar a branch `feature/android-modular-integration-lab`, com arquivos/escopos separados e coordenação explícita antes de qualquer alteração concorrente.
- Não fazer merge, push de código de produção, alteração na master além deste arquivo de instrução, nem tocar no motor ativo.
- Não modificar Bridge V3/V3.1, ULTRON CONNECT, SQLite ou backups.
- Não executar ordens reais. O projeto permanece exclusivamente paper trading.
- Não iniciar APK nesta etapa.

## Entregáveis

Publicar três relatórios separados em `bridge/outbox/`:

1. `2026-12-29-muse-agente1-seguranca-motor.md`
2. `2026-12-29-muse-agente2-android-build.md`
3. `2026-12-29-gemini-auditoria-coordenacao.md`

Cada relatório deve informar:
- HEAD/SHA e branch observados.
- Arquivos e trechos analisados.
- Comandos e testes realmente executados (ou declarar que não foram executados).
- Resultados e evidências.
- Limitações e dúvidas.
- Recomendações e próximo passo seguro.

O relatório do Gemini deve identificar o modelo efetivamente retornado pela API, duração e se a chamada foi real ou mockada, sem expor credenciais.

## Critério de conclusão

Concluir somente quando os dois relatórios Muse e o parecer Gemini estiverem publicados e as divergências estiverem identificadas. Não alegar que Gemini participou se a chamada real não foi realizada; nesse caso, registrar como pendente.

**Prioridade: colaboração coordenada, independência de revisão, evidências verificáveis e preservação total do ambiente de produção.**
