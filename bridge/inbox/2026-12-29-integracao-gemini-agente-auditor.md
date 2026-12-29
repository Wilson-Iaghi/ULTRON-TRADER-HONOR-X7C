# Tarefa — integração Gemini como agente especialista e auditor independente

## Objetivo
Projetar e preparar, sem publicar código de produção, a integração do Google Gemini ao ULTRON TRADER em duas funções separadas:
1. Agente especialista: produz uma análise independente e estruturada dos dados de mercado.
2. Auditor independente: revisa sinais, justificativas, dados e decisão consolidada da Master AI, identificando inconsistências, riscos e possíveis erros.

A integração deve ser opcional, controlada por configuração e permanecer exclusivamente em paper trading.

## Contexto e premissas
- ULTRON TRADER é exclusivamente simulação/paper trading. Não adicionar ordens reais, chaves de exchange, execução de ordens ou dinheiro real.
- A equipe planejada inclui Master AI e agentes Predict, Trend, Volume, Momentum, Pattern, Levels, Volatility, Sentinel, Risk, Learning e Monte Carlo.
- A existência de nomes, telas ou módulos não prova funcionamento; primeiro auditar o estado real do código e as interfaces disponíveis.
- Os backtests conhecidos anteriormente foram negativos (15m: -0,107R; experimento 1h: -0,043R). Preservar e reportar resultados negativos sem mascará-los.
- A API do Gemini pode exigir credencial Google. Nenhuma chave pode ser pedida ao usuário por chat, incluída em código, logs, screenshots, documentação pública ou GitHub. Usar variável de ambiente/armazenamento local seguro, com instruções claras e sem valor real de exemplo.
- Não presumir que há conectividade, quota, modelo específico ou acesso gratuito. Documentar dependências e confirmar a API/modelo suportado na documentação oficial atual antes de implementar.

## Etapa 1 — auditoria de arquitetura
1. Inspecionar o código atual, interfaces dos agentes, Master AI, fluxo de sinais, testes, dependências e estrutura Android/Termux.
2. Identificar o ponto mais seguro para integrar um provedor externo sem acoplar o núcleo do robô ao Gemini.
3. Verificar como dados de mercado são normalizados, timestamped e validados.
4. Identificar limites de rede, timeout, rate limit, quota, custos potenciais, indisponibilidade e privacidade.
5. Registrar exatamente o que já existe e o que ainda é apenas planejado.

## Etapa 2 — desenho funcional
### Gemini como agente especialista
- Receber somente um pacote de dados normalizado e mínimo, sem credenciais ou dados pessoais.
- Devolver saída estruturada e validável, por exemplo: direção/cenário, confiança calibrada ou faixa de confiança, horizonte, evidências observadas, fatores contrários, dados ausentes, timestamp e versão do modelo.
- Não permitir que texto livre do modelo seja interpretado como comando executável.
- Não permitir que o Gemini altere parâmetros, saldo, ordens, arquivos ou configuração do robô.
- Tratar resposta inválida, incompleta, atrasada ou indisponível como voto ausente/abstenção.

### Gemini como auditor independente
- Receber snapshot imutável da análise e da decisão da Master, incluindo votos dos agentes, dados usados, timestamp, versão da estratégia e controles de risco.
- Avaliar coerência lógica, qualidade/atualidade dos dados, conflitos entre votos, justificativas não sustentadas e violações de regras.
- Emitir relatório estruturado: APROVADO, ALERTA ou REPROVADO, razões, evidências, severidade e itens que precisam de revisão.
- Auditoria não deve reescrever a decisão original nem executar ações. Guardar o resultado lado a lado para avaliação.
- Não criar circularidade: a saída do Gemini auditor não pode ser tratada como validação de si mesma.

