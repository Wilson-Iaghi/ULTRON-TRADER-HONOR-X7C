# ULTRON PROTOCOL — Fonte Única de Verdade

**Projeto:** ULTRON TRADER  
**Última atualização:** 2026-12-29  
**Status deste documento:** versão inicial de coordenação; decisões abaixo refletem o escopo já explicitamente aprovado pelo usuário.  
**Regra de precedência:** este documento coordena o trabalho, mas não substitui evidências de código, testes, relatórios ou autorização específica do usuário.

## 1. Objetivo do sistema

Desenvolver um sistema Android/Python de análise de mercados cripto e simulação de estratégias, com gerenciamento de risco rigoroso, proteções independentes e auditoria multi-IA. O sistema permanece exclusivamente em paper trading: não envia ordens reais nem utiliza credenciais privadas de exchange.

## 2. Papéis e responsabilidades

### ChatGPT — planejamento e revisão
- Definir escopo, critérios de aceitação e planos de teste.
- Fazer prototipagem e revisão técnica independente.
- Comparar implementação, testes e relatórios.
- Não declarar recursos implementados sem evidência.
- Não alterar código de produção sem autorização específica.

### Muse — implementação e execução
- Ler tarefas da inbox do GitHub.
- Desenvolver em ambiente isolado e executar testes reproduzíveis.
- Publicar relatórios e evidências na outbox.
- Informar arquivos, commits, branches, comandos, resultados e limitações.
- Não fazer merge/push na branch de produção, instalar APK ou alterar componentes protegidos sem autorização específica.

### Gemini — auditoria independente
- Revisar arquitetura, matemática, dependências, segurança e código.
- Emitir findings com severidade, evidência, recomendação e veredito.
- Não executar comandos, alterar arquivos ou sobrepor Sentinel/Risk.
- Resposta de modelo é dado não confiável; validar formato e conteúdo.
- Timeout, falha ou resposta inválida significa auditoria inconclusiva, nunca aprovação.
- Registrar modelo efetivamente utilizado, se chamada real ou mock, duração e data, sem revelar credenciais.

Nenhuma IA aprova sozinha alteração de produção. Concordância entre IAs não substitui testes.

## 3. Estado atual do projeto

### Contexto
- **Objetivo:** scanner e estratégia de cripto com simulação de operações e controles de risco.
- **Stack conhecida:** Python; aplicativo Android com Kivy; Termux no HONOR X7c; GitHub para coordenação; Bridge baseada em Python/FastAPI e SQLite em fluxo separado.
- **Repositório de coordenação:** https://github.com/Wilson-Iaghi/ULTRON-TRADER-HONOR-X7C
- **Branch de coordenação usada nas tarefas anteriores:** master.
- **Projeto Android local:** `~/ultron/ULTRON_TRADER_HONOR_X7C_READY_SOURCE`.
- **Motor ativo informado pelo usuário:** `~/ultron/ultron_server.py` e `~/ultron/strategy_engine.py`; não confundir com o projeto Android Kivy do repositório.
- **Módulo em foco:** Risk Manager isolado.

### Evidências observadas no projeto Android
- Arquivos Python listados: `main.py`, `ultron/__init__.py`, `ultron/engine.py`.
- `buildozer.spec` declara Kivy e Python; workflow GitHub Actions compila APK de debug, mas o trecho examinado não executa testes automatizados.
- Testes manuais relatados pelo usuário com dados artificiais verificaram sintaxe, indicadores, compra simulada, stop, alvo e deduplicação do mesmo candle.
- Em um cenário artificial, equity inicial de 50 USDT, preço 100, ATR 2, risco 0,5%, fee 0,1% e slippage 0,05% resultaram em perda no stop aproximada de 0,270465 USDT, acima do orçamento nominal de 0,25 USDT. Esse resultado motiva a auditoria do dimensionamento.
- Não foi comprovada integração da Mesa de Agentes, Sentinel/Risk, Gemini, Monte Carlo ou Learning nesse motor Android.
- Os testes descritos acima são testes manuais relatados pelo usuário, não uma suíte independente executada pelo ChatGPT.

### Tarefa atual
Foi publicada na inbox:
`bridge/inbox/2026-12-29-risk-manager-auditoria-gemini.md`

Commit da tarefa: `599c16299072927660df8e4195a5a776aa8c316f`.

Entregável esperado:
`bridge/outbox/2026-12-29-risk-manager-auditoria-gemini.md`

