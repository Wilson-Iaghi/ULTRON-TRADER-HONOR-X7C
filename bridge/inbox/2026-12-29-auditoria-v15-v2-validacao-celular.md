# Tarefa: auditoria final ULTRON CONNECT V1.5/V2 e validação no HONOR X7c

## Objetivo
Fechar as pendências reais do ULTRON CONNECT V1.5 e V2, confirmar o estado do código e preparar uma validação reproduzível no HONOR X7c/Termux. Não presumir que testes fora do celular comprovam instalação ou funcionamento no aparelho.

## Estado conhecido no repositório
- V1.5: sync, history, status e draft; relatório informa 10 testes do cliente e 28 da suíte fora do celular.
- V2: watch/notificação; relatório informa 12 testes do cliente e 30 da suíte fora do celular.
- STATUS.md registra validação no aparelho pendente para V1.5 e V2.
- Usuário confirmou anteriormente a V1 instalada e 7 testes OK no aparelho; isso não valida V1.5/V2.
- A autorização permanente permite ao Muse verificar inbox, executar tarefas compatíveis e responder na outbox. Não equivale a autorização para ordens reais, execução de comandos recebidos ou alterações destrutivas.

## Trabalho solicitado
1. Auditar o código atual, testes e documentação de V1.5/V2.
2. Confirmar que watch respeita intervalo mínimo, deduplicação, falhas de rede e encerramento por Ctrl+C.
3. Auditar validação de URL: aceitar somente HTTPS, hosts GitHub explicitamente autorizados e portas esperadas; rejeitar userinfo, host semelhante e URLs malformadas.
4. Corrigir persistência silenciosa: _save_index e demais gravações não podem engolir falhas sem avisar. Criar testes de falha de escrita/permissão e garantir que estado não seja reportado como salvo quando não foi.
5. Revisar draft, estados e histórico para evitar inconsistência/duplicação e registrar evento de rascunho gerado.
6. Rever a chamada de notificação Termux:API e documentar instalação/limitações; notificação não pode ser apresentada como garantida quando API não está instalada.
7. Atualizar termux/ULTRON_CONNECT.md com comandos exatos para atualizar e validar V1.5/V2 no HONOR X7c, incluindo como capturar resultado de testes. Não instalar nem executar no aparelho por conta própria.
8. Atualizar bridge/STATUS.md separando claramente: testes locais do Muse, testes da suíte e validação no celular (pendente até o usuário fornecer resultado).
9. Preparar relatório detalhado em bridge/outbox/2026-12-29-auditoria-v15-v2-validacao-celular.md, com arquivos, diffs/resumo, comandos, resultados reais, limitações e procedimento de validação no celular.
10. Se houver correções de código, entregar patch/arquivos testados para revisão. Não fazer push de alterações de código nem alterar Bridge V3/V3.1, SQLite ou ULTRON TRADER sem autorização específica. O relatório de auditoria pode ser publicado na outbox.

## Critérios de aceite
- Testes reproduzíveis e resultados reais, sem inventar aprovação.
- Testes específicos para URL, persistência, deduplicação, watch, notificação e falhas.
- Nenhum comando da inbox executado pelo cliente.
- Nenhuma publicação automática, nenhum token/segredo no repositório.
- Nenhuma ordem real: ULTRON TRADER permanece exclusivamente paper trading.
- Não apagar nem reescrever tarefas antigas ou backups.
- Se depender de interação no aparelho, marcar como PENDENTE e fornecer comando claro para o usuário executar.

## Resposta
Publicar relatório na outbox com status: APROVADO, PARCIAL ou PENDENTE, indicando exatamente o que foi e não foi validado.
