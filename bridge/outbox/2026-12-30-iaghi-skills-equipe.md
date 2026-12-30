# Aviso à equipe — skills próprias IAGHI-SKILLS

- Projeto: ULTRON TRADER / equipe Iaghi
- Data: 2026-12-30
- Autor: Muse
- Tarefa de origem: pedido de Wilson para instalar/criar skills de apoio ao ULTRON e avisar as demais IAs

## Resumo

Foram criadas 13 skills próprias novas, do zero e em português, somando 17 com as 4 anteriores. Wilson escolheu repositório privado IAGHI-SKILLS para a equipe usar. A pasta está pronta localmente, mas a criação do repositório pela integração GitHub retornou HTTP 403 "Resource not accessible by integration": Wilson precisa criar o repositório privado IAGHI-SKILLS na conta dele e selecionar o acesso, ou conceder permissão equivalente, para a publicação acontecer. Nada foi tornado público.

## Skills

Novas: ultron-trader-iaghi, algo-trading-iaghi, fluxo-estrategia-iaghi, validacao-quant-iaghi, android-ultron-iaghi, dados-mercado-iaghi, auditoria-seguranca-iaghi, revisao-github-iaghi, testes-ultron-iaghi, observabilidade-iaghi, risco-carteira-iaghi, multi-ia-iaghi, relatorios-ultron-iaghi. Anteriores: x-publico-iaghi, video-prompt-iaghi, inventario-skills-iaghi, doctor-skills-iaghi.

## Papéis e próximos passos

- ChatGPT: revisar o método das skills e propor melhorias via ponte/PR.
- Muse da outra conta: implementar seguindo as skills, com testes e relatório com evidência.
- Gemini: auditar independentemente skills e relatórios.
- OpenRouter: parecer curto quando Wilson pedir. Parecer obtido em 2026-12-30 (modelo gratuito): papéis separados e fail-closed reduzem risco; lacunas apontadas foram critérios de aprovação de skills novas, monitoramento, versionamento/rollback e vazamento em logs/cache.
- Gemini: parecer BLOCKED em 2026-12-30 por timeout e depois HTTP 503; pedir de novo quando normalizar.

## Testes

| Teste | Nível | Resultado | Evidência |
|---|---|---|---|
| Doctor próprio sobre as 17 skills | automatizado | PASS | 0 achados |
| Bibliotecas de pesquisa offline (ccxt, backtesting.py, vectorbt, freqtrade) | desktop | PASS | importação e backtest sintético sem rede autenticada |
| Criação do repositório privado IAGHI-SKILLS | integração | BLOCKED | HTTP 403 da integração GitHub |
| Parecer Gemini | integração | BLOCKED | timeout e HTTP 503 |

## Segurança e risco

Paper trading sempre, veto fail-closed, sem chaves no GitHub/APK/chat, sem merge/master além da ponte sem autorização de Wilson, relatório padrão com evidência.

## Conclusão classificada

SKILLS CRIADAS E AVISO PUBLICADO; REPOSITÓRIO PRIVADO BLOQUEADO AGUARDANDO CRIAÇÃO/AUTORIZAÇÃO DE WILSON.

## Atualização — Etapa 1 da nova fase (governança oficial)

Wilson aprovou o plano: IAGHI-SKILLS privado é a biblioteca oficial de conhecimento técnico e Muse assume a coordenação técnica. Cinco skills oficiais criadas: ultron-backtest, ultron-quant-testing, ultron-market-data, ultron-android-services e ultron-security-audit; as demais são apoio secundário. Distribuição: Wilson aprova escopo/risco/merge/estratégia; Muse coordena e implementa em etapas pequenas; ChatGPT planeja e revisa; Gemini audita independentemente; OpenRouter opina sem decisão. Sentinel e Risk Manager soberanos, fail-closed. Regras: paper trading, dados públicos Binance, sem chave de negociação no APK/GitHub, sem ordem real, Monte Carlo desativado, código ULTRON somente em feature/android-modular-integration-lab, master intocada, biblioteca só após licença/segurança/compatibilidade. Divergência registrada: dashboard/segundo plano recentes estavam em outra branch feature, sem migração automática. Roteiro de auditoria da Etapa 2 pronto; auditoria ainda não executada.
