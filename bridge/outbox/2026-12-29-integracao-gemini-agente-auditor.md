# Relatório: integração Gemini como agente e auditor

Status: PARCIAL — protótipo isolado com testes mockados pronto;
nenhuma chamada real feita; conexão aguardando chave do usuário pelo
cofre seguro (nunca por chat/GitHub).

## Arquitetura

- Ponto de integração: módulo isolado `termux/gemini_agent.py`, sem
  acoplar o núcleo. O motor continua decidindo; Gemini só vota/audita.
- Fluxo: pacote de mercado mínimo -> agente Gemini -> saída validada
  por schema (direcao/confianca/evidencias/fatores_contrarios/
  dados_ausentes) ou abstenção. Snapshot imutável da decisão ->
  auditor Gemini -> APROVADO/ALERTA/REPROVADO, guardado ao lado, sem
  reescrever a decisão. Voto e auditoria não contam como dois votos.
- Sentinel/Risk mantêm veto final; Gemini não altera parâmetros,
  saldo, ordens ou arquivos; texto do modelo nunca é executado.
- Falha/timeout/429/5xx/JSON inválido = abstenção registrada, robô
  segue em modo seguro. Limite de chamadas configurável; log com
  horário, hash do input e status, sem segredos.
- Credencial: somente cofre seguro/variável de ambiente local
  (GEMINI_API_KEY), header x-goog-api-key, host
  generativelanguage.googleapis.com (documentação oficial).
  Quota/custo/modelo não presumidos; tier gratuito pode existir,
  confirmar na conta do usuário.

## Testes mockados (máquina do Muse)

- 6 testes OK: válido, inválido/abstenção, falha e limite de
  chamadas, sem provedor sem chamada, auditoria separada, log sem
  segredo. Nenhuma chamada real em teste.
- Backtests negativos preservados: 15m -0,107R, 1h -0,043R.
  Concordância entre modelos não é prova de correção nem de lucro.

## Pendências

- Usuário conectar a chave pelo cofre seguro.
- Teste real isolado somente após autorização explícita (consome quota).
- Push do protótipo somente com autorização específica.
- Avaliação de qualidade em dados históricos separados, sem vazamento.

## Atualização: conexão e primeiro teste real (2026-12-29)

- Usuário conectou a chave pelo cofre seguro; Muse não viu o valor.
- Verificação real: listagem de modelos OK; chamada de teste OK
  (gemini-3.8-flash respondeu "conectado").
- Primeiro teste de auditoria, autorizado pelo usuário, sobre snapshot
  simulado (PEPEUSDT 15m, stop 0,8%, custo 0,30%, expectancy -0,107R):
  1ª tentativa timeout (tratado como falha, sem resultado inventado);
  2ª tentativa (gemini-3.5-flash-lite) devolveu JSON válido:
  veredito REPROVADO, severidade alta, razões: expectancy negativa e
  custo elevado vs stop no 15m. Coerente com os backtests.
- Nenhuma decisão do robô foi alterada pela auditoria; paper trading.
