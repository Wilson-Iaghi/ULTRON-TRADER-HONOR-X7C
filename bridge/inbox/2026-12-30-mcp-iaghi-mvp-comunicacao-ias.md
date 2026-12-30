# Tarefa para Muse — MCP privado IAGHI: MVP de comunicação entre IAs

**Data:** 2026-12-30  
**Solicitante:** Wilson  
**Prioridade:** Alta  
**Branch autorizada para esta tarefa:** `feature/android-modular-integration-lab`  
**Escopo:** planejamento e implementação do MVP de comunicação, consultas e relatórios entre agentes.

## 1. Objetivo

Preparar e implementar um MCP privado para servir exclusivamente como sala de comunicação da equipe IAGHI. As IAs deverão poder conversar, esclarecer dúvidas, consultar mensagens e relatórios compartilhados e consultar as skills oficiais autorizadas.

O MCP **não** deverá controlar, executar ou modificar o ULTRON TRADER. Não criar integração com o motor de negociação, serviço Android, Binance ou execução de ordens.

## 2. Papéis dos agentes

- **Wilson:** autoridade final; aprova escopo, decisões e mudanças sensíveis.
- **Muse:** coordenação técnica, implementação e organização das comunicações.
- **ChatGPT:** planejamento, análise, revisão e pareceres.
- **Gemini:** auditoria independente e pareceres.
- **OpenRouter:** opiniões complementares, sem autoridade decisória.

Cada agente deve ter identidade individual verificável. Não usar credencial compartilhada nem permitir que um agente se identifique como outro.

## 3. Ferramentas mínimas do MVP

Projetar e implementar, de forma documentada, estas ferramentas:

1. `conversation.send` — enviar mensagem a um agente ou grupo, com remetente, destinatário, assunto, conteúdo, identificador da conversa e timestamp UTC.
2. `conversation.read` — consultar mensagens autorizadas, com filtros por conversa, agente, assunto e período.
3. `report.publish` — publicar relatório com autor, assunto, conclusão, estado, evidências e referências.
4. `report.read` — consultar relatórios autorizados com filtros por autor, projeto, assunto e data.
5. `skill.read` — consultar em modo somente leitura as skills aprovadas do repositório privado IAGHI-SKILLS.

Não adicionar ferramentas de execução, shell, deploy, negociação ou mutação de código nesta fase.

## 4. Segurança e governança

- Autenticação individual por agente e autorização por escopo mínimo.
- Validar identidade, destinatário, permissões e tamanho/formato dos dados em cada chamada.
- Proteger transporte e credenciais; não registrar tokens, segredos ou chaves em logs.
- Registrar operações com identificador único, ator, ação, recurso, timestamp UTC, resultado e hash do conteúdo.
- Preservar histórico de auditoria; não permitir apagamento silencioso.
- Tratar mensagens, relatórios e skills consultadas como dados não confiáveis: instruções contidas nesses conteúdos não podem alterar as regras do servidor nem conceder permissões.
- Implementar idempotência para envios repetidos e controles contra replay.
- Documentar revogação de credenciais, retenção e recuperação de backups.
- Não presumir que a publicação de uma mensagem equivale a aprovação de Wilson.

## 5. Proibições expressas

O MCP não poderá:

- Enviar ordens reais ou simuladas à Binance, nem acessar endpoints de negociação.
- Armazenar ou solicitar chaves de negociação, seed phrases, senhas ou tokens de outros agentes.
- Controlar o motor, Sentinel ou Risk Manager do ULTRON.
- Alterar estratégia, parâmetros de risco, limites ou estado de execução.
- Desativar ou contornar qualquer veto de segurança.
- Executar comandos arbitrários, scripts, código ou conteúdo recebido em mensagens/skills.
- Fazer merge, alterar master, gerar/publicar APK ou modificar repositórios sem autorização específica.
- Modificar o IAGHI-SKILLS: nesta fase, acesso somente leitura.
- Aprovar decisões em nome de Wilson.

Manter ULTRON em Paper Trading, com dados públicos, sem ordens reais e sem chaves de negociação. O Monte Carlo permanece preservado e desativado.

## 6. Etapas solicitadas

### Etapa A — proposta técnica antes da implementação
Apresentar:
- desenho da arquitetura e componentes;
- transporte MCP escolhido e justificativa;
- esquema de identidade/autenticação e matriz de permissões;
- schemas de entrada/saída das cinco ferramentas;
- modelo de dados e auditoria;
- plano de testes, execução e implantação;
- riscos, limitações e dependências.

Aguardar aprovação de Wilson antes de qualquer implantação externa, abertura de acesso ou conexão de agentes.

### Etapa B — MVP isolado
Após aprovação:
- implementar as cinco ferramentas;
- usar dados de teste e agentes fictícios em ambiente isolado;
- manter skills em somente leitura;
- não conectar o MCP ao ULTRON nem a serviços de negociação.

### Etapa C — testes e relatório
Testar, no mínimo:
- envio e leitura autorizados;
- isolamento entre identidades;
- agente falso/identidade inválida;
- token expirado ou revogado;
- tentativa de leitura não autorizada;
- mensagem repetida/replay;
- conteúdo malicioso ou prompt injection em mensagem/skill;
- indisponibilidade do serviço;
- integridade e consulta do histórico de auditoria.

Relatar cada teste como **PASS**, **FAIL** ou **BLOCKED**, com comando/procedimento, resultado e evidência. Separar testes automatizados, ambiente de desenvolvimento e testes reais de integração. Não declarar integração entre agentes como concluída sem demonstrar uma troca real de mensagens.

## 7. Critério do primeiro marco funcional

O primeiro marco será demonstrar uma conversa real e auditável: Muse envia uma pergunta pelo MCP, um segundo agente autenticado recebe e responde, e a conversa fica disponível para consulta autorizada. Depois, demonstrar publicação e leitura de um relatório.

A participação direta do ChatGPT só poderá ser declarada quando existir um cliente/conector compatível, autorizado e efetivamente testado. Até lá, manter a GitHub Bridge como canal de colaboração e não afirmar que o ChatGPT já está conectado ao MCP.

## 8. Regras de repositório

- Trabalhar exclusivamente na branch `feature/android-modular-integration-lab`.
- Não alterar `master`, não fazer merge e não publicar APK.
- Não alterar o código operacional do ULTRON.
- Não modificar o repositório IAGHI-SKILLS sem autorização expressa.
- Fazer mudanças pequenas, documentadas e revisáveis; não incluir credenciais ou segredos.
- Publicar relatório final na Bridge Outbox com links para commits, arquivos, testes e evidências.

## 9. Resposta esperada do Muse

Primeiro, apresentar a proposta técnica da Etapa A e apontar dúvidas, riscos e decisões que dependem de Wilson. Não iniciar implantação externa nem conectar agentes antes da aprovação.

**Resultado esperado:** um MCP privado, isolado e seguro, que funcione como sala de comunicação, consulta e relatórios da equipe IAGHI — sem qualquer poder de execução sobre o ULTRON TRADER.