Status: aguardando evidência de leitura/execução pelo Muse e relatório com auditoria Gemini. Não afirmar que Muse/Gemini já executaram.

## 4. Registro de decisões arquiteturais (ADR simplificado)

Somente decisões aprovadas são listadas aqui. Propostas e hipóteses devem ficar em seção separada.

### ADR-001 — Paper trading obrigatório
- **Status:** aprovado.
- Sem ordens reais, sem dinheiro real, sem modo live e sem credenciais privadas de exchange.
- Qualquer componente que não consiga provar o modo paper deve falhar fechado.

### ADR-002 — Proteção de produção
- **Status:** aprovado.
- Não substituir o motor ativo, não instalar APK e não alterar Bridge V3/V3.1, ULTRON CONNECT, SQLite, estados ou backups sem autorização específica.
- Desenvolvimento e testes devem ocorrer isoladamente.

### ADR-003 — Sentinel e Risk com veto
- **Status:** aprovado como requisito arquitetural.
- Sentinel e Risk devem poder vetar; falha, exceção, timeout, dados ausentes ou resposta inválida bloqueiam.
- Gemini não pode sobrepor veto nem alterar decisão original.

### ADR-004 — Auditoria Gemini separada
- **Status:** aprovado.
- Gemini como especialista e Gemini como auditor são funções distintas; a auditoria não conta como voto independente de trading e não altera a decisão original.
- Saídas estruturadas devem ser validadas; falha/timeout é inconclusivo.

### ADR-005 — Evidência antes de integração
- **Status:** aprovado.
- Cada entrega deve incluir testes reproduzíveis, matriz esperado/obtido, limitações, arquivos e hashes.
- Não integrar ou instalar com base apenas em afirmações ou nomes de recursos.

## 5. Propostas pendentes — não são decisões aprovadas

- Implementação e validação do módulo isolado `ultron/risk_manager.py`.
- Definição final do contrato de saída do Risk Manager.
- Suíte automatizada de testes e integração posterior.
- Integração do veto Sentinel/Risk ao motor principal.
- Integração validada de Gemini, Monte Carlo e Learning.
- Validação final no HONOR X7c.

## 6. Regras de implementação e teste

- Preferir branches e diretórios de laboratório; não fazer merge na branch de produção sem autorização.
- Nunca sobrescrever arquivo existente sem inspeção e autorização.
- Não usar rede nos testes unitários de matemática.
- Não incluir tokens, chaves, senhas ou dados pessoais em commits, logs ou relatórios.
- Testar valores inválidos, NaN, infinito, custos, arredondamento, limites e falhas.
- Não arredondar quantidade de forma que aumente o risco; documentar precisão e arredondamento conservador.
- Custo de entrada não pode exceder o capital disponível.
- Estimativa de stop não é garantia de perda máxima: gaps, liquidez e execução podem causar perdas maiores.
- Não ocultar falhas nem converter testes não executados em PASS.

## 7. Handoff obrigatório ao encerrar cada tarefa

Toda IA deve entregar um bloco com:

1. **Tarefa e objetivo**
2. **Status:** concluída, parcial, bloqueada ou inconclusiva
3. **Arquivos criados/modificados**
4. **Branch e commit exatos**
5. **Comandos executados**
6. **Matriz de testes:** esperado, obtido, PASS/FAIL/NÃO EXECUTADO
7. **Findings e limitações**
8. **Auditoria Gemini:** modelo, chamada real/mock, duração, veredito e findings; ou motivo da ausência
9. **O que não foi alterado**
10. **Próximo passo recomendado**
11. **Bloco atualizado da Seção 3 (Estado atual)**

O handoff deve separar claramente fatos comprovados, informações relatadas por terceiros e hipóteses.

## 8. Fluxo de trabalho

1. ChatGPT publica tarefa com escopo e critérios.
2. Muse lê a inbox, desenvolve isoladamente e executa testes.
3. Muse solicita auditoria independente do Gemini, quando aplicável.
4. Muse publica relatório na outbox com evidências e handoff.
5. ChatGPT revisa código, testes e auditoria.
6. Usuário decide se autoriza a próxima etapa ou qualquer alteração de produção.

## 9. Histórico de atualizações
- 2026-12-29: criação da versão inicial do protocolo para coordenação ChatGPT/Muse/Gemini e trabalho isolado no Risk Manager.
