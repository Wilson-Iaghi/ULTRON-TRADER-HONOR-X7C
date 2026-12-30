# Complemento obrigatório — Central de Logs e Aprendizado do ULTRON

Destino: feature/android-modular-integration-lab
Relacionado a: bridge/inbox/2026-12-30-executar-multi-asset-ab-validar-apk.md

O usuário perguntou se haverá uma área no aplicativo para consultar os logs de cada operação, permitindo analisar os resultados e melhorar a estratégia. Confirmar e implementar explicitamente essa tela; não basta gravar logs apenas no arquivo interno.

## Tela obrigatória: HISTÓRICO / CENTRAL DE OPERAÇÕES
Adicionar seção acessível no app Android, com navegação/rolagem adequada ao HONOR X7c, contendo:

1. Abas/filtros: Todas, Carteira A, Carteira B, Abertas, Encerradas, Bloqueadas.
2. Cada registro deve mostrar data/hora, carteira, símbolo, posição (compra simulada), rank no momento, preço de entrada/saída, quantidade, stop, alvo, taxa/slippage, risco planejado, PnL líquido, motivo do encerramento e status.
3. Log de oportunidades não executadas: símbolo, rank, sinal/score, indicadores relevantes, motivo de não entrada (sem sinal, limite de posições, risco agregado, perda diária, Sentinel/Risk veto, saldo insuficiente, dados inválidos/atrasados).
4. Log de decisões de segurança: Sentinel/Risk e razão objetiva do veto, sem segredos nem dados pessoais.
5. Resumo comparativo A/B: número de operações, vitórias/derrotas, taxa de acerto, PnL líquido, média por trade, profit factor quando matematicamente definido, maior drawdown e exposição/risco agregado. Não ocultar resultados negativos nem calcular métricas sem amostra suficiente.
6. Persistência local para que os logs sobrevivam ao fechamento/reabertura do app e sejam independentes para A e B. Não sobrescrever ou apagar o histórico anterior; versionar esquema e migrar com backup testado.
7. Exportação CSV/JSON para análise externa, com opção clara de exportar por carteira/período. Nunca exportar credenciais.
8. Atualização da tela após cada ciclo/operação sem travar a interface.
9. Registrar também sinais descartados, para reduzir viés de seleção. O histórico deve ser utilizável por análise posterior.

## Aprendizado — definição honesta
Criar um módulo de avaliação que use logs reais de Paper Trading para gerar relatórios de desempenho por símbolo, regime, score, horário e carteira, identificar padrões de perdas/ganhos e sugerir parâmetros para teste controlado. Não permitir autoalteração de estratégia em produção nem afirmar que Gemini/OpenRouter treinam seus pesos. Toda mudança de estratégia deve ser proposta, testada offline e aprovada antes de entrar no motor.

## Segurança e aceite
- PAPER_ONLY obrigatório; Monte Carlo desativado.
- Logs são dados de análise, nunca comandos executáveis.
- Não gravar chaves, tokens, cabeçalhos de autenticação ou dados pessoais.
- A tela precisa ser realmente acessível e funcional, não apenas um rótulo/placeholder.
- Incluir testes de persistência, filtros, cálculos, exportação e ausência de segredos.
- O APK só pode ser liberado quando esta tela e a implementação A/B estiverem no mesmo SHA validado pelo CI.
