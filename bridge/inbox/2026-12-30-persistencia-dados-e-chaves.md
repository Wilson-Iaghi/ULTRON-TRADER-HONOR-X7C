# Bug report — persistência de configurações, entradas e histórico
**Data:** 30/12/2026  
**Prioridade:** alta  
**Branch autorizada:** `feature/android-modular-integration-lab`  
**Solicitante:** Wilson

## Relato do usuário
O usuário percebeu que o ULTRON aparentemente não está salvando informações: chaves de API dos provedores, informações de entradas e outras informações do aplicativo. Investigar e apresentar diagnóstico com evidências, sem presumir que a persistência está funcionando apenas porque existem módulos de armazenamento no código.

## Inspeção estática inicial do código atual da branch
Esta seção é uma leitura do código, não validação em aparelho:

1. `main.py` configura `base = App.get_running_app().user_data_dir`, salva credenciais em `private_config` e cria o portfólio em `paper_portfolio.json`.
2. `ultron/credentials.py` grava Gemini e OpenRouter em arquivos separados (`gemini.env`, `openrouter.env`) por escrita temporária + `os.replace`; campos vazios preservam chaves existentes. O método `configured_status` verifica se os arquivos contêm valores.
3. `main.py::save_provider_keys` limpa os campos de texto após salvar. Portanto, campos vazios depois de tocar em “SALVAR CHAVES” podem ser comportamento intencional; a UI precisa mostrar claramente o estado persistido (configurada/ausente), sem revelar a chave.
4. `ultron/portfolio.py` implementa ledger JSON com checksum, backup `.bak`, gravação atômica, trades e auditoria.
5. `tests/test_credentials.py` testa gravação e preservação de chaves em campos vazios, mas usa diretório temporário de desktop; isso não comprova persistência Android.
6. `tests/test_portfolio.py` testa reinicialização, histórico, recuperação de backup e falha de gravação em ambiente de teste; isso não comprova gravação real no armazenamento do aparelho.
7. `ultron/engine.py` só processa entrada/saída simulada para `PEPEUSDT` em `_paper_pepe`. Os sinais `COMPRA` exibidos para outros pares pelo scanner não são, no código inspecionado, entradas simuladas nem trades registrados. Explicar essa diferença na UI ou implementar rastreamento separado somente após aprovação e testes.
8. O usuário pode estar usando um APK cuja versão/código não corresponda exatamente ao HEAD atual da branch. Confirmar versão, package id e SHA do build instalado antes de atribuir o problema ao código inspecionado.

## Investigação solicitada

### A. Chaves Gemini/OpenRouter
- Reproduzir salvar → fechar completamente → reabrir → verificar estado configurado em HONOR X7c e Xiaomi Redmi Note 14.
- Confirmar se `user_data_dir` permanece estável entre inicializações e atualizações do APK.
- Verificar erros de permissão, criação de diretório, gravação atômica, leitura e exceções Android; não descartar erros silenciosamente sem diagnóstico sanitizado.
- Exibir estado persistido por provedor (CONFIGURADA / AUSENTE / ERRO DE LEITURA), sem preencher novamente os campos e sem mostrar qualquer parte da chave.
- Testar salvar apenas uma chave, deixar o outro campo vazio e confirmar que a chave existente do outro provedor é preservada.
- Esclarecer que desinstalar o app ou limpar os dados Android pode remover o armazenamento privado local; não prometer backup automático.
- Avaliar armazenamento protegido apropriado para Android (idealmente Android Keystore / mecanismo seguro compatível), sem gravar segredos no GitHub, logs, exportações ou backups não protegidos.

### B. Portfólio, entradas e histórico
- Reproduzir abertura simulada → fechar → reiniciar app → confirmar saldo, posição aberta, trades encerrados, PNL, decisões e auditoria.
- Confirmar que `paper_portfolio.json` e `.bak` estão no diretório persistente correto e que falhas de escrita aparecem como erro visível e seguro.
- Adicionar uma tela de Histórico/Entradas com registros de abertura e fechamento, ativo, horário, preço, quantidade, stop/alvo, motivo de saída, taxas, PNL e estado; não expor dados secretos.
- Deixar explícito que o motor atualmente registra entradas simuladas apenas em PEPEUSDT; sinais do scanner em outros pares não são trades.
- Se houver intenção de persistir sinais do scanner, armazená-los como eventos de sinal separados, nunca como operações/entradas executadas.

### C. Outras configurações e preferências
- Inventariar quais configurações devem persistir (capital paper, risco, limite diário, intervalo de scanner, preferências de UI, provedores/modelos, etc.).
- Identificar quais são apenas valores padrão em memória e quais são persistidos.
- Criar configuração versionada, validada e com migração segura; preservar os defaults atuais e não alterar parâmetros de risco sem autorização.
- Oferecer exportação/importação de backup do histórico paper com validação de integridade e aviso claro sobre conteúdo sensível. Não exportar chaves de API.

## Critérios de aceite
- Prova de persistência após encerramento forçado e reabertura em cada aparelho disponível.
- Prova de que chaves continuam configuradas após reabertura, sem exibir valores.
- Prova de que entradas e histórico permanecem após reinicialização, com reconciliação de saldo/posição/PNL.
- Falhas de armazenamento visíveis e sanitizadas; sem perda silenciosa de dados.
- Testes automatizados separados de testes Android reais.
- Relatório em `bridge/outbox` com versão e SHA do APK testado, aparelho/Android, sequência de passos, resultados e links.
- Classificar evidências como: (1) testes automatizados, (2) integração local, (3) validação física HONOR X7c, (4) validação física Xiaomi Redmi Note 14.

## Restrições
- **PAPER TRADING ONLY**; nenhuma ordem real.
- Não solicitar, registrar ou expor chaves. Não incluir segredos nos relatórios.
- Não alterar `master`, motor ativo, nem Bridge V3/V3.1.
- Trabalhar somente na branch `feature/android-modular-integration-lab`.
- Não instalar APK nos aparelhos sem autorização do usuário.
- Não ativar/executar Monte Carlo; manter o módulo preservado e desativado.
- Não fazer merge.
- Não sobrescrever nem apagar arquivos de portfólio existentes. Em caso de corrupção, preservar principal e backup para diagnóstico.

## Entrega
Publicar diagnóstico e evidências em `bridge/outbox/2026-12-30-persistencia-dados-e-chaves.md`. Se houver correção, manter isolada na branch de laboratório, adicionar testes de regressão e aguardar revisão/aceite antes de qualquer integração.
