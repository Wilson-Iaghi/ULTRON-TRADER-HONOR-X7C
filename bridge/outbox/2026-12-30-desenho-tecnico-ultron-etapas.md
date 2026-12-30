# Desenho técnico ULTRON — etapas (paper trading)

**Data:** 2026-12-30
**Solicitante:** Wilson
**Modo:** PAPER TRADING ONLY. Nenhuma ordem real, nenhuma chave Binance, nenhum endpoint privado.

## Desenho

### Mercado
- Dados públicos Spot da Binance, pares USDT elegíveis com filtro de liquidez/volume mínimo.
- O universo realmente analisado é exibido na tela; não se afirma analisar "todas" as moedas quando há filtro ou limite.
- Dado vencido, ausente ou erro de rede bloqueia novas entradas até recuperação e nova validação.

### Sinais
- Ranking dinâmico dos símbolos elegíveis, com score, indicadores, regime e motivo de entrada ou abstenção registrados.
- Sinais do scanner em qualquer moeda podem virar entrada simulada se qualificados; PEPE não tem privilégio.
- Sinal exibido não é operação: só vira entrada após passar por Sentinel e Risk.

### Autoridade e veto
- Sentinel e Risk Manager são soberanos e fail-closed: falha, timeout ou saída inválida bloqueia a entrada.
- Gemini e OpenRouter são apenas consultivos, com estado classificado sem exibir segredos; nenhuma IA consultiva sobrepõe veto.

### Carteiras experimentais A/B
- Carteira A conservadora: 50 USDT fictícios, risco de 0,5% por operação, teto de risco agregado de 10%.
- Carteira B agressiva: 50 USDT fictícios, risco de 2% por operação, teto de risco agregado de 20%.
- Até 10 posições simultâneas por carteira, uma por símbolo, mesmos sinais nas duas.
- Tamanho da posição proporcional ao score/confiança, respeitando teto por operação e teto agregado.
- Perda diária máxima de 15% por carteira bloqueia novas entradas até a virada do dia, mantendo gestão e saída das posições abertas.
- Stop e alvo avaliados por símbolo, com taxas e slippage contabilizados; caixa, equity, PnL e histórico separados por carteira.

### Persistência
- Chaves Gemini/OpenRouter salvas automaticamente no armazenamento privado do app, com estado CONFIGURADA/AUSENTE/ERRO sem revelar valores; campo vazio preserva a chave existente.
- Sessão, posições, entradas, histórico e configurações persistem ao fechar e reabrir, com gravação atômica, backup e migração sem descartar o histórico legado.
- Backup/exportação do histórico paper não inclui chaves de API. Desinstalar o app ou limpar os dados do Android apaga o armazenamento privado local.

### Tela de acompanhamento
- Caixa de entradas por carteira A/B: moeda, horário, preço de entrada, quantidade, valor, stop, alvo, risco, score/motivo, status, preço atual e PnL.
- Equity, caixa, PnL, posições, risco agregado, drawdown diário, número de operações e comparativo A/B.
- Ranking, bloqueios/vetos com motivo e histórico de operações fechadas com saída, taxas e resultado.

## Etapas

1. **Desenho** — especificação multi-asset A/B e critérios de aceite registrados na ponte.
2. **Persistência** — correção de salvar/restaurar chaves, sessão e histórico ao fechar e reabrir.
3. **Multi-asset** — motor operando o ranking elegível nas carteiras A/B, sem limitação a PEPE.
4. **Testes** — suíte automatizada com 79 testes aprovados, incluindo dimensionamento A/B, tetos, perda diária, idempotência e persistência.
5. **APK 1.2.0** — build debug local concluído com sucesso a partir do commit `4d105e12`; APK de 22.016.453 bytes, SHA-256 `25af6ce2e585567248942c8cf80ac0b180bf1498cd62ded398905b1d485bed31`, mesma assinatura debug da 1.1.6.
6. **Validação no aparelho** — instalar por cima no Xiaomi Redmi Note 14 e no HONOR X7c, sem desinstalar, conferindo CONFIGURADA, caixa de entradas A/B, histórico e restauração após fechar/reabrir. Ainda pendente de teste real e prints de Wilson.
7. **Revisão e merge** — ChatGPT revisa código, testes e evidências; merge somente com autorização expressa de Wilson.

Limitações honestas: estratégia ainda sem vantagem comprovada após taxas, Radar/Smart Money/DEX Trending seguem módulos não implantados com placeholder, e nada disso autoriza dinheiro real.