## Etapa 3 — governança e segurança
1. Sentinel e Risk mantêm veto final obrigatório. Gemini não pode sobrepor, desativar ou reduzir controles.
2. Gemini não pode autorizar operação real nem transformar uma decisão simulada em ordem.
3. Separar claramente o voto do agente Gemini da auditoria Gemini; não contar as duas funções como dois votos independentes.
4. Se o Gemini estiver indisponível, o robô continua em modo seguro: abstenção do agente e auditoria marcada como indisponível; não inventar resultado.
5. Aplicar timeout, limite de tentativas, backoff e limite de chamadas; não criar loop de chamadas ou custo descontrolado.
6. Não enviar chaves, tokens, dados pessoais, histórico sensível ou dados não necessários ao provedor.
7. Registrar modelo/versão, horário, hash do input, status da chamada e resposta validada, sem registrar segredos.
8. Usar dados públicos e snapshots reproduzíveis; identificar claramente quando a resposta é gerada por IA e não uma medição de mercado.
9. Não instalar dependências nem configurar credenciais no HONOR X7c sem autorização e instruções revisadas.

## Etapa 4 — testes obrigatórios
Preparar testes automatizados com provedor mockado:
- resposta válida e schema correto;
- JSON inválido, campo ausente, conteúdo inesperado e prompt injection nos dados;
- timeout, desconexão, 429/rate limit, 5xx e quota esgotada;
- confirmação de que falha do Gemini não cria sinal nem ordem;
- confirmação de que Sentinel/Risk vetam mesmo se Gemini recomendar entrada;
- separação entre voto especialista e relatório de auditoria;
- auditoria reproduzível com snapshot imutável;
- nenhuma chamada real em testes unitários;
- segredos ausentes de logs e relatórios;
- limites de chamadas e backoff;
- verificação de que nenhuma saída do Gemini é executada como código/comando.

Se for viável, propor teste de integração com API real somente em ambiente isolado e após autorização explícita, sem credencial compartilhada no repositório. Não executar teste pago ou consumir quota sem autorização.

## Etapa 5 — avaliação de qualidade
- Comparar agente Gemini e agentes atuais em conjunto de dados histórico separado, sem vazamento temporal.
- Medir concordância, divergência, cobertura, taxa de abstenção e contribuição incremental.
- Avaliar auditoria contra erros deliberadamente injetados e decisões simuladas.
- Não tratar concordância entre modelos como prova de correção.
- Não afirmar que melhora a rentabilidade sem evidência estatística robusta e validação fora da amostra.
- Preservar resultados negativos e documentar limitações.

## Entregáveis
1. Relatório em `bridge/outbox/2026-12-29-integracao-gemini-agente-auditor.md`.
2. Diagrama/descrição do fluxo de dados e fronteiras de segurança.
3. Matriz de interfaces e arquivos atuais relevantes.
4. Proposta de schema de entrada e saída para agente e auditor.
5. Plano de dependências, configuração e proteção de credenciais.
6. Testes mockados, resultados, comandos e ambiente de execução.
7. Patches ou protótipo isolado para revisão, sem push de código de produção.
8. Plano incremental com critérios de aceite e estimativa de riscos/custos, sem inventar preços.
9. Atualização de STATUS apenas com fatos comprovados e separando testes locais de validação no celular.

## Restrições de execução
- Pode auditar, desenhar, criar protótipo isolado e executar testes locais mockados.
- Não fazer push, merge, release ou publicar código de produção sem autorização específica posterior do usuário.
- Não modificar Bridge V3/V3.1, SQLite da ponte, ULTRON CONNECT ou backups.
- Não instalar/atualizar o aplicativo no HONOR X7c.
- Não pedir nem publicar a chave Gemini. Não usar credencial real sem autorização específica.
- Não ativar ordens reais, endpoints privados de exchange ou qualquer execução financeira.
- Não apagar arquivos, tarefas, histórico ou backups.
- Não alegar integração concluída sem evidências de execução; separar mock local de chamada real ao provedor.

## Critério de conclusão
A tarefa só estará concluída quando houver desenho auditável, protótipo isolado, testes mockados reproduzíveis e relatório que diferencie claramente o que foi implementado, o que foi testado e o que depende de autorização/credencial/validação no aparelho.
