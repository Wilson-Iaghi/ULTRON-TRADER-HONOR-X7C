# Relatório: auditoria V1.5/V2 e validação no celular

Status geral: PARCIAL (correções testadas fora do celular; push do
código e validação no aparelho pendentes de autorização/usuário)

## Achados e correções preparadas (sem push de código, conforme tarefa)

1. URL de download — PARCIAL→corrigido: antes só o host era conferido.
   Agora `_validate_download_url` exige HTTPS, host GitHub exato
   (raw.githubusercontent.com/github.com), sem userinfo, porta só
   443/ausente; host semelhante e URL malformada recusados. Teste novo
   cobre os 6 casos.
2. Persistência silenciosa — corrigido: `_save_index` engolia OSError;
   agora levanta ConnectError com a causa, e nenhum estado é reportado
   como salvo sem ter sido. Teste de falha de escrita incluído.
3. Rascunho sem registro — corrigido: gerar draft registra evento
   `rascunho:<destino>` datado no histórico da mensagem.
4. Watch — APROVADO: intervalo mínimo 300s forçado, deduplicação via
   sync, falha de rede vira aviso e o ciclo continua, Ctrl+C encerra
   com mensagem. Testes existentes cobrem aviso único e erro de rede.
5. Notificação — PARCIAL/documentado: depende de Termux:API + pacote
   termux-api; sem eles, aviso só no terminal. ULTRON_CONNECT.md agora
   diz isso explicitamente, com comandos exatos de validação no
   HONOR X7c e captura do resultado em validacao-connect.txt.

## Testes reais (máquina do Muse, fora do celular)

- Cliente: 14 testes OK (12 anteriores + URL estrita + falha escrita).
- Suíte completa: 32 testes OK.
- Celular: V1.5 validada pelo usuário em 2026-12-29 (10 testes OK,
  sync/history por print). V2 e as correções desta auditoria ainda
  NÃO validadas no aparelho: PENDENTE.

## Pendências

- Autorização específica para publicar as correções de código.
- Após publicar: usuário roda o comando de validação documentado e
  envia o print/validacao-connect.txt.
- Nenhum comando da inbox executado pelo cliente; sem token/segredo;
  paper trading mantido; Bridge V3/V3.1 e SQLite intocados.
